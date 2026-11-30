"""Painel 2 dos leilões da Freitas — SQLite como fonte única; O VÍDEO MANDA (lote/lance/fase vêm da tela do vídeo).
Uso: python server.py   -> http://localhost:8766/?leilao=8204
Antes do leilão: python importar.py 8204  (lista do site + planilha + estimativa FIPE de todos os lotes)
"""
import json, os, threading, time
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import re
import db, freitas, leitor, cena, hls_proxy, vod, transcricao, ia, importar, planilha, analise

D = os.path.dirname(os.path.abspath(__file__))
PORTA = int(os.environ.get('PORT', 8766))
COMISSAO = 0.05
quero = {}            # leilão -> último pedido do navegador no modo ao vivo (o site só é consultado se alguém está olhando)
site = {'erro': None, 'lista_em': {}, 'lance_em': {}}

# ---------------- site da Freitas (modo leve: no máx. ~13 consultas/min) ----------------
def _cena_vivo_lote():
    v = leitor.live['video']
    r = db.ultima_leitura_ok(v) if v else None
    return r['lote'] if r and time.time() - r['quando'] < 60 else None

def ciclo_site():
    while True:
        for lid, quando in list(quero.items()):
            if time.time() - quando > 300: quero.pop(lid, None); continue
            try:
                if time.time() - site['lista_em'].get(lid, 0) > 60:
                    site['lista_em'][lid] = time.time()
                    lotes, aviso = freitas.lista(lid)
                    db.salvar_lotes(lid, lotes.values()); site['erro'] = aviso
                n = _cena_vivo_lote()
                if n and leitor.live['leilao'] == lid:
                    alvo = [n] + ([n + 1] if time.time() - site['lance_em'].get((lid, n + 1), 0) > 30 else [])
                    for k in alvo:
                        v, ts = freitas.lance_vivo(lid, k)
                        site['lance_em'][(lid, k)] = time.time()
                        if v > 0: db.lance_site(lid, k, v, ts)
                site['erro'] = None
            except Exception as e:
                site['erro'] = str(e)[:150]
        time.sleep(6)

# ---------------- live: acha a transmissão de agora no canal ----------------
live_manual = {'video': None}   # live escolhida pelo usuário colando o link (tem prioridade sobre a busca no canal)

def usar_live(video, lid):
    """link colado: se a transmissão estiver AO VIVO agora, o painel passa a tocar e ler a tela dela. -> 'ao_vivo' | 'gravacao' | erro"""
    st = vod.extrair(video).get('live_status')
    if st == 'is_live':
        live_manual['video'] = video
        leitor.live.update(video=video, leilao=lid, erro=None); hls_proxy.video_atual = video
        quero[lid] = time.time()
        return 'ao_vivo'
    return 'gravacao' if st in ('was_live', 'post_live', 'not_live', None) else str(st)

def vigia_canal():
    while True:
        try:
            if live_manual['video']:
                # link colado pelo usuário: só confere se ainda está no ar
                if vod.extrair(live_manual['video']).get('live_status') != 'is_live':
                    live_manual['video'] = None
                    leitor.live['video'] = hls_proxy.video_atual = None
            elif quero:
                vid = transcricao.achar_live()
                if vid != leitor.live['video']:
                    leitor.live['video'] = hls_proxy.video_atual = vid
            if quero and not live_manual['video']: leitor.live['leilao'] = max(quero, key=quero.get)
        except Exception as e:
            leitor.live['erro'] = f'procurando a live: {str(e)[:100]}'
        time.sleep(120 if leitor.live['video'] else 90)

_ultimo_vod = {'id': None, 'quando': 0}
def video_do_leilao(lid):
    l = db.leilao(lid)
    if l and l.get('video'): return l['video']
    if time.time() - _ultimo_vod['quando'] > 600:
        try: _ultimo_vod.update(id=transcricao.ultima_transmissao(), quando=time.time())
        except Exception: pass
    return _ultimo_vod['id']

