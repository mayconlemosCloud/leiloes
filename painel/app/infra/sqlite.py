"""Banco SQLite do painel (fonte única: leilao.db, modo WAL — leitura e escrita ao mesmo tempo sem travar).
Repositórios pequenos, um por assunto, todos sobre a mesma conexão por thread."""
import json, sqlite3, threading, time
from ..dominio import analise as regra
from ..dominio.veiculo import tipo_veiculo

_ANALISE = 'CREATE TABLE IF NOT EXISTS analise_lote (leilao INTEGER NOT NULL, lote INTEGER NOT NULL, ' + \
    ', '.join(f'{c} {"REAL" if t == "numero" else "TEXT"}' for c, (_, t, _) in regra.CAMPOS.items()) + \
    ', ' + ', '.join(f'{c} REAL' for c in regra.CALCULADOS) + \
    ', origem TEXT, aviso TEXT, autor TEXT, atualizado REAL, PRIMARY KEY (leilao, lote));'

ESQUEMA = """
CREATE TABLE IF NOT EXISTS leiloes (
  id INTEGER PRIMARY KEY, nome TEXT, data TEXT, video TEXT, atualizado REAL, leiloeiro TEXT, codigo TEXT);
CREATE TABLE IF NOT EXISTS lotes (
  leilao INTEGER, lote INTEGER, titulo TEXT, ano TEXT, status TEXT, valor REAL, tem_lance INTEGER,
  lance_ts REAL, atualizado REAL, ref TEXT, PRIMARY KEY (leilao, lote));
DROP TABLE IF EXISTS analise;                         -- antiga (JSON); a análise é a tabela analise_lote (colunas da planilha)
CREATE TABLE IF NOT EXISTS lances (
  leilao INTEGER, lote INTEGER, ts REAL, valor REAL, fonte TEXT, UNIQUE (leilao, lote, ts, valor));
CREATE TABLE IF NOT EXISTS leituras (                 -- o que estava escrito na tela do vídeo
  id INTEGER PRIMARY KEY, video TEXT, t REAL,          -- t: segundos do vídeo (gravação) ou horário real (live)
  quando REAL, ok INTEGER, lote INTEGER, lance REAL, inicial REAL, fase TEXT, titulo TEXT, erro TEXT);
CREATE INDEX IF NOT EXISTS ix_leit ON leituras (video, t);
CREATE TABLE IF NOT EXISTS planilhas (               -- planilha de análise carregada (fica DENTRO do banco)
  leilao INTEGER, arquivo TEXT, aba TEXT, conteudo BLOB, quando REAL, PRIMARY KEY (leilao));
CREATE TABLE IF NOT EXISTS mercado (               -- preço nos anúncios (OLX), lido pela ponte do Chrome
  leilao INTEGER, lote INTEGER, tipo TEXT, mediana REAL, n INTEGER, exemplo TEXT, link TEXT, busca TEXT, quando REAL,
  PRIMARY KEY (leilao, lote, tipo));
CREATE TABLE IF NOT EXISTS favoritos (             -- lotes que o usuário marcou com estrela
  leilao INTEGER, lote INTEGER, quando REAL, PRIMARY KEY (leilao, lote));
CREATE TABLE IF NOT EXISTS parecer_ia (             -- parecer profundo da IA (só quando o usuário pede, na ficha)
  leilao INTEGER, lote INTEGER, json TEXT, modelo TEXT, quando REAL, PRIMARY KEY (leilao, lote));
CREATE TABLE IF NOT EXISTS falas (
  id INTEGER PRIMARY KEY, video TEXT, ts REAL, txt TEXT, lote INTEGER, valor REAL, UNIQUE (video, ts));
""" + _ANALISE


MIGRACOES = [('leiloes', 'leiloeiro', 'TEXT'), ('leiloes', 'codigo', 'TEXT'), ('lotes', 'ref', 'TEXT'), ('analise_lote', 'logistica', 'REAL')]
ID_OUTROS = 900000        # leilões de outros leiloeiros (código em texto) ganham id a partir daqui


class Banco:
    """uma conexão por thread (sqlite3 não gosta de dividir conexão entre threads)."""
    def __init__(self, arquivo):
        self.arquivo = arquivo
        self._local = threading.local()

    def con(self):
        c = getattr(self._local, 'c', None)
        if c is None:
            c = sqlite3.connect(self.arquivo, timeout=10, isolation_level=None)   # autocommit: cada escrita já vale
            c.row_factory = sqlite3.Row
            c.execute('PRAGMA journal_mode=WAL'); c.execute('PRAGMA synchronous=NORMAL')
            c.executescript(ESQUEMA)
            for tabela, coluna, tipo in MIGRACOES:        # bancos criados antes de existir a coluna
                if coluna not in [r[1] for r in c.execute(f'PRAGMA table_info({tabela})')]:
                    c.execute(f'ALTER TABLE {tabela} ADD COLUMN {coluna} {tipo}')
            self._local.c = c
        return c

    def um(self, sql, args=()):
        r = self.con().execute(sql, args).fetchone()
        return dict(r) if r else None

    def todos(self, sql, args=()):
        return [dict(r) for r in self.con().execute(sql, args)]


