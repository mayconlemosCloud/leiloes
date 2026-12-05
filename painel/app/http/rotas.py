"""ROTAS — camada HTTP fina: cada rota lê os parâmetros e chama UM caso de uso. Nada de regra de negócio aqui.
Cada função recebe (app, q, corpo) — q = parâmetros da URL, corpo = bytes enviados — e devolve um dict (vira JSON)
ou uma Resposta (arquivo/binário).
"""
import json, time
from ..dominio import analise as regra
from ..dominio.analise import Invalido
from ..dominio.parecer import parecer
from ..dominio.veiculo import tipo_veiculo


class Resposta:
    def __init__(self, corpo, tipo, extra=None, status=200):
        self.corpo, self.tipo, self.extra, self.status = corpo, tipo, extra or {}, status


class Erro(Exception):
    """erro de entrada: vira {'erro': ...} para a página mostrar."""


def _int(q, k, padrao=None):
    v = q.get(k, '')
    if v.lstrip('-').isdigit(): return int(v)
    if padrao is not None: return padrao
    raise Erro(f'informe ?{k}=...')

def _json(corpo):
    try: return json.loads(corpo or b'{}')
    except ValueError: raise Erro('o corpo precisa ser JSON')


# ---------------- assistente: vídeo + leilão ----------------
def leiloes(app, q, corpo):
    return app.abrir.leiloes_do_banco()

def video_conferir(app, q, corpo):
    return app.abrir.conferir(q.get('link', ''))

def video_live_do_canal(app, q, corpo):
    return app.abrir.live_do_canal()

def video_abrir(app, q, corpo):
    d = dict(q, **(_json(corpo) if corpo else {}))
    lid = d.get('leilao')
    return app.abrir.confirmar(d.get('video'), int(lid) if str(lid or '').isdigit() else None, d.get('link', ''))


# ---------------- painel ----------------
def painel(app, q, corpo):
    """tudo o que o painel precisa do leilão (o lote da vez vem de /api/cena)."""
    lid, video, vivo, pelo_site = _int(q, 'leilao'), q.get('video'), q.get('vivo') == '1', q.get('site') == '1'
    if pelo_site:
        app.acompanhar.olhando(lid)
        app.importar.em_segundo_plano(lid)
    elif vivo:
        app.acompanhar.olhando(lid)
        vivo = app.abrir.seguir_live(video, lid) is not False      # a live acabou: o mesmo vídeo vira gravação
    else: app.importar.em_segundo_plano(lid)
    andamento, fila = app.analisar.situacao(lid)
    d = dict(leilao=lid, nome=(app.repos.leiloes.buscar(lid) or {}).get('nome'), agora=time.time(), comissao=regra.COMISSAO,
             taxa_padrao=regra.TAXA_PADRAO, lotes=app.analise.lotes_painel(lid), importando=app.importar.andamento.get(lid),
             site=app.acompanhar.saude(), ocr=dict(app.fila.stats), ia=andamento, ia_todos=fila,
             live=dict(video=app.ao_vivo.video, erro=app.ao_vivo.erro, ao_vivo=vivo), leiloeiro=app.leiloeiros.nome_de(lid))
    site, cod = app.leiloeiros.de(lid)
    merc = app.mercado.do_leilao(lid)
    ped = app.mercado.situacao(lid)
    for l in d['lotes']:
        l['link'] = site.link_lote(cod, l['lote'], l.pop('ref', None)); l['mercado'] = dict(merc.get(l['lote'], {}))
        if l['lote'] in ped: l['mercado']['ia'] = ped[l['lote']]
    if pelo_site:
        d['transmissao'] = app.acompanhar.transmissao.get(lid)
        d['link_ao_vivo'] = site.link_ao_vivo(cod)
    if video and not vivo:
        d['gravacao'] = app.abrir.gravacao(video, lid)
        d['indice'] = app.repos.leituras.indice(video)
    return d

