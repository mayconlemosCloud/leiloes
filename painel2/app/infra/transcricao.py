"""Transcrição ao vivo da transmissão da Freitas no YouTube (roda local, sem custo de IA).
yt-dlp acha o áudio da live -> ffmpeg converte para 16 kHz -> faster-whisper transcreve em português
-> regra simples acha "lote 47", "dou-lhe uma/duas", "vendido".
Teste sozinho:  python transcricao.py IGGMYmwIgGo
"""
import os, re, subprocess, sys, threading, time, urllib.request
import numpy as np
from ..dominio.valores import valores_falados

SR = 16000
BLOCO = 6      # segundos de áudio por transcrição
SOBRA = 1.5    # segundos repetidos do bloco anterior (para não cortar "lote qua|renta")
# sem números no texto-guia: o Whisper às vezes repete o guia, e um número aqui virava um lote falso
PROMPT = 'Leilão de veículos. Lote número, mil reais, dou-lhe uma, dou-lhe duas, condicional.'

estado = dict(ativo=False, erro=None, video=None, linhas=[], lote=None, lote_ts=None, modelo=None, valor=None, valor_ts=None, valor_fim=None, linhas_rep=[])
# palavras que o leiloeiro usa (ajudam o reconhecimento; sem números para não virarem lote/valor falso)
HOTWORDS = 'dou-lhe uma, dou-lhe duas, condicional, repasse, oferta online, lance inicial, incremento, arrematado, homologando, plateia, lote número'
GRAVAR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'gravacoes')
_trava = threading.Lock()
ao_falar = None   # função (video, horario_real, texto, lote, valor) chamada a cada trecho transcrito -> SQLite
posicao = {}   # {'ts': horário da live que o vídeo está mostrando, 'quando': time.time()} — enviado pelo painel quando o vídeo é voltado

# ---------- números por extenso (até 999) ----------
UN = {'zero': 0, 'um': 1, 'uma': 1, 'dois': 2, 'duas': 2, 'tres': 3, 'três': 3, 'quatro': 4, 'cinco': 5, 'seis': 6, 'sete': 7, 'oito': 8,
      'nove': 9, 'dez': 10, 'onze': 11, 'doze': 12, 'treze': 13, 'catorze': 14, 'quatorze': 14, 'quinze': 15, 'dezesseis': 16,
      'dezessete': 17, 'dezoito': 18, 'dezenove': 19, 'vinte': 20, 'trinta': 30, 'quarenta': 40, 'cinquenta': 50, 'sessenta': 60,
      'setenta': 70, 'oitenta': 80, 'noventa': 90, 'cem': 100, 'cento': 100, 'duzentos': 200, 'trezentos': 300, 'quatrocentos': 400,
      'quinhentos': 500, 'seiscentos': 600, 'setecentos': 700, 'oitocentos': 800, 'novecentos': 900}

def numero_apos(txt):
    """lê o número logo depois de 'lote' (algarismos ou por extenso), aceitando 'número,' no meio."""
    m = re.match(r'\s*(número|numero|n[º°o.]+)?[\s,.:]*(\d{1,3})(?![\d.,]*\d|\w)', txt, re.I)
    if m: return int(m.group(2))
    m = re.match(r'\s*(número|numero|n[º°o.]+)?[\s,.:]*([a-zà-ú]+(?:\s+e\s+[a-zà-ú]+)*)', txt, re.I)
    if not m: return None
    ps = [p for p in m.group(2).lower().split() if p != 'e']
    if any(p not in UN for p in ps): ps = ps[:1] if ps and ps[0] in UN else []
    if not ps or (ps in (['um'], ['uma']) and not m.group(1)): return None    # "lote uma oferta" não é lote 1
    return sum(UN[p] for p in ps) or None

def achar_lote(txt):
    ult = None
    for m in re.finditer(r'\blote\b', txt, re.I):
        resto = txt[m.end():]
        n = numero_apos(resto)
        # "lote 57 mil" / "lote número, trinta mil" / "lote 52 e 500" = valor em reais, não número de lote
        valor = re.match(r'\s*(?:número|numero|n[º°o.]+)?[\s,.:]*(?:\d{1,3}|[a-zà-ú]+(?:\s+e\s+[a-zà-ú]+)*)\s*(?:mil\b|e\s+\d{3}\b)', resto[:45], re.I)
        if n and not valor: ult = n
    return ult

