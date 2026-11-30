"""Banco SQLite do painel (fonte única). Arquivo: painel2/leilao.db (modo WAL: leitura e escrita ao mesmo tempo sem travar).
Os dados ao vivo não precisam durar; a análise vem da importação (importar.py).
"""
import json, os, sqlite3, threading, time

D = os.path.dirname(os.path.abspath(__file__))
ARQ = os.environ.get('LEILAO_DB', os.path.join(D, 'leilao.db'))

ESQUEMA = """
CREATE TABLE IF NOT EXISTS leiloes (
  id INTEGER PRIMARY KEY, nome TEXT, data TEXT, video TEXT, atualizado REAL);
CREATE TABLE IF NOT EXISTS lotes (
  leilao INTEGER, lote INTEGER, titulo TEXT, ano TEXT, status TEXT, valor REAL, tem_lance INTEGER,
  lance_ts REAL, atualizado REAL, PRIMARY KEY (leilao, lote));
DROP TABLE IF EXISTS analise;                         -- antiga (JSON); a análise agora é a tabela analise_lote (colunas da planilha)
CREATE TABLE IF NOT EXISTS lances (
  leilao INTEGER, lote INTEGER, ts REAL, valor REAL, fonte TEXT, UNIQUE (leilao, lote, ts, valor));
CREATE TABLE IF NOT EXISTS leituras (                 -- o que estava escrito na tela do vídeo
  id INTEGER PRIMARY KEY, video TEXT, t REAL,          -- t: segundos do vídeo (gravação) ou horário real (live)
  quando REAL, ok INTEGER, lote INTEGER, lance REAL, inicial REAL, fase TEXT, titulo TEXT, erro TEXT);
CREATE INDEX IF NOT EXISTS ix_leit ON leituras (video, t);
CREATE TABLE IF NOT EXISTS planilhas (               -- planilha de análise carregada (fica DENTRO do banco: nada de arquivo solto)
  leilao INTEGER, arquivo TEXT, aba TEXT, conteudo BLOB, quando REAL, PRIMARY KEY (leilao));
CREATE TABLE IF NOT EXISTS falas (
  id INTEGER PRIMARY KEY, video TEXT, ts REAL, txt TEXT, lote INTEGER, valor REAL, UNIQUE (video, ts));
"""

_local = threading.local()

def con():
    """uma conexão por thread (sqlite3 não gosta de dividir conexão entre threads)."""
    c = getattr(_local, 'c', None)
    if c is None or getattr(_local, 'arq', None) != ARQ:
        c = sqlite3.connect(ARQ, timeout=10, isolation_level=None)   # autocommit: cada escrita já vale
        c.row_factory = sqlite3.Row
        c.execute('PRAGMA journal_mode=WAL'); c.execute('PRAGMA synchronous=NORMAL')
        c.executescript(ESQUEMA)
        _local.c, _local.arq = c, ARQ
    return c

def usar(arq):
    """troca o arquivo do banco (testes usam um banco temporário)."""
    global ARQ
    ARQ = arq

# ---------------- lotes ----------------
def salvar_lotes(leilao, lotes, agora=None):
    agora = agora or time.time()
    c = con()
    c.execute('BEGIN')
    for l in lotes:
        c.execute("""INSERT INTO lotes (leilao, lote, titulo, ano, status, valor, tem_lance, lance_ts, atualizado) VALUES (?,?,?,?,?,?,?,?,?)
                     ON CONFLICT (leilao, lote) DO UPDATE SET titulo=excluded.titulo, ano=excluded.ano, status=excluded.status,
                       valor=MAX(COALESCE(lotes.valor,0), excluded.valor), tem_lance=MAX(lotes.tem_lance, excluded.tem_lance),
                       lance_ts=COALESCE(excluded.lance_ts, lotes.lance_ts), atualizado=excluded.atualizado""",
                  (leilao, l['lote'], l['titulo'], l['ano'], l['status'], l['valor'], int(l.get('tem_lance', 0)), l.get('lance_ts'), agora))
    c.execute('COMMIT')

def lance_site(leilao, lote, valor, ts):
    """lance lido no site: entra no histórico e sobe o valor do lote (lance nunca desce)."""
    c = con()
    c.execute('INSERT OR IGNORE INTO lances VALUES (?,?,?,?,?)', (leilao, lote, ts or time.time(), valor, 'site'))
    c.execute('UPDATE lotes SET valor=MAX(COALESCE(valor,0), ?), tem_lance=1, lance_ts=COALESCE(?, lance_ts), atualizado=? WHERE leilao=? AND lote=?',
              (valor, ts, time.time(), leilao, lote))

def status_lote(leilao, lote, status):
    con().execute('UPDATE lotes SET status=?, atualizado=? WHERE leilao=? AND lote=?', (status, time.time(), leilao, lote))