def cena(app, q, corpo):
    lid, aba = _int(q, 'leilao'), q.get('aba', '')
    if q.get('site') == '1':
        app.acompanhar.olhando(lid)
        site, _ = app.leiloeiros.de(lid)
        if getattr(site, 'pela_ponte', False):
            return app.tela.site(lid, aba, site.validade, 'sem dados da ponte do Chrome: o telão da Sodré está aberto no Chrome com a ponte ligada?')
        return app.tela.site(lid, aba)
    if q.get('vivo') == '1':
        app.acompanhar.olhando(lid)
        return app.tela.live(lid, float(q['ts']) if q.get('ts') else None, aba)
    return app.tela.gravacao(lid, q['video'], float(q['t']), aba)

def fala(app, q, corpo):
    """a transcrição (GPU) só liga quando o usuário abre a caixa "fala"."""
    from ..infra import transcricao
    transcricao.ao_falar = app.repos.falas.salvar
    transcricao.iniciar('auto')
    linhas = []
    if q.get('ts'):
        ts = float(q['ts'])
        if q.get('voltado') == '1': transcricao.posicao.update(ts=ts, quando=time.time(), video=q.get('video'))
        else: transcricao.posicao.clear()
        vids = [x for x in (q.get('video'), app.ao_vivo.video) if x]
        linhas = [f for v in dict.fromkeys(vids) for f in app.repos.falas.entre(v, ts - 120, ts + 1)]
    tr = transcricao.foto()
    return dict(linhas=linhas, modelo=tr.get('modelo'), erro=tr.get('erro'), ativo=tr.get('ativo'))


# ---------------- análise (CRUD — ver ANALISE_IA.md) ----------------
def analise_ler(app, q, corpo):
    lid = _int(q, 'leilao')
    if q.get('lote'): return app.analise.ler(lid, _int(q, 'lote')) or {'erro': 'sem análise para este lote'}
    return dict(leilao=lid, analises=app.analise.ler(lid))

def _crud(metodo):
    def f(app, q, corpo):
        lid, n = _int(q, 'leilao'), _int(q, 'lote')
        if metodo == 'DELETE': return dict(apagados=app.analise.apagar(lid, n))
        return app.analise.gravar(lid, n, _json(corpo), origem=q.get('origem', 'ia'), autor=q.get('autor'), substituir=metodo == 'PUT')
    return f

def analise_tabela(app, q, corpo):
    lid = _int(q, 'leilao')
    andamento, fila = app.analisar.situacao(lid)
    site, cod = app.leiloeiros.de(lid)
    lotes = app.analise.tabela(lid)
    merc = app.mercado.do_leilao(lid)
    ped = app.mercado.situacao(lid)
    fav = app.repos.favoritos.do_leilao(lid)
    ia_q = app.repos.pareceres_ia.quando_do_leilao(lid)
    for l in lotes:
        l['favorito'] = l['lote'] in fav
        l['ia_quando'] = ia_q.get(l['lote'])                               # análise profunda
        l['ultima'] = max(l.get('atualizado') or 0, l['ia_quando'] or 0) or None   # última análise/mudança (regras, correção ou IA)
        l['link'] = site.link_lote(cod, l['lote'], l.get('ref')); l['mercado'] = dict(merc.get(l['lote'], {}))
        if l['lote'] in ped: l['mercado']['ia'] = ped[l['lote']]
        if l.get('origem') != 'sem': l['parecer'] = parecer(l)
    return dict(leilao=lid, lotes=lotes, andamento=andamento, fila=fila, ia=dict(app.analisar.config),
                importando=app.importar.andamento.get(lid), leiloeiro=site.titulo,
                profunda=app.parecer_ia.situacao(lid))

def favorito(app, q, corpo):
    """marca/desmarca um lote como favorito: ?leilao=&lote=&sim=1|0 (sem 'sim': só lê)."""
    lid, n = _int(q, 'leilao'), _int(q, 'lote')
    if not app.repos.lotes.lote(lid, n): return dict(erro='lote não existe neste leilão')
    if q.get('sim') in ('0', '1'): app.repos.favoritos.marcar(lid, n, q['sim'] == '1')
    return dict(leilao=lid, lote=n, favorito=n in app.repos.favoritos.do_leilao(lid))