# ---------- captura ----------
OPC = {'quiet': True, 'no_warnings': True, 'js_runtimes': {'node': {}}}

def ultima_transmissao(canal='https://www.youtube.com/@freitasleiloeiro/streams'):
    """id da transmissão mais recente do canal (ao vivo ou já encerrada)."""
    import yt_dlp
    with yt_dlp.YoutubeDL(dict(OPC, extract_flat=True, playlistend=3)) as y:
        for e in y.extract_info(canal, download=False).get('entries', []):
            if e.get('live_status') in ('is_live', 'was_live', 'post_live'): return e['id']
    return None

def reprise_vod(modelo, segundos):
    """Sem live: transcreve o trecho que o vídeo (player do YouTube) está mostrando — busca só os pedaços de 5 s de áudio."""
    from . import youtube as vod
    fim_loop = time.time() + segundos
    feitos = estado.setdefault('_feitos_vod', set())
    while time.time() < fim_loop:
        pos = posicao.get('ts') if time.time() - posicao.get('quando', 0) < 8 else None
        vid_id = posicao.get('video')
        if not pos or not vid_id: time.sleep(1); continue
        try: c = vod.info(vid_id)
        except Exception as e: estado['erro'] = f'gravação: {e}'; time.sleep(5); continue
        if (not c['frags'] and not c.get('aurl')) or not c['inicio']: time.sleep(2); continue
        k0 = int((pos - c['inicio']) // c['dur_frag'])
        total = len(c['frags']) or int((c['duracao'] or 0) // c['dur_frag']) + 1
        alvo = [k for k in range(k0 - 1, k0 + 3) if 0 <= k < total and (vid_id, k) not in feitos]
        if not alvo: time.sleep(0.7); continue
        k = alvo[0]
        try:
            if c['frags']:
                dados = urllib.request.urlopen(urllib.request.Request(c['frags'][k], headers={'User-Agent': 'Mozilla/5.0'}), timeout=15).read()
                audio = decodificar(dados)
            else:   # gravação já processada: arquivo inteiro, o ffmpeg busca só o trecho
                r = subprocess.run(['ffmpeg', '-loglevel', 'quiet', '-ss', f"{k * c['dur_frag']:.2f}", '-t', f"{c['dur_frag'] + 0.3:.2f}", '-i', c['aurl'],
                                    '-vn', '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'], capture_output=True, timeout=30)
                audio = np.frombuffer(r.stdout, dtype=np.int16).astype(np.float32) / 32768
        except Exception:
            c['quando'] = 0; time.sleep(1); continue      # URL expirou: renova na próxima
        feitos.add((vid_id, k))
        if not len(audio): continue
        segs, _ = modelo.transcribe(audio, language='pt', beam_size=1, vad_filter=True, initial_prompt=PROMPT, hotwords=HOTWORDS,
                                    condition_on_previous_text=False)
        txt = ' '.join(x.text.strip() for x in segs).strip()
        if not txt: continue
        fim = c['inicio'] + k * c['dur_frag'] + len(audio) / SR
        with _trava:
            vs = valores_falados(txt)
            linhas = [l for l in estado['linhas_rep'] if abs(l[2] - fim) > 1] + [[time.time(), txt, fim, achar_lote(txt), vs[-1] if vs else None]]
            estado['linhas_rep'] = sorted(linhas, key=lambda l: l[2])[-600:]
        _avisar(vid_id, fim, txt, achar_lote(txt), vs[-1] if vs else None)

def achar_live(canal='https://www.youtube.com/@freitasleiloeiro/streams'):
    """pega a transmissão AO VIVO de agora no canal da Freitas."""
    import yt_dlp
    with yt_dlp.YoutubeDL(dict(OPC, extract_flat=True, playlistend=5)) as y:
        for e in y.extract_info(canal, download=False).get('entries', []):
            if e.get('live_status') == 'is_live': return e['id']
    return None

def url_audio(video):
    """playlist HLS só de áudio (itag 234/233): cada pedaço vem com o horário real (PROGRAM-DATE-TIME)."""
    import yt_dlp
    with yt_dlp.YoutubeDL(dict(OPC, noplaylist=True)) as y:
        info = y.extract_info(f'https://www.youtube.com/watch?v={video}', download=False)
    aud = [f for f in info['formats'] if f['format_id'] in ('234', '233') and f.get('protocol', '').startswith('m3u8')]
    return sorted(aud, key=lambda f: f['format_id'])[-1]['url']

def ler_playlist(url):
    from datetime import datetime
    txt = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=10).read().decode()
    seq = int(re.search(r'#EXT-X-MEDIA-SEQUENCE:(\d+)', txt).group(1))
    segs, pdt, dur = [], None, 5.0
    for linha in txt.splitlines():
        if linha.startswith('#EXT-X-PROGRAM-DATE-TIME:'):
            pdt = datetime.fromisoformat(linha.split(':', 1)[1].replace('Z', '+00:00')).timestamp()
        elif linha.startswith('#EXTINF:'): dur = float(linha[8:].split(',')[0])
        elif linha and not linha.startswith('#'):
            segs.append((seq, pdt, dur, linha)); seq += 1; pdt = pdt + dur if pdt else None
    return segs

def decodificar(dados):
    r = subprocess.run(['ffmpeg', '-loglevel', 'quiet', '-i', 'pipe:0', '-vn', '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'],
                       input=dados, capture_output=True, timeout=30)
    return np.frombuffer(r.stdout, dtype=np.int16).astype(np.float32) / 32768

def _dlls_gpu():
    # as DLLs CUDA vêm dos pacotes pip nvidia-cublas-cu12 / nvidia-cudnn-cu12
    try:
        import nvidia.cublas, nvidia.cudnn
        for p in list(nvidia.cublas.__path__) + list(nvidia.cudnn.__path__):
            b = os.path.join(p, 'bin')
            if os.path.isdir(b): os.add_dll_directory(b); os.environ['PATH'] = b + os.pathsep + os.environ['PATH']
    except Exception: pass

def carregar_modelo():
    _dlls_gpu()
    from faster_whisper import WhisperModel
    # 1º large-v3-turbo na GPU (erra bem menos números); se não der, small na GPU; por fim small na CPU
    for nome, dev, tipo in (('large-v3-turbo', 'cuda', 'float16'), ('small', 'cuda', 'float16')):
        try:
            m = WhisperModel(nome, device=dev, compute_type=tipo)
            list(m.transcribe((np.random.randn(SR) * 0.1).astype(np.float32), language='pt', vad_filter=False)[0])   # testa a GPU de verdade
            return m, f'{nome} (GPU)'
        except Exception:
            continue
    return WhisperModel('small', device='cpu', compute_type='int8', cpu_threads=6), 'small (CPU)'

def rodar(video):
    estado.update(ativo=True, video=video, erro=None)
    os.environ.setdefault('HF_HUB_DISABLE_SYMLINKS_WARNING', '1')
    try:
        modelo, nome = carregar_modelo(); estado['modelo'] = nome
    except Exception as e:
        estado.update(ativo=False, erro=f'whisper: {e}'); return
    auto = not video or video == 'auto'
    while True:
        try:
            if auto and (not video or video == 'auto' or estado.get('erro')):
                video = achar_live(); estado['video'] = video
                if not video: estado['erro'] = 'nenhuma live da Freitas no ar agora'; reprise_vod(modelo, 60); video = 'auto'; continue
            url, feito, ant, desde = url_audio(video), None, np.zeros(0, dtype=np.float32), time.time()
            feitos_rep = {}   # trechos já transcritos ao voltar o vídeo: seq -> texto
            while time.time() - desde < 1200:          # a URL da playlist expira: renova a cada 20 min
                pl = ler_playlist(url)
                pos = posicao.get('ts') if time.time() - posicao.get('quando', 0) < 8 else None
                if pos:
                    # VÍDEO VOLTADO: transcreve os trechos que o usuário está vendo (do ponto atual até ~15 s à frente)
                    alvo = [x for x in pl if x[1] and pos - 6 <= x[1] <= pos + 15 and x[0] not in feitos_rep][:3]
                    for seq, pdt, dur, u in alvo:
                        dados = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=15).read()
                        audio = decodificar(dados)
                        segs, _ = modelo.transcribe(audio, language='pt', beam_size=1, vad_filter=True, initial_prompt=PROMPT, hotwords=HOTWORDS,
                                                    condition_on_previous_text=False)
                        txt = ' '.join(x.text.strip() for x in segs).strip()
                        feitos_rep[seq] = txt
                        if not txt: continue
                        fim = pdt + len(audio) / SR
                        with _trava:
                            vs = valores_falados(txt)
                            linhas = [l for l in estado['linhas_rep'] if abs(l[2] - fim) > 1] + [[time.time(), txt, fim, achar_lote(txt), vs[-1] if vs else None]]
                            estado['linhas_rep'] = sorted(linhas, key=lambda l: l[2])[-400:]
                        _avisar(video, fim, txt, achar_lote(txt), vs[-1] if vs else None)
                    if not alvo: time.sleep(0.7)
                    feito = None; ant = np.zeros(0, dtype=np.float32)   # ao voltar para o ao vivo, recomeça pela ponta
                    continue
                novos = [x for x in pl if feito is None or x[0] > feito]
                if feito is None: novos = novos[-1:]     # começa pela ponta ao vivo
                for seq, pdt, dur, u in novos:
                    dados = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=15).read()
                    novo = decodificar(dados); feito = seq
                    gravar(seq, pdt, dados)
                    audio = np.concatenate([ant, novo]); inicio = (pdt or time.time()) - len(ant) / SR; ant = novo[-int(SR * SOBRA):]
                    segs, _ = modelo.transcribe(audio, language='pt', beam_size=1, vad_filter=True, initial_prompt=PROMPT, hotwords=HOTWORDS,
                                                condition_on_previous_text=False)
                    txt = ' '.join(x.text.strip() for x in segs).strip()
                    if not txt: continue
                    agora = time.time(); fim = inicio + len(audio) / SR   # horário real (na live) do fim deste trecho
                    n = achar_lote(txt)
                    with _trava:
                        estado['linhas'] = (estado['linhas'] + [[agora, txt, fim]])[-60:]
                        vs = valores_falados(txt)
                        if vs: estado.update(valor=vs[-1], valor_ts=agora, valor_fim=fim)
                        estado['erro'] = None
                        if n: estado.update(lote=n, lote_ts=agora)
                    gravar_texto(seq, pdt, fim, txt, n)
                    _avisar(video, fim, txt, n, vs[-1] if vs else None)
                    print(time.strftime('%H:%M:%S'), f'atraso {agora - fim:.1f}s', f'[lote {n}]' if n else '', txt, flush=True)
                time.sleep(1.5)
            continue
            estado['erro'] = 'áudio caiu, reconectando...'
        except Exception as e:
            estado['erro'] = f'transcrição: {e}'
        time.sleep(5)