# ---------------- cena (o que o card mostra) ----------------
# "último lote lido" = o último que o USUÁRIO viu no card (não a leitura mais recente do banco: a varredura de fundo
# lê pontos longe do vídeo — usar isso traria de volta o bug do card preso/pulando para outro carro, ex. RAM Rampage).
mostrado = {}   # video -> leitura mostrada (com 'quando' = hora em que foi mostrada)
def _com_ultimo(chave, r, ant, site_l=None):
    # chave = (aba do navegador, vídeo): cada aba tem o SEU último lote (duas abas em pontos diferentes não se misturam)
    c = cena.montar(r, mostrado.get(chave), ant, site=site_l)
    if c['estado'] == 'ok': mostrado[chave] = dict(r, quando=time.time(), lance=c['lance'])
    return c

def cena_reprise(lid, video, t, aba=''):
    leitor.posicao.setdefault(video, {})[aba] = (t, time.time())
    r = db.leitura_perto(video, t)
    if not r:
        leitor.pedir(video, t, 0, lid)
        falha = db.con().execute('SELECT * FROM leituras WHERE video=? AND ok=0 AND ABS(t-?)<1.5 ORDER BY quando DESC LIMIT 1', (video, t)).fetchone()
        r = dict(falha) if falha else None
    leitor.pedir(video, t + 2.5, 1, lid)        # já deixa o próximo pedaço lido
    ant = [dict(x) for x in db.con().execute('SELECT * FROM leituras WHERE video=? AND ok=1 AND t BETWEEN ? AND ?', (video, t - 20, t))]
    return _com_ultimo((aba, video), r, ant)

def cena_vivo(lid, ts=None, aba=''):
    v = leitor.live['video']
    if not v: return dict(estado='lendo', motivo='nenhuma live da Freitas no ar agora', lote=None, ultimo_lote=None, ha=None)
    if ts:
        r = db.leitura_perto(v, ts, 3, 0.8)
    else:
        x = db.con().execute('SELECT * FROM leituras WHERE video=? ORDER BY quando DESC LIMIT 1', (v,)).fetchone()
        r = dict(x) if x else None
    if r and time.time() - r['quando'] > 12 and not ts: r = None          # leitura velha: está travado, avisa
    site_l = None
    if r and r.get('lote'):
        x = db.con().execute('SELECT valor, lance_ts FROM lotes WHERE leilao=? AND lote=?', (lid, r['lote'])).fetchone()
        if x and x['valor']: site_l = {'valor': x['valor'], 'ts': x['lance_ts']}
    ant = [dict(x) for x in db.con().execute('SELECT * FROM leituras WHERE video=? AND ok=1 AND t BETWEEN ? AND ?',
                                               (v, (r or {}).get('t', time.time()) - 20, (r or {}).get('t', time.time())))]
    c = _com_ultimo((aba, v), r, ant, site_l)
    if not r and leitor.live['erro']: c['motivo'] = leitor.live['erro']
    return c

# ---------------- adicionar outro leilão pelo link ----------------
adicionando = {}   # leilão -> mensagem
def ler_link(txt):
    """link da Freitas (LeilaoId=8208) e/ou do YouTube (watch?v= / youtu.be/ / live/) -> (leilao, video)."""
    lid = re.search(r'leil[aã]oId=(\d+)', txt, re.I) or re.search(r'/leiloes?/(\d{4,6})', txt, re.I)
    vid = re.search(r'(?:v=|youtu\.be/|/live/|/shorts/)([\w-]{11})', txt)
    return (int(lid.group(1)) if lid else None), (vid.group(1) if vid else None)

def _importar_bg(lid):
    try:
        c = importar.importar(lid, log=lambda m: adicionando.__setitem__(lid, m))
        adicionando[lid] = f'pronto: {sum(c.values())} lotes analisados/marcados'
    except Exception as e:
        adicionando[lid] = f'erro: {str(e)[:150]}'

def fipe_est_tipo(titulo):
    import fipe_est
    return fipe_est.tipo_veiculo(titulo)

# ---------------- falas ----------------
transcricao.ao_falar = lambda video, fim, txt, lote, valor: db.salvar_fala(video, fim, txt, lote, valor)