def lotes(leilao):
    """lista de lotes com a análise (tabela analise_lote, mesmas colunas da planilha) já no formato do painel."""
    import analise, fipe_est
    c = con(); c.execute(analise.ESQUEMA)
    rs = c.execute("""SELECT l.leilao AS lid, l.lote AS n, l.titulo, l.ano AS ano_site, l.status, l.valor, l.tem_lance, l.lance_ts, a.*
                      FROM lotes l LEFT JOIN analise_lote a ON a.leilao=l.leilao AND a.lote=l.lote WHERE l.leilao=? ORDER BY l.lote""", (leilao,)).fetchall()
    hist = {}
    for r in c.execute('SELECT lote, ts, valor FROM lances WHERE leilao=? ORDER BY ts', (leilao,)):
        hist.setdefault(r['lote'], []).append([r['ts'], r['valor']])
    out = []
    for r in rs:
        r = dict(r)
        f = analise.faixa(r) if r.get('origem') and r['origem'] != 'sem' else None
        out.append(dict(lote=r['n'], titulo=r['titulo'], ano=r['ano_site'], status=r['status'], valor=r['valor'] or 0, tem_lance=bool(r['tem_lance']),
                        lance_ts=r['lance_ts'], faixa=f, origem=r.get('origem') or 'sem', veiculo=fipe_est.tipo_veiculo(r['titulo']),
                        aviso=r.get('aviso'), hist=hist.get(r['n'], [])[-8:]))
    return out

def titulos(leilao):
    return {r['lote']: r['titulo'] for r in con().execute('SELECT lote, titulo FROM lotes WHERE leilao=?', (leilao,))}

# ---------------- análise ----------------
# chaves antigas (faixas.json / estudo.json / estimativa) -> colunas da planilha
_DE_PARA = {'nome': 'carro', 'olx': 'olx_mediana', 'olx_ex': 'olx_exemplo', 'defeito': 'defeitos', 'perfil': 'perfil_desconto',
            'chines': 'chineses_texto', 'exposicao': 'exposicao_chineses', 'caindo': 'ja_caindo', 'desconto': 'desconto_total'}

def salvar_analise(leilao, lote, origem, veiculo, dados, fipe_confere=None, aviso=None):
    """grava na tabela única analise_lote (as contas de lance são refeitas pela regra da planilha)."""
    import analise
    d = {}
    for k, v in (dados or {}).items():
        k2 = _DE_PARA.get(k, k)
        if k2 in analise.CAMPOS and (k2 not in d or k == k2): d[k2] = v
    if 'tipo' not in d and veiculo in ('moto', 'caminhao'): d['tipo'] = 'Moto' if veiculo == 'moto' else 'Caminhão'
    if fipe_confere is False and not aviso: aviso = 'versão FIPE não confere com o título do lote'
    analise.gravar(leilao, lote, d, origem=origem, autor='importação', substituir=True, aviso=aviso)

# ---------------- leituras da tela ----------------
def salvar_leitura(video, t, r):
    con().execute('INSERT INTO leituras (video, t, quando, ok, lote, lance, inicial, fase, titulo, erro) VALUES (?,?,?,?,?,?,?,?,?,?)',
                  (video, t, r.get('quando') or time.time(), int(not r.get('erro')), r.get('lote'), r.get('lance'), r.get('inicial'), r.get('fase'),
                   r.get('titulo'), r.get('erro')))

def leitura_perto(video, t, antes=2.5, depois=0.6):
    """leitura OK mais próxima (de preferência logo antes) do ponto t do vídeo."""
    r = con().execute('SELECT * FROM leituras WHERE video=? AND ok=1 AND t BETWEEN ? AND ? ORDER BY ABS(t-?) LIMIT 1',
                      (video, t - antes, t + depois, t)).fetchone()
    return dict(r) if r else None

def ultima_leitura_ok(video, com_lote=True, ate_t=None):
    q = 'SELECT * FROM leituras WHERE video=? AND ok=1' + (' AND lote IS NOT NULL' if com_lote else '')
    args = [video]
    if ate_t is not None: q += ' AND t<=?'; args.append(ate_t)
    r = con().execute(q + ' ORDER BY quando DESC LIMIT 1', args).fetchone()
    return dict(r) if r else None

# ---------------- falas ----------------
def salvar_fala(video, ts, txt, lote, valor):
    con().execute('INSERT OR IGNORE INTO falas (video, ts, txt, lote, valor) VALUES (?,?,?,?,?)', (video, ts, txt, lote, valor))

def falas(video, de, ate, limite=40):
    return [dict(r) for r in con().execute('SELECT ts, txt, lote, valor FROM falas WHERE video=? AND ts BETWEEN ? AND ? ORDER BY ts DESC LIMIT ?',
                                           (video, de, ate, limite))][::-1]

# ---------------- leilões ----------------
def salvar_leilao(lid, nome=None, data=None, video=None):
    con().execute("""INSERT INTO leiloes (id, nome, data, video, atualizado) VALUES (?,?,?,?,?)
                     ON CONFLICT (id) DO UPDATE SET nome=COALESCE(excluded.nome, nome), data=COALESCE(excluded.data, data),
                     video=COALESCE(excluded.video, video), atualizado=excluded.atualizado""", (lid, nome, data, video, time.time()))

def leilao(lid):
    r = con().execute('SELECT * FROM leiloes WHERE id=?', (lid,)).fetchone()
    return dict(r) if r else None

def salvar_planilha(leilao, arquivo, aba, conteudo):
    con().execute('INSERT OR REPLACE INTO planilhas VALUES (?,?,?,?,?)', (leilao, arquivo, aba, conteudo, time.time()))

def planilha(leilao):
    r = con().execute('SELECT leilao, arquivo, aba, quando FROM planilhas WHERE leilao=?', (leilao,)).fetchone()
    return dict(r) if r else None