def _pasta():
    p = os.path.join(GRAVAR, time.strftime('%Y-%m-%d')); os.makedirs(p, exist_ok=True); return p

def gravar(seq, pdt, dados):
    """painel 2: NÃO guarda áudio em disco (as falas transcritas vão para o SQLite)."""
    return
    try:
        with open(os.path.join(_pasta(), f'{seq:07d}.ts'), 'wb') as f: f.write(dados)
    except Exception: pass

def gravar_texto(seq, pdt, fim, txt, lote):
    return   # painel 2: texto vai para o SQLite (ao_falar)
    try:
        import json
        with open(os.path.join(_pasta(), 'transcricao.jsonl'), 'a', encoding='utf-8') as f:
            f.write(json.dumps(dict(seq=seq, pdt=pdt, fim=fim, txt=txt, lote=lote), ensure_ascii=False) + chr(10))
    except Exception: pass

def _avisar(video, fim, txt, lote, valor):
    try:
        if ao_falar: ao_falar(video, fim, txt, lote, valor)
    except Exception: pass

def iniciar(video):
    if estado['ativo']: return
    threading.Thread(target=rodar, args=(video,), daemon=True).start()

def foto(rep=False):
    with _trava:
        d = dict(estado, linhas=list(estado['linhas']))
        d.pop('_feitos_vod', None)
        if not rep: d.pop('linhas_rep', None)
        else: d['linhas_rep'] = list(estado['linhas_rep'])
        return d

if __name__ == '__main__':
    for t in ['vamos para o lote quarenta e sete', 'Lote 48, Onix Plus', 'lote cento e dois dou-lhe uma', 'lote número 7']:
        print(t, '->', achar_lote(t))
    if len(sys.argv) > 1: rodar(sys.argv[1])