class H(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=D, **k)
    def log_message(self, *a): pass
    def end_headers(self):
        # páginas e scripts nunca ficam guardados no navegador: sempre vem a versão nova do painel
        if not self.path.startswith('/hls/'): self.send_header('Cache-Control', 'no-store')
        super().end_headers()
    def json(self, d):
        b = json.dumps(d, ensure_ascii=False).encode('utf-8')
        self.send_response(200); self.send_header('Content-Type', 'application/json; charset=utf-8'); self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        u = urlparse(self.path); q = {k: v[0] for k, v in parse_qs(u.query).items()}
        lid = int(q['leilao']) if q.get('leilao', '').isdigit() else 8204
        try:
            if u.path == '/api/estado':
                if not db.lotes(lid) and lid not in adicionando:          # leilão novo: importa sozinho (1 consulta ao site + FIPE)
                    adicionando[lid] = 'importando lotes e FIPE…'
                    threading.Thread(target=_importar_bg, args=(lid,), daemon=True).start()
                if q.get('modo') == 'vivo': quero[lid] = time.time()
                vid = video_do_leilao(lid); vinfo = None
                if q.get('modo') == 'reprise' and vid:
                    try: vinfo = vod.publico(vid)
                    except Exception as e: vinfo = {'video': vid, 'erro': str(e)[:150]}
                    if vinfo and vinfo.get('duracao'): leitor.varrer(vid, vinfo['duracao'], lid)
                return self.json(dict(leilao=lid, agora=time.time(), comissao=COMISSAO, lotes=db.lotes(lid), vod=vinfo,
                                      live=dict(video=leitor.live['video'], erro=leitor.live['erro']),
                                      site=dict(erro=site['erro'], consultas_min=freitas.consultas_ultimo_minuto()),
                                      planilha=db.planilha(lid), ocr=dict(leitor.stats), ia={k[1]: v for k, v in ia.status.items() if k[0] == lid}, ia_todos=ia.fila_status(lid), indice=leitor.indice(vid) if vid and q.get('modo') == 'reprise' else {}))
            if u.path == '/api/leiloes':
                analise._tabela()
                ls = [dict(r) for r in db.con().execute("""SELECT e.id, e.nome, e.data, e.video,
                        (SELECT COUNT(*) FROM lotes l WHERE l.leilao=e.id) AS lotes,
                        (SELECT COUNT(*) FROM analise_lote a WHERE a.leilao=e.id AND a.origem IN ('planilha','ia','manual')) AS analisados,
                        (SELECT COUNT(*) FROM analise_lote a WHERE a.leilao=e.id AND a.origem='fipe') AS estimados
                        FROM leiloes e ORDER BY e.data, e.id""")]
                return self.json(dict(leiloes=ls, adicionando={str(k): v for k, v in adicionando.items()}))
            if u.path == '/api/adicionar':
                nl, nv = ler_link(q.get('link', ''))
                nl = nl or (lid if nv else None)
                if not nl: return self.json(dict(erro='não achei o número do leilão no link (precisa ter LeilaoId=...)'))
                db.salvar_leilao(nl, None, None, nv)
                if not db.lotes(nl) and nl not in adicionando:
                    adicionando[nl] = 'importando lotes e FIPE…'
                    threading.Thread(target=_importar_bg, args=(nl,), daemon=True).start()
                tipo = None
                if nv:
                    try: tipo = usar_live(nv, nl)
                    except Exception as e: tipo = f'erro ao abrir o vídeo: {str(e)[:100]}'
                txt = {'ao_vivo': ' · live AO VIVO: tocando no painel', 'gravacao': ' · gravação aberta no painel'}.get(tipo, f' · {tipo}' if tipo else '')
                return self.json(dict(leilao=nl, video=nv, ao_vivo=tipo == 'ao_vivo', msg=adicionando.get(nl, 'leilão já importado') + txt))
            if u.path == '/api/planilha_modelo':
                # Excel modelo já com os lotes do leilão (FIPE/estimativas) para analisar com calma antes
                b = planilha.modelo(lid if db.lotes(lid) else None)
                self.send_response(200)
                self.send_header('Content-Type', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
                self.send_header('Content-Disposition', f'attachment; filename="analise_leilao_{lid}.xlsx"')
                self.end_headers(); self.wfile.write(b); return
            if u.path == '/api/analise':
                # CRUD da análise (ler). Sempre por leilão: ?leilao=8204[&lote=34]
                if q.get('lote'): return self.json(analise.ler(lid, int(q['lote'])) or {'erro': 'sem análise para este lote'})
                return self.json(dict(leilao=lid, analises=analise.ler(lid)))
            if u.path == '/api/analise/tabela':
                return self.json(dict(leilao=lid, lotes=analise.tabela(lid), leiloes=[dict(r) for r in db.con().execute('SELECT id, nome FROM leiloes ORDER BY data, id')]))
            if u.path == '/analises': self.path = '/analises.html'; return super().do_GET()
            if u.path == '/api/analise/campos':
                return self.json(dict(campos={k: dict(coluna=v[0], tipo=v[1], explicacao=v[2]) for k, v in analise.CAMPOS.items()},
                                      calculados=analise.CALCULADOS, premissas=analise.PREMISSAS, regra=analise.__doc__))
            if u.path == '/api/lote_info':
                # o que a IA precisa saber de UM lote deste leilão (título, ano, status, ficha do site, FIPE oficial)
                return self.json(ia.coletar(lid, int(q['lote'])))
            if u.path == '/api/video_info':
                _, nv = ler_link(q.get('link', ''))
                if not nv: return self.json(dict(erro='não achei um vídeo do YouTube nesse link'))
                try:
                    i = vod.extrair(nv)
                    return self.json(dict(video=nv, titulo=i.get('title'), canal=i.get('channel') or i.get('uploader'), duracao=i.get('duration'),
                                          ao_vivo=i.get('live_status') == 'is_live', miniatura=f'https://i.ytimg.com/vi/{nv}/mqdefault.jpg'))
                except Exception as e:
                    return self.json(dict(erro=f'esse vídeo não abriu: {str(e)[:150]}'))
            if u.path == '/api/fipe/opcoes':
                # versões FIPE parecidas com o lote (para o usuário escolher quando a automática não confere)
                x = db.con().execute('SELECT titulo, ano FROM lotes WHERE leilao=? AND lote=?', (lid, int(q['lote']))).fetchone()
                if not x: return self.json(dict(erro='lote não existe neste leilão'))
                if fipe_est_tipo(x['titulo']) != 'carro':
                    f = __import__('fipe_est').fipe_tipo(x['titulo'], x['ano'], fipe_est_tipo(x['titulo']))
                    return self.json(dict(opcoes=[dict(modelo=f['modelo'], valor=f['now'], confere=True)] if f else []))
                return self.json(dict(opcoes=__import__('fipe_est').opcoes(x['titulo'], x['ano'])))
            if u.path == '/api/ia/config':
                if q.get('ligar') in ('0', '1'): ia.usar_ia['ligada'] = q['ligar'] == '1'
                return self.json(dict(ia.usar_ia))
            if u.path == '/api/ia/todos':
                return self.json(ia.pedir_todos(lid))
            if u.path == '/api/ia':
                return self.json(ia.pedir(lid, int(q['lote'])))
            if u.path == '/api/cena':
                if q.get('modo') == 'reprise':
                    return self.json(cena_reprise(lid, q['video'], float(q['t']), q.get('aba', '')))
                quero[lid] = time.time()
                return self.json(cena_vivo(lid, float(q['ts']) if q.get('ts') else None, q.get('aba', '')))
            if u.path == '/api/fala':
                # a transcrição (GPU) só liga quando o usuário abre a caixa "fala"
                transcricao.iniciar('auto')
                if q.get('ts'):
                    ts = float(q['ts'])
                    if q.get('voltado') == '1': transcricao.posicao.update(ts=ts, quando=time.time(), video=q.get('video'))
                    else: transcricao.posicao.clear()
                    vids = [x for x in (q.get('video'), leitor.live['video']) if x]
                    linhas = [f for v in vids for f in db.falas(v, ts - 120, ts + 1)]
                else: linhas = []
                tr = transcricao.foto()
                return self.json(dict(linhas=linhas, modelo=tr.get('modelo'), erro=tr.get('erro'), ativo=tr.get('ativo')))
            if u.path.startswith('/hls/'):
                if u.path == '/hls/master.m3u8': body, tipo = hls_proxy.master(), 'application/vnd.apple.mpegurl'
                elif u.path in ('/hls/v.m3u8', '/hls/a.m3u8'): body, tipo = hls_proxy.playlist(u.path[5]), 'application/vnd.apple.mpegurl'
                elif u.path == '/hls/seg': body, tipo = hls_proxy.segmento(q['u']), 'video/mp2t'
                else: body = None
                if body is None: self.send_error(404); return
                if isinstance(body, str): body = body.encode()
                self.send_response(200); self.send_header('Content-Type', tipo); self.send_header('Cache-Control', 'no-store')
                self.end_headers(); self.wfile.write(body); return
        except Exception as e:
            try: self.send_error(500, str(e)[:100])
            except Exception: pass
            return
        if u.path == '/': self.path = '/index.html'
        return super().do_GET()

    def _crud(self, metodo):
        u = urlparse(self.path); q = {k: v[0] for k, v in parse_qs(u.query).items()}
        try:
            lid, n = int(q['leilao']), int(q['lote'])
        except (KeyError, ValueError):
            return self.json(dict(erro='informe ?leilao=...&lote=...'))
        try:
            if metodo == 'DELETE': return self.json(dict(apagados=analise.apagar(lid, n)))
            corpo = json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0)) or b'{}')
            return self.json(analise.gravar(lid, n, corpo, origem=q.get('origem', 'ia'), autor=q.get('autor'), substituir=metodo == 'PUT'))
        except analise.Invalido as e:
            return self.json(dict(erro=str(e)))
        except ValueError:
            return self.json(dict(erro='o corpo precisa ser JSON'))

    def do_PUT(self):
        if urlparse(self.path).path == '/api/analise': return self._crud('PUT')
        self.send_error(404)

    def do_PATCH(self):
        if urlparse(self.path).path == '/api/analise': return self._crud('PATCH')
        self.send_error(404)

    def do_DELETE(self):
        if urlparse(self.path).path == '/api/analise': return self._crud('DELETE')
        self.send_error(404)

    def do_POST(self):
        u = urlparse(self.path); q = {k: v[0] for k, v in parse_qs(u.query).items()}
        lid = int(q['leilao']) if q.get('leilao', '').isdigit() else 8204
        if u.path == '/api/analise': return self._crud('PATCH')       # POST = cria/atualiza só os campos enviados
        if u.path != '/api/planilha': self.send_error(404); return
        try:
            n = int(self.headers.get('Content-Length') or 0)
            if n > 30_000_000: return self.json(dict(erro='planilha grande demais'))
            conteudo = self.rfile.read(n)
            abas = planilha.abas(conteudo)
            if not abas: return self.json(dict(erro='não achei nenhuma aba com a coluna "Lote" (use a planilha modelo)'))
            aba = q.get('aba') or (abas[0] if len(abas) == 1 else None)
            if not aba: return self.json(dict(abas=abas))            # várias abas: o usuário escolhe
            if not db.lotes(lid): return self.json(dict(erro='os lotes deste leilão ainda estão sendo importados; tente de novo em instantes'))
            r = planilha.importar(lid, conteudo, aba)
            db.salvar_planilha(lid, q.get('nome'), aba, conteudo)
            return self.json(dict(r, abas=abas))
        except Exception as e:
            return self.json(dict(erro=f'não consegui ler a planilha: {str(e)[:200]}'))

if __name__ == '__main__':
    db.con()
    for k, (nome, data) in importar.NOMES.items():
        if not db.leilao(k): db.salvar_leilao(k, nome, data, importar.VIDEOS.get(k))
    if not db.lotes(8204):
        import importar; importar.importar(8204, offline=True)
    leitor.iniciar()
    threading.Thread(target=ciclo_site, daemon=True).start()
    threading.Thread(target=vigia_canal, daemon=True).start()
    print(f'Painel 2 em http://localhost:{PORTA}/?leilao=8204', flush=True)
    ThreadingHTTPServer(('127.0.0.1', PORTA), H).serve_forever()