def analise_campos(app, q, corpo):
    return dict(campos={k: dict(coluna=v[0], tipo=v[1], explicacao=v[2]) for k, v in regra.CAMPOS.items()},
                calculados=regra.CALCULADOS, premissas=regra.PREMISSAS, regra=regra.__doc__)

def lote_info(app, q, corpo):
    return app.analisar.coletar(_int(q, 'leilao'), _int(q, 'lote'))

def fipe_opcoes(app, q, corpo):
    """versões FIPE parecidas com o lote (para escolher quando a automática não confere)."""
    l = app.repos.lotes.lote(_int(q, 'leilao'), _int(q, 'lote'))
    if not l: return dict(erro='lote não existe neste leilão')
    return dict(opcoes=app.fipe.opcoes(l['titulo'], l['ano'], veiculo=tipo_veiculo(l['titulo'])))

def fipe_detalhe(app, q, corpo):
    """resultado oficial (código FIPE, mês da tabela) da versão usada no lote, para conferir no site da FIPE."""
    lid, n = _int(q, 'leilao'), _int(q, 'lote')
    l = app.repos.lotes.lote(lid, n)
    if not l: return dict(erro='lote não existe neste leilão')
    a = app.analise.ler(lid, n) or {}
    if not a.get('modelo_fipe') or not hasattr(app.fipe, 'detalhe'): return dict(detalhe=None)
    v = tipo_veiculo(l['titulo'])
    d = app.fipe.detalhe(l['titulo'], l['ano'], a['modelo_fipe'], veiculo=v)
    if d: d['tipo'] = v
    return dict(detalhe=d)

def ia_config(app, q, corpo):
    if q.get('ligar') in ('0', '1'): app.analisar.config['ligada'] = q['ligar'] == '1'
    return dict(app.analisar.config)

def ia_pedir(app, q, corpo):
    return app.analisar.pedir(_int(q, 'leilao'), _int(q, 'lote'))

def ia_todos(app, q, corpo):
    return app.analisar.pedir_todos(_int(q, 'leilao'))

def ia_falhas(app, q, corpo):
    return app.analisar.pedir_falhas(_int(q, 'leilao'))


# ---------------- planilha Excel ----------------
def planilha_modelo(app, q, corpo):
    lid = _int(q, 'leilao', 0)
    b = app.planilha().modelo(lid if lid and app.repos.lotes.titulos(lid) else None)
    return Resposta(b, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                    {'Content-Disposition': f'attachment; filename="analise_leilao_{lid}.xlsx"'})

def planilha_carregar(app, q, corpo):
    lid = _int(q, 'leilao')
    if len(corpo) > 30_000_000: return dict(erro='planilha grande demais')
    p = app.planilha()
    try:
        abas = p.abas(corpo)
        if not abas: return dict(erro='não achei nenhuma aba com a coluna "Lote" (use a planilha modelo)')
        aba = q.get('aba') or (abas[0] if len(abas) == 1 else None)
        if not aba: return dict(abas=abas)            # várias abas: o usuário escolhe
        if not app.repos.lotes.titulos(lid): return dict(erro='os lotes deste leilão ainda estão sendo importados; tente de novo em instantes')
        return dict(p.importar(lid, corpo, aba, q.get('nome')), abas=abas)
    except Exception as e:
        return dict(erro=f'não consegui ler a planilha: {str(e)[:200]}')


# ---------------- ponte do Chrome (Sodré: o site não deixa o painel consultar) ----------------
def ponte_sodre(app, q, corpo):
    d = _json(corpo)
    try: return app.ponte.receber('sodre', d.get('leilao'), d.get('xml') or '', d.get('video'))
    except ValueError as e: raise Erro(str(e))
    except Exception as e: raise Erro(f'não entendi o que a ponte mandou: {str(e)[:120]}')