class Leiloes:
    def __init__(self, b: Banco): self.b = b

    def salvar(self, lid, nome=None, data=None, video=None, leiloeiro=None, codigo=None):
        self.b.con().execute("""INSERT INTO leiloes (id, nome, data, video, atualizado, leiloeiro, codigo) VALUES (?,?,?,?,?,?,?)
                     ON CONFLICT (id) DO UPDATE SET nome=COALESCE(excluded.nome, nome), data=COALESCE(excluded.data, data),
                     video=COALESCE(excluded.video, video), atualizado=excluded.atualizado,
                     leiloeiro=COALESCE(excluded.leiloeiro, leiloeiro), codigo=COALESCE(excluded.codigo, codigo)""",
                             (lid, nome, data, video, time.time(), leiloeiro, codigo))

    def id_de(self, leiloeiro, codigo):
        """id do leilão deste leiloeiro/código (cria um id novo se ainda não existe)."""
        r = self.b.um('SELECT id FROM leiloes WHERE leiloeiro=? AND codigo=?', (leiloeiro, str(codigo)))
        if r: return r['id']
        m = self.b.um('SELECT MAX(id) AS m FROM leiloes WHERE id>=?', (ID_OUTROS,))
        return max(ID_OUTROS, (m or {}).get('m') or ID_OUTROS) + 1

    def buscar(self, lid):
        return self.b.um('SELECT * FROM leiloes WHERE id=?', (lid,))

    def listar(self):
        return self.b.todos("""SELECT e.id, e.nome, e.data, e.video, COALESCE(e.leiloeiro, 'freitas') AS leiloeiro, e.codigo,
                (SELECT COUNT(*) FROM lotes l WHERE l.leilao=e.id) AS lotes,
                (SELECT COUNT(*) FROM analise_lote a WHERE a.leilao=e.id AND a.origem IN ('planilha','ia','manual','auto')) AS analisados,
                (SELECT COUNT(*) FROM analise_lote a WHERE a.leilao=e.id AND a.origem='fipe') AS estimados
                FROM leiloes e ORDER BY e.data, e.id""")


class Lotes:
    def __init__(self, b: Banco): self.b = b

    def salvar_lotes(self, leilao, lotes, agora=None):
        agora = agora or time.time()
        c = self.b.con()
        c.execute('BEGIN')
        for l in lotes:
            c.execute("""INSERT INTO lotes (leilao, lote, titulo, ano, status, valor, tem_lance, lance_ts, atualizado, ref) VALUES (?,?,?,?,?,?,?,?,?,?)
                         ON CONFLICT (leilao, lote) DO UPDATE SET titulo=excluded.titulo, ano=excluded.ano, status=excluded.status,
                           valor=MAX(COALESCE(lotes.valor,0), excluded.valor), tem_lance=MAX(lotes.tem_lance, excluded.tem_lance),
                           lance_ts=COALESCE(excluded.lance_ts, lotes.lance_ts), atualizado=excluded.atualizado, ref=COALESCE(excluded.ref, lotes.ref)""",
                      (leilao, l['lote'], l['titulo'], l['ano'], l['status'], l['valor'], int(l.get('tem_lance', 0)), l.get('lance_ts'), agora, l.get('ref')))
        c.execute('COMMIT')

    def por_ref(self, leilao):
        """{ref no site: nº do lote} (Sodré: o lote é conhecido pelo código antes de ganhar número)."""
        return {r['ref']: r['lote'] for r in self.b.con().execute('SELECT ref, lote FROM lotes WHERE leilao=? AND ref IS NOT NULL', (leilao,))}

    def renumerar(self, leilao, de, para):
        """troca o nº provisório pelo número real (lote, análise e lances juntos). Não mexe se o número novo já existe."""
        c = self.b.con()
        if c.execute('SELECT 1 FROM lotes WHERE leilao=? AND lote=?', (leilao, para)).fetchone(): return False
        c.execute('BEGIN')
        for tabela in ('lotes', 'analise_lote', 'lances', 'mercado', 'favoritos', 'parecer_ia'):
            c.execute(f'UPDATE {tabela} SET lote=? WHERE leilao=? AND lote=?', (para, leilao, de))
        c.execute('COMMIT')
        return True

    def situacao(self, leilao, lote, status):
        self.b.con().execute('UPDATE lotes SET status=?, atualizado=? WHERE leilao=? AND lote=?', (status, time.time(), leilao, lote))

    def lance_site(self, leilao, lote, valor, ts):
        """lance lido no site: entra no histórico e sobe o valor do lote (lance nunca desce)."""
        c = self.b.con()
        c.execute('INSERT OR IGNORE INTO lances VALUES (?,?,?,?,?)', (leilao, lote, ts or time.time(), valor, 'site'))
        c.execute('UPDATE lotes SET valor=MAX(COALESCE(valor,0), ?), tem_lance=1, lance_ts=COALESCE(?, lance_ts), atualizado=? WHERE leilao=? AND lote=?',
                  (valor, ts, time.time(), leilao, lote))

    def salvar_lances(self, leilao, lances):
        c = self.b.con(); c.execute('BEGIN')
        for n, ls in lances.items():
            for ts, v in ls: c.execute('INSERT OR IGNORE INTO lances VALUES (?,?,?,?,?)', (leilao, int(n), ts, v, 'site'))
        c.execute('COMMIT')

    def lote(self, leilao, lote):
        return self.b.um('SELECT * FROM lotes WHERE leilao=? AND lote=?', (leilao, lote))

    def titulos(self, leilao):
        return {r['lote']: r['titulo'] for r in self.b.con().execute('SELECT lote, titulo FROM lotes WHERE leilao=?', (leilao,))}

    def historico(self, leilao):
        h = {}
        for r in self.b.con().execute('SELECT lote, ts, valor FROM lances WHERE leilao=? ORDER BY ts', (leilao,)):
            h.setdefault(r['lote'], []).append([r['ts'], r['valor']])
        return h

    def lotes(self, leilao):
        """lotes do site com a linha de análise ao lado (colunas: as do site + as da planilha)."""
        out = []
        for r in self.b.todos("""SELECT l.lote AS n, l.titulo, l.ano AS ano_site, l.status, l.valor, l.tem_lance, l.lance_ts, l.ref, a.*
                                 FROM lotes l LEFT JOIN analise_lote a ON a.leilao=l.leilao AND a.lote=l.lote WHERE l.leilao=? ORDER BY l.lote""", (leilao,)):
            r['lote'] = r.pop('n'); r['leilao'] = leilao
            r['origem'] = r.get('origem') or 'sem'
            r['veiculo'] = tipo_veiculo(r['titulo'])
            out.append(r)
        return out


