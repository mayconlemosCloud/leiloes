"""Fila de leituras da tela do vídeo (OCR). Tudo o que é lido vai para a tabela `leituras` do SQLite.
Prioridade: 0 = ponto que o usuário está vendo · 1 = um pouco à frente (para não atrasar) · 2 = varredura do vídeo (índice "ir para lote").
Ao vivo: a cada ~2 s lê o último pedaço do HLS da live.
"""
import heapq, itertools, threading, time
import db, quadro, hls_proxy

_fila, _cont, _trava = [], itertools.count(), threading.Condition()
_em_curso = set()
posicao = {}           # video -> {aba: (t, quando)} último ponto pedido por cada aba do navegador
varridos = set()
stats = {'lidas': 0, 'falhas': 0, 'ms_ocr': 0.0}

def _chave(video, t): return (video, round(t * 2))

def pedir(video, t, prio=0, leilao=None):
    with _trava:
        k = _chave(video, t)
        if k in _em_curso: return
        _em_curso.add(k)
        n = next(_cont)
        heapq.heappush(_fila, (prio, -n if prio < 2 else t, n, video, t, leilao))   # o pedido mais novo primeiro
        _trava.notify()

def _ler(video, t, leilao):
    t0 = time.time()
    titulos = db.titulos(leilao) if leilao else None
    r = quadro.ler_vod(video, t, titulos=titulos)
    stats['ms_ocr'] = (time.time() - t0) * 1000
    stats['lidas' if not r.get('erro') else 'falhas'] += 1
    db.salvar_leitura(video, t, r)
    return r

def _trabalhador():
    while True:
        with _trava:
            while not _fila: _trava.wait()
            prio, _, _, video, t, leilao = heapq.heappop(_fila)
        try:
            # pedido velho: nenhuma aba está mais perto desse ponto do vídeo -> descarta
            abas = [p for p in posicao.get(video, {}).values() if time.time() - p[1] < 30]
            if prio < 2 and abas and all(abs(p[0] - t) > 12 for p in abas): continue
            if db.leitura_perto(video, t, 0.4, 0.4): continue
            _ler(video, t, leilao)
        except Exception:
            pass
        finally:
            with _trava: _em_curso.discard(_chave(video, t))

def varrer(video, duracao, leilao, passo=30):
    """lê 1 quadro a cada `passo` s do vídeo inteiro, com prioridade baixa: vira o índice 'ir para o lote'."""
    if video in varridos or not duracao: return
    varridos.add(video)
    for t in range(15, int(duracao), passo):
        if not db.leitura_perto(video, t, 1, 1): pedir(video, float(t), 2, leilao)

def indice(video):
    """{lote: primeiro t do vídeo em que a tela mostrou esse lote}."""
    out = {}
    for r in db.con().execute('SELECT lote, MIN(t) t FROM leituras WHERE video=? AND ok=1 AND lote IS NOT NULL GROUP BY lote', (video,)):
        out[r['lote']] = r['t']
    return out

# ---------------- ao vivo ----------------
live = {'video': None, 'leilao': None, 'erro': None, 'ultima': 0}

def ler_ao_vivo(ts=None):
    p = hls_proxy.pedaco_video(ts)
    if not p: return {'erro': 'live sem vídeo agora'}, ts
    dados, dentro, quando = p
    png = quadro.png_de_ts(dados, dentro)
    if not png: return {'erro': 'não consegui ler a imagem da live agora'}, quando
    titulos = db.titulos(live['leilao']) if live['leilao'] else None
    return quadro.conferir(quadro.ler_png(png), titulos), quando

def _vigia_live():
    while True:
        t0 = time.time()
        if live['video']:
            try:
                r, quando = ler_ao_vivo()
                live['erro'] = r.get('erro')
                db.salvar_leitura(live['video'], quando or time.time(), r)
                live['ultima'] = time.time()
            except Exception as e:
                live['erro'] = str(e)[:150]
                db.salvar_leitura(live['video'], time.time(), {'erro': live['erro']})
        time.sleep(max(0.3, 2.0 - (time.time() - t0)))

def iniciar(n=2):
    for _ in range(n): threading.Thread(target=_trabalhador, daemon=True).start()
    threading.Thread(target=_vigia_live, daemon=True).start()