def ponte_sodre_lote(app, q, corpo):
    """ponte da PÁGINA DO LOTE (Chrome, logado): fase=ficha (JSON {texto}) -> foto (bytes, uma por vez) -> pronto (começa a IA).
    Só funciona quando o painel pediu (botão Refazer): fora disso guarda os dados e não dispara nada."""
    lid, n = _int(q, 'leilao'), _int(q, 'lote')
    if not app.repos.lotes.lote(lid, n): raise Erro('lote não existe neste leilão')
    fase = q.get('fase')
    if fase == 'ficha':
        site, cod = app.leiloeiros.de(lid)
        if not hasattr(site, 'salvar_pagina'): raise Erro('este leiloeiro não usa a ponte da página do lote')
        texto = (_json(corpo) or {}).get('texto') or ''
        if texto: site.salvar_pagina(cod, n, texto)
        tiradas = app.fotos.apagar_do_site(lid, n) if app.fotos else 0
        return dict(ok=True, fotos_antigas_tiradas=tiradas)
    if fase == 'foto':
        try: return dict(nome=app.fotos.salvar(lid, n, corpo, do_site=True))
        except ValueError as e: raise Erro(str(e))
    if fase == 'pronto':
        return app.parecer_ia.pagina_recebida(lid, n)
    raise Erro('fase inválida (ficha, foto ou pronto)')


def mercado_ia(app, q, corpo):
    """botão "Pedir preço à IA": a IA pesquisa anúncios do carro na internet, em segundo plano."""
    try: return app.mercado.pedir_ia(_int(q, 'leilao'), _int(q, 'lote'))
    except ValueError as e: raise Erro(str(e))

def parecer_ia_ler(app, q, corpo):
    """parecer profundo da IA salvo (e se está rodando agora). Só leitura."""
    return app.parecer_ia.ler(_int(q, 'leilao'), _int(q, 'lote'))

def parecer_ia_pedir(app, q, corpo):
    """botão "Análise profunda com IA" da ficha: SÓ quando a pessoa clica (tem custo)."""
    try:
        if q.get('site') == '1':          # Refazer: antes pega a página atual do lote no site (Sodré: pela ponte do Chrome)
            return app.parecer_ia.pedir_do_site(_int(q, 'leilao'), _int(q, 'lote'), porta=_int(q, 'porta') if q.get('porta') else 8767, olx=q.get('olx') == '1')
        if q.get('pergunta'): return app.parecer_ia.pedir(_int(q, 'leilao'), _int(q, 'lote'), pergunta=q['pergunta'])
        acao = app.parecer_ia.furar_fila if q.get('agora') == '1' else app.parecer_ia.pedir
        return acao(_int(q, 'leilao'), _int(q, 'lote'), olx=q.get('olx') == '1')
    except ValueError as e: raise Erro(str(e))

def parecer_ia_olx(app, q, corpo):
    """lotes da análise completa esperando as buscas da OLX (a tela abre as abas). Só leitura."""
    return dict(lotes=app.parecer_ia.aguardando_olx(_int(q, 'leilao')))

def parecer_ia_favoritos(app, q, corpo):
    """botão "Análise profunda dos favoritos": um lote por vez, na ordem; pula os que já têm parecer (refazer=1 refaz)."""
    lid = _int(q, 'leilao')
    try: return app.parecer_ia.pedir_lista(lid, app.repos.favoritos.do_leilao(lid), refazer=q.get('refazer') == '1', olx=q.get('olx') == '1')
    except ValueError as e: raise Erro(str(e))

def fotos_listar(app, q, corpo):
    lid, n = _int(q, 'leilao'), _int(q, 'lote')
    return dict(fotos=app.fotos.listar(lid, n))

def fotos_enviar(app, q, corpo):
    """uma foto do lote (corpo = bytes da imagem), colada/arrastada na ficha. Só JPG/PNG/WEBP até 8 MB."""
    lid, n = _int(q, 'leilao'), _int(q, 'lote')
    if not app.repos.lotes.lote(lid, n): raise Erro('lote não existe neste leilão')
    try: nome = app.fotos.salvar(lid, n, corpo)
    except ValueError as e: raise Erro(str(e))
    return dict(nome=nome, fotos=app.fotos.listar(lid, n))