class Analises:
    def __init__(self, b: Banco): self.b = b

    def ler(self, leilao, lote=None):
        if lote is None: return self.b.todos('SELECT * FROM analise_lote WHERE leilao=? ORDER BY lote', (leilao,))
        return self.b.um('SELECT * FROM analise_lote WHERE leilao=? AND lote=?', (leilao, lote))

    def salvar(self, leilao, lote, linha, origem, aviso, autor):
        cols = list(regra.CAMPOS) + regra.CALCULADOS + ['origem', 'aviso', 'autor', 'atualizado']
        vals = [linha.get(k) for k in regra.CAMPOS] + [linha.get(k) for k in regra.CALCULADOS] + [origem, aviso, autor, time.time()]
        self.b.con().execute(f'INSERT OR REPLACE INTO analise_lote (leilao, lote, {", ".join(cols)}) VALUES (?, ?, {", ".join("?" * len(cols))})',
                             [leilao, lote] + vals)

    def apagar(self, leilao, lote):
        return self.b.con().execute('DELETE FROM analise_lote WHERE leilao=? AND lote=?', (leilao, lote)).rowcount


class Leituras:
    def __init__(self, b: Banco): self.b = b

    def salvar(self, video, t, r):
        self.b.con().execute('INSERT INTO leituras (video, t, quando, ok, lote, lance, inicial, fase, titulo, erro) VALUES (?,?,?,?,?,?,?,?,?,?)',
                             (video, t, r.get('quando') or time.time(), int(not r.get('erro')), r.get('lote'), r.get('lance'), r.get('inicial'),
                              r.get('fase'), r.get('titulo'), r.get('erro')))

    def perto(self, video, t, antes=2.5, depois=0.6):
        """leitura OK mais próxima (de preferência logo antes) do ponto t do vídeo."""
        return self.b.um('SELECT * FROM leituras WHERE video=? AND ok=1 AND t BETWEEN ? AND ? ORDER BY ABS(t-?) LIMIT 1',
                         (video, t - antes, t + depois, t))

    def falha_perto(self, video, t):
        return self.b.um('SELECT * FROM leituras WHERE video=? AND ok=0 AND ABS(t-?)<1.5 ORDER BY quando DESC LIMIT 1', (video, t))

    def boas_entre(self, video, de, ate):
        return self.b.todos('SELECT * FROM leituras WHERE video=? AND ok=1 AND t BETWEEN ? AND ?', (video, de, ate))

    def mais_recente(self, video):
        return self.b.um('SELECT * FROM leituras WHERE video=? ORDER BY quando DESC, id DESC LIMIT 1', (video,))

    def ultima_ok(self, video):
        return self.b.um('SELECT * FROM leituras WHERE video=? AND ok=1 AND lote IS NOT NULL ORDER BY quando DESC, id DESC LIMIT 1', (video,))

    def indice(self, video):
        """{lote: primeiro t do vídeo em que a tela mostrou esse lote}."""
        return {r['lote']: r['t'] for r in self.b.con().execute(
            'SELECT lote, MIN(t) t FROM leituras WHERE video=? AND ok=1 AND lote IS NOT NULL GROUP BY lote', (video,))}