def foto_ver(app, q, corpo):
    p = app.fotos.caminho(_int(q, 'leilao'), _int(q, 'lote'), q.get('nome'))
    if not p: return Resposta(b'', 'text/plain', status=404)
    tipo = {'jpg': 'image/jpeg', 'png': 'image/png', 'webp': 'image/webp'}[p.rsplit('.', 1)[1]]
    with open(p, 'rb') as f: return Resposta(f.read(), tipo)

def foto_apagar(app, q, corpo):
    lid, n = _int(q, 'leilao'), _int(q, 'lote')
    return dict(apagada=app.fotos.apagar(lid, n, q.get('nome')), fotos=app.fotos.listar(lid, n))

def ponte_olx(app, q, corpo):
    """anúncios que a página de busca da OLX mostrou (ponte no Chrome) -> preço de mercado do lote."""
    d = _json(corpo)
    try: return app.mercado.receber(d.get('leilao'), d.get('lote'), d.get('anuncios') or [], d.get('busca') or '')
    except (TypeError, ValueError) as e: raise Erro(str(e))


# ---------------- vídeo ao vivo (proxy HLS: o YouTube não libera CORS) ----------------
def hls(app, q, corpo, caminho):
    from ..infra import hls_proxy
    if caminho == '/hls/master.m3u8': body, tipo = hls_proxy.master(), 'application/vnd.apple.mpegurl'
    elif caminho in ('/hls/v.m3u8', '/hls/a.m3u8'): body, tipo = hls_proxy.playlist(caminho[5]), 'application/vnd.apple.mpegurl'
    elif caminho == '/hls/seg': body, tipo = hls_proxy.segmento(q['u']), 'video/mp2t'
    else: body, tipo = None, None
    if body is None: return Resposta(b'', 'text/plain', status=404)
    return Resposta(body.encode() if isinstance(body, str) else body, tipo)


GET = {
    '/api/leiloes': leiloes,
    '/api/video/conferir': video_conferir, '/api/video_info': video_conferir,
    '/api/video/live_do_canal': video_live_do_canal,
    '/api/video/abrir': video_abrir,
    '/api/painel': painel, '/api/cena': cena, '/api/fala': fala,
    '/api/analise': analise_ler, '/api/analise/tabela': analise_tabela, '/api/analise/campos': analise_campos,
    '/api/lote_info': lote_info, '/api/fipe/opcoes': fipe_opcoes, '/api/fipe/detalhe': fipe_detalhe, '/api/favorito': favorito,
    '/api/parecer_ia': parecer_ia_ler, '/api/parecer_ia/olx': parecer_ia_olx, '/api/fotos': fotos_listar, '/api/foto': foto_ver,
    '/api/ia/config': ia_config, '/api/ia': ia_pedir, '/api/ia/todos': ia_todos, '/api/ia/falhas': ia_falhas,
    '/api/planilha_modelo': planilha_modelo, '/api/mercado/ia': mercado_ia,
}
ESCRITA = {
    ('POST', '/api/video/abrir'): video_abrir,
    ('POST', '/api/analise'): _crud('PATCH'),          # POST = cria/atualiza só os campos enviados
    ('PATCH', '/api/analise'): _crud('PATCH'),
    ('PUT', '/api/analise'): _crud('PUT'),
    ('DELETE', '/api/analise'): _crud('DELETE'),
    ('POST', '/api/planilha'): planilha_carregar,
    ('POST', '/api/ponte/sodre'): ponte_sodre,
    ('POST', '/api/ponte/olx'): ponte_olx,
    ('POST', '/api/ponte/sodre_lote'): ponte_sodre_lote,
    ('POST', '/api/parecer_ia'): parecer_ia_pedir,
    ('POST', '/api/parecer_ia/favoritos'): parecer_ia_favoritos,
    ('POST', '/api/fotos'): fotos_enviar,
    ('DELETE', '/api/foto'): foto_apagar,
}
ERROS_DE_ENTRADA = (Erro, Invalido)

# quem pode chamar a ponte de dentro do navegador (a página do telão)
CORS = {'/api/ponte/sodre': ('https://leilao.sodresantoro.com.br',), '/api/ponte/olx': ('https://www.olx.com.br',)}