class Falas:
    def __init__(self, b: Banco): self.b = b

    def salvar(self, video, ts, txt, lote, valor):
        self.b.con().execute('INSERT OR IGNORE INTO falas (video, ts, txt, lote, valor) VALUES (?,?,?,?,?)', (video, ts, txt, lote, valor))

    def entre(self, video, de, ate, limite=40):
        return self.b.todos('SELECT ts, txt, lote, valor FROM falas WHERE video=? AND ts BETWEEN ? AND ? ORDER BY ts DESC LIMIT ?',
                            (video, de, ate, limite))[::-1]


class Planilhas:
    def __init__(self, b: Banco): self.b = b

    def salvar(self, leilao, arquivo, aba, conteudo):
        self.b.con().execute('INSERT OR REPLACE INTO planilhas VALUES (?,?,?,?,?)', (leilao, arquivo, aba, conteudo, time.time()))

    def buscar(self, leilao):
        return self.b.um('SELECT leilao, arquivo, aba, quando FROM planilhas WHERE leilao=?', (leilao,))


class Mercado:
    def __init__(self, b: Banco): self.b = b

    def salvar(self, leilao, lote, tipo, r, busca):
        self.b.con().execute('INSERT OR REPLACE INTO mercado VALUES (?,?,?,?,?,?,?,?,?)',
                             (leilao, lote, tipo, r and r['olx_mediana'], r and r['olx_n'], r and r['olx_exemplo'], r and r['olx_link'], busca, time.time()))

    def do_leilao(self, leilao):
        """{lote: {tipo: {...}}}"""
        out = {}
        for r in self.b.todos('SELECT * FROM mercado WHERE leilao=?', (leilao,)):
            out.setdefault(r['lote'], {})[r['tipo']] = r
        return out

    def renumerar(self, leilao, de, para):
        self.b.con().execute('UPDATE mercado SET lote=? WHERE leilao=? AND lote=?', (para, leilao, de))


class Favoritos:
    def __init__(self, b: Banco): self.b = b

    def do_leilao(self, leilao):
        return {r['lote'] for r in self.b.todos('SELECT lote FROM favoritos WHERE leilao=?', (leilao,))}

    def marcar(self, leilao, lote, sim=True):
        if sim: self.b.con().execute('INSERT OR IGNORE INTO favoritos VALUES (?,?,?)', (leilao, lote, time.time()))
        else: self.b.con().execute('DELETE FROM favoritos WHERE leilao=? AND lote=?', (leilao, lote))
        return sim


class PareceresIA:
    def __init__(self, b: Banco): self.b = b

    def salvar(self, leilao, lote, parecer, modelo):
        self.b.con().execute('INSERT OR REPLACE INTO parecer_ia VALUES (?,?,?,?,?)',
                             (leilao, lote, json.dumps(parecer, ensure_ascii=False), modelo, time.time()))

    def ler(self, leilao, lote):
        r = self.b.todos('SELECT * FROM parecer_ia WHERE leilao=? AND lote=?', (leilao, lote))
        return dict(parecer=json.loads(r[0]['json']), modelo=r[0]['modelo'], quando=r[0]['quando']) if r else None

    def do_leilao(self, leilao):
        return {r['lote'] for r in self.b.todos('SELECT lote FROM parecer_ia WHERE leilao=?', (leilao,))}

    def quando_do_leilao(self, leilao):
        """lote -> quando a análise profunda foi feita (para ordenar a tabela pela última análise)."""
        return {r['lote']: r['quando'] for r in self.b.todos('SELECT lote, quando FROM parecer_ia WHERE leilao=?', (leilao,))}


class Repositorios:
    """todos os repositórios sobre o mesmo arquivo."""
    def __init__(self, arquivo):
        self.banco = Banco(arquivo)
        self.leiloes, self.lotes, self.analises = Leiloes(self.banco), Lotes(self.banco), Analises(self.banco)
        self.leituras, self.falas, self.planilhas = Leituras(self.banco), Falas(self.banco), Planilhas(self.banco)
        self.mercado = Mercado(self.banco)
        self.favoritos = Favoritos(self.banco)
        self.pareceres_ia = PareceresIA(self.banco)
