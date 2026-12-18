# Gera design/estudo.html e design/telas-v4.html.
# Cada peça (botão, etiqueta, placar, faixa, cartão) é uma função usada em todas as telas: nada duplicado.
import pathlib, sys
from PIL import Image

AQUI = pathlib.Path(__file__).parent
IMG = AQUI / 'img'
EST = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else None   # pasta do estudo (capturas das referências)

# ---------------- ícones (traço, estilo Feather) ----------------
P = {
 'busca': '<circle cx="11" cy="11" r="7"/><line x1="20" y1="20" x2="16.2" y2="16.2"/>',
 'estrela': '<polygon points="12 2.5 15 8.6 21.7 9.6 16.8 14.3 18 21 12 17.8 6 21 7.2 14.3 2.3 9.6 9 8.6"/>',
 'externo': '<path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/>',
 'vivo': '<circle cx="12" cy="12" r="2.2"/><path d="M16.2 7.8a6 6 0 0 1 0 8.4M7.8 16.2a6 6 0 0 1 0-8.4M19 5a10 10 0 0 1 0 14M5 19A10 10 0 0 1 5 5"/>',
 'agenda': '<rect x="3" y="4" width="18" height="17" rx="3"/><line x1="3" y1="9" x2="21" y2="9"/><line x1="8" y1="2.5" x2="8" y2="6"/><line x1="16" y1="2.5" x2="16" y2="6"/>',
 'pessoa': '<path d="M20 21v-1.5a4.5 4.5 0 0 0-4.5-4.5h-7A4.5 4.5 0 0 0 4 19.5V21"/><circle cx="12" cy="7.5" r="4"/>',
 'seta': '<polyline points="9 18 15 12 9 6"/>',
 'voltar': '<polyline points="15 18 9 12 15 6"/>',
 'alerta': '<path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12" y2="17"/>',
 'ia': '<path d="M12 3l1.8 4.7L18.5 9.5l-4.7 1.8L12 16l-1.8-4.7L5.5 9.5l4.7-1.8z"/><path d="M19 15l.8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8z"/>',
 'ok': '<polyline points="20 6 9 17 4 12"/>',
 'pix': '<path d="M12 2.5 21.5 12 12 21.5 2.5 12z"/><path d="M8 12h8"/>',
 'carteira': '<rect x="2.5" y="5" width="19" height="15" rx="3"/><path d="M16 12.5h2.5"/><path d="M2.5 9h19"/>',
 'mic': '<rect x="9" y="2.5" width="6" height="12" rx="3"/><path d="M19 11a7 7 0 0 1-14 0"/><line x1="12" y1="18" x2="12" y2="21.5"/>',
 'doc': '<path d="M14 2.5H6.5a2 2 0 0 0-2 2v15a2 2 0 0 0 2 2h11a2 2 0 0 0 2-2V8z"/><polyline points="14 2.5 14 8 19.5 8"/>',
 'foto': '<rect x="3" y="4" width="18" height="16" rx="3"/><circle cx="9" cy="10" r="1.8"/><path d="m21 16-5-5L5 20"/>',
 'carro': '<path d="M5 16.5V12l2-5h10l2 5v4.5"/><path d="M3.5 16.5h17v2.5h-17z"/><circle cx="7.5" cy="16.5" r="1.6"/><circle cx="16.5" cy="16.5" r="1.6"/>',
 'sino': '<path d="M18 8.5a6 6 0 0 0-12 0c0 7-3 8.5-3 8.5h18s-3-1.5-3-8.5"/><path d="M13.7 20.5a2 2 0 0 1-3.4 0"/>',
 'info': '<circle cx="12" cy="12" r="9.5"/><line x1="12" y1="16" x2="12" y2="11.5"/><line x1="12" y1="8" x2="12" y2="8"/>',
 'compartilhar': '<circle cx="18" cy="5.5" r="2.5"/><circle cx="6" cy="12" r="2.5"/><circle cx="18" cy="18.5" r="2.5"/><line x1="8.2" y1="13.2" x2="15.8" y2="17.3"/><line x1="15.8" y1="6.7" x2="8.2" y2="10.8"/>',
 'pausa': '<line x1="9" y1="5" x2="9" y2="19"/><line x1="15" y1="5" x2="15" y2="19"/>',
 'tela': '<rect x="2.5" y="4" width="19" height="13" rx="2.5"/><line x1="8" y1="21" x2="16" y2="21"/>',
}
def ic(nome, t=18, cls=''):
    return (f'<svg class="ic {cls}" width="{t}" height="{t}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{P[nome]}</svg>')

# ---------------- peças ----------------
def etiqueta(txt, tipo='neutra', ponto=True):          # chip de situação: sempre texto + cor
    d = '<i class="pt"></i>' if ponto else ''
    return f'<span class="eti {tipo}">{d}{txt}</span>'

def vivo_tag(txt='Ao vivo'):
    return f'<span class="eti vivo"><i class="pt pisca"></i>{txt}</span>'

def botao(txt, tipo='cheio', icone=None, cheio=True, extra=''):
    i = ic(icone, 18) if icone else ''
    w = ' w100' if cheio else ''
    return f'<button class="bt {tipo}{w}" {extra}>{i}<span>{txt}</span></button>'

def botao_icone(icone, tipo='tonal', rot=''):
    return f'<button class="bti {tipo}" aria-label="{rot}">{ic(icone, 20)}</button>'

def rotulo(txt):                                         # sobretítulo pequeno, em caixa alta
    return f'<div class="rot">{txt}</div>'

def secao(titulo, acao=''):
    a = f'<a class="lk">{acao}</a>' if acao else ''
    return f'<div class="sec"><h4>{titulo}</h4>{a}</div>'

def foto(arq, h=None, cls='', extra=''):
    st = f'height:{h}px;' if h else ''
    return f'<div class="img {cls}" style="{st}background-image:url(img/{arq})">{extra}</div>'

def sem_foto(t=56):
    return f'<div class="semfoto" style="width:{t}px;height:{t}px">{ic("carro", 24)}</div>'

def faixa(marca=53, escuro=True):
    c = ' escuro' if escuro else ''
    return f'''<div class="faixa{c}"><div class="sg ok" style="width:60%"></div><div class="sg av" style="width:22%"></div><div class="sg rv" style="width:18%"></div><i style="left:{marca}%"></i></div>
<div class="faixa-rot{c}"><span style="width:60%">Sobra rápido · até 14.420</span><span style="width:22%">Sem pressa</span><span style="width:18%;text-align:right">Não sobra</span></div>'''

def video(arq, h=232, mini=False):
    leg = '' if mini else '<div class="legenda">“…doze e oitocentos, doze e oitocentos…”</div>'
    return f'''<div class="video" style="height:{h}px;background-image:linear-gradient(180deg,rgba(5,10,30,.55),rgba(5,10,30,0) 35%,rgba(5,10,30,0) 60%,rgba(5,10,30,.7)),url(img/{arq})">
<div class="vtopo">{vivo_tag()}<span class="vchip">Freitas · atraso 6 s</span></div>{leg}</div>'''

def placar(compacto=False):
    if compacto:
        return f'''<div class="placar mini"><div><div class="rot cl">Lote 28 · PCX 160</div><div class="lance-m">R$ 12.800</div></div>{etiqueta('Sobra vendendo rápido', 'ok')}</div>'''
    return f'''<div class="placar">
<div class="lin"><div class="rot cl">Lote 28 · lido há 2 s</div><span class="estrela-on">{ic('estrela', 20)}</span></div>
<div class="tit-placar">Honda PCX 160 · 2026</div>
<div class="lin fim-base"><div class="lance">R$ 12.800</div><div class="dir"><div class="rot cl">Você pagaria</div><div class="pagaria">R$ 14.290</div></div></div>
{etiqueta('Sobra vendendo rápido', 'ok')}
{faixa()}
</div>'''

def abas(itens, ativa, cls=''):
    return f'<div class="abas {cls}">' + ''.join(f'<span class="{"on" if x == ativa else ""}">{x}</span>' for x in itens) + '</div>'

def gaveta(conteudo, aberta=False, ativa='Margem'):
    alca = '<div class="alca"></div>'
    tabs = abas(['Conta', 'Margem', 'Fotos', 'Riscos'], ativa if aberta else '', 'pilulas')
    dica = '' if aberta else '<div class="dica">Toque ou arraste para cima. O vídeo continua.</div>'
    return f'<div class="gaveta{" aberta" if aberta else ""}">{alca}{tabs}{dica}{conteudo if aberta else ""}</div>'

def margem_conteudo():
    return f'''<div class="cartao">
<div class="lin"><div><div class="rot">Vendendo rápido</div><div class="v2">R$ 16.000</div></div><div class="dir"><div class="rot">sobra</div><div class="v2 okt">R$ 1.710</div></div></div>
<div class="div"></div>
<div class="lin"><div><div class="rot">Sem pressa</div><div class="v2">R$ 18.500</div></div><div class="dir"><div class="rot">sobra</div><div class="v2 okt">R$ 4.210</div></div></div>
</div>
<div class="nota">{ic('info', 16)}<span>Preços de 14 anúncios no RJ em 03/12, 3 deles de moto de leilão. É preço pedido, não vendido. A sobra não desconta conserto nem documento.</span></div>
<a class="lk">Ver os 14 anúncios {ic('seta', 16)}</a>'''

def conta_conteudo():
    return f'''<div class="cartao">
<div class="lin"><span>Lance</span><b>12.800</b></div>
<div class="lin"><span>5% do leiloeiro</span><b>640</b></div>
<div class="lin"><span>Taxa do pátio <a class="lk pq">edital ↗</a></span><b>850</b></div>
<div class="div"></div>
<div class="lin"><b>Você pagaria</b><b class="v2">R$ 14.290</b></div></div>
<div class="nota">{ic('info', 16)}<span>Frete, documento, conserto e peças não entram nesta conta.</span></div>'''

def barra_acao(principal, icone='externo', segundo=None):
    s = botao_icone(segundo, 'tonal', segundo) if segundo else ''
    return f'<div class="barra">{s}{botao(principal, "cheio", icone)}</div>'

def nav(ativa):
    itens = [('vivo', 'Ao vivo'), ('agenda', 'Leilão'), ('pessoa', 'Minha conta')]
    return '<nav class="nav">' + ''.join(
        f'<span class="{"on" if r == ativa else ""}">{ic(i, 22)}<small>{r}</small></span>' for i, r in itens) + '</nav>'

def status_bar(escuro=False):
    return f'<div class="sbar{" esc" if escuro else ""}"><b>9:41</b><span>▂▄▆ ◔ ▮</span></div>'

def linha_lote(ordem, titulo, sub, fim, arq=None, fav=False):
    th = foto(arq, cls='th') if arq else sem_foto()
    f = f'<span class="estrela-on pq">{ic("estrela", 14)}</span>' if fav else ''
    return f'''<div class="linha"><div class="ordem">{ordem}</div>{th}<div class="meio"><div class="t">{titulo} {f}</div><div class="s">{sub}</div></div><div class="fim">{fim}</div></div>'''

def cartao_fav(arq, titulo, quando, est):
    return f'''<div class="fav">{foto(arq, 96)}<div class="favc"><div class="t">{titulo}</div><div class="s">{quando}</div>{est}</div></div>'''

def relatorio_andando():
    return f'''<div class="ia-cartao"><div class="lin"><div class="lin g8">{ic('ia', 20, 'brandc')}<b>Relatório do lote</b></div>{etiqueta('Gerando', 'marca')}</div>
<div class="passos">
<div class="ps ok">{ic('ok', 16)}Ficha e edital lidos</div>
<div class="ps ag"><i class="spin"></i>Olhando a foto 7 de 15</div>
<div class="agora">Agora: frente batida, capô e farol direito. Conferindo o radiador.</div>
<div class="ps">○ Buscando preços de venda</div>
<div class="ps">○ Montando o relatório</div></div>
<div class="prog"><i style="width:46%"></i></div>
<div class="nota pq">Pode sair da tela. A gente avisa quando terminar.</div></div>'''

# ---------------- telas ----------------
def fone(titulo, corpo, sub=''):
    s = f'<div class="sub">{sub}</div>' if sub else ''
    return f'<div class="col"><h3>{titulo}</h3>{s}<div class="fone">{corpo}</div></div>'

t_vivo = (status_bar(True) + video('l28_1.jpg', 300) + '<div class="sob">' + placar() + '</div>'
          + gaveta('') + barra_acao('Abrir no site do leiloeiro', 'externo', 'mic') + nav('Ao vivo'))

t_vivo_det = (status_bar(True) + video('l28_2.jpg', 168, True) + '<div class="sob c">' + placar(True) + '</div>'
              + gaveta(margem_conteudo(), True, 'Margem') + barra_acao('Abrir no site do leiloeiro', 'externo', 'mic') + nav('Ao vivo'))

t_agenda = (status_bar(True) + f'''<div class="topo-esc"><div class="lin"><div><div class="rot cl">Freitas · seg 07/12 · 10h</div><div class="h1">Leilão 8220</div></div>{botao_icone('sino', 'vidro')}</div>
<div class="campo esc">{ic('busca', 18)}<span>Buscar em lotes, editais e relatórios</span></div></div>
<div class="corpo">
<div class="agora-c">{foto('l28_1.jpg', cls='th')}<div class="meio"><div class="lin g8">{vivo_tag('Passando agora')}</div><div class="t">Lote 28 · Honda PCX 160</div><div class="s">lance R$ 12.800</div></div>{ic('seta', 20)}</div>
{secao('Seus favoritos · 13', 'Ver todos')}
<div class="carrossel">{cartao_fav('l32_1.jpg', 'Lote 32 · Shineray 175', 'em 4 lotes', etiqueta('Relatório pronto', 'ok'))}{cartao_fav('l117_1.jpg', 'Lote 117 · HR-V', 'em ~89 lotes', etiqueta('Gerando 7/15', 'marca'))}{cartao_fav('l121_1.jpg', 'Lote 121 · Tiggo 5X', 'em ~93 lotes', etiqueta('Sem relatório'))}</div>
{secao('Próximos no leilão')}
<div class="lista">{linha_lote('29', 'Renault Duster 2014', 'inicial 18.000 · FIPE 47.526', ic('seta', 18))}
{linha_lote('30', 'VW Gol Track 2016', 'inicial 18.000 · FIPE 44.468', ic('seta', 18))}
{linha_lote('31', 'Fiat Uno Vivace 2015', 'inicial 12.000 · FIPE 27.154', ic('seta', 18))}
{linha_lote('32', 'Shineray SHI 175S 2026', 'inicial 7.000 · FIPE 14.696', etiqueta('Pronto', 'ok'), 'l32_1.jpg', True)}</div>
<div class="passaram">27 lotes já passaram · <a class="lk">ver resultados</a></div>
</div>''' + nav('Leilão'))

t_busca = (status_bar() + f'''<div class="corpo topo-claro">
<div class="lin g8">{botao_icone('voltar', 'liso')}<div class="campo ativo">{ic('busca', 18)}<span><b>radiador</b></span></div></div>
<div class="chips"><span class="chip on">Tudo · 3</span><span class="chip">Favoritos</span><span class="chip">Carros</span><span class="chip">Motos</span></div>
<div class="nota pq">A palavra aparece no texto do lote, do edital ou do relatório da IA.</div>
<div class="res">{foto('l117_1.jpg', cls='th')}<div class="meio"><div class="t">Lote 117 · Honda HR-V 2016</div><div class="trecho">“…batida na frente; <mark>radiador</mark> pode estar amassado, conferir na visita…”</div><div class="lin g8">{etiqueta('Relatório da IA', 'marca', False)}{etiqueta('Pequena monta', 'aviso', False)}</div></div></div>
<div class="res">{foto('l121_1.jpg', cls='th')}<div class="meio"><div class="t">Lote 121 · Caoa Chery Tiggo 5X</div><div class="trecho">“…frente destruída, <mark>radiador</mark> e para-choque soltos…”</div><div class="lin g8">{etiqueta('Descrição do lote', 'neutra', False)}{etiqueta('Média monta', 'ruim', False)}</div></div></div>
<div class="res">{sem_foto(64)}<div class="meio"><div class="t">Lote 90 · Chevrolet Cobalt 2017</div><div class="trecho">“…item 4: <mark>radiador</mark> com vazamento informado pelo comitente…”</div><div class="lin g8">{etiqueta('Edital · pág. 3', 'neutra', False)}</div></div></div>
</div>''' + nav('Leilão'))

t_ficha = (f'''<div class="heroi">{foto('l117_1.jpg', 300)}<div class="heroi-topo">{botao_icone('voltar', 'vidro')}<div class="lin g8">{botao_icone('compartilhar', 'vidro')}{botao_icone('estrela', 'vidro')}</div></div><span class="contador">{ic('foto', 14)} 1/15</span></div>
<div class="folha">
<div class="rot">Lote 117 · seg 07/12, ~13h</div>
<div class="h1 esc">Honda HR-V EX CVT 2016</div>
<div class="lin g8 wrap">{etiqueta('Pequena monta · frente', 'aviso')}{etiqueta('Financeira')}</div>
{abas(['Resumo', 'Relatório', 'Fotos', 'Edital'], 'Resumo', 'segmento')}
<div class="grade2"><div class="tile"><div class="rot">FIPE dez/26</div><div class="v2">R$ 80.770</div><a class="lk pq">conferir ↗</a></div>
<div class="tile"><div class="rot">Lance inicial</div><div class="v2">R$ 33.000</div><div class="s">pagaria R$ 37.000</div></div></div>
{relatorio_andando()}
</div>''' + barra_acao('Gerando… 7 de 15', 'ia', 'mic'))

t_relatorio = (status_bar() + f'''<div class="corpo topo-claro">
<div class="lin">{botao_icone('voltar', 'liso')}<b>Relatório · lote 117</b>{botao_icone('doc', 'liso')}</div>
{abas(['Resumo', 'Relatório', 'Fotos', 'Edital'], 'Relatório', 'segmento')}
<div class="cartao">
<div class="rot">O que a IA viu nas 15 fotos</div>
<div class="achado ruim">{ic('alerta', 18)}<div><b>Frente batida</b><div class="s">capô, para-choque e farol direito · fotos 1, 4, 7</div></div></div>
<div class="achado aviso">{ic('alerta', 18)}<div><b>Radiador: só suspeita</b><div class="s">não dá para ver com certeza · conferir na visita</div></div></div>
<div class="achado bom">{ic('ok', 18)}<div><b>Airbags fechados, interior inteiro</b><div class="s">fotos 9 a 12</div></div></div></div>
<div class="cartao"><div class="rot">Margem de revenda</div>
<div class="lin"><span>Vendendo rápido</span><b>até lance de R$ 41.200</b></div>
<div class="lin"><span>Sem pressa</span><b>até lance de R$ 47.900</b></div>
<a class="lk pq">De onde vêm esses números {ic('seta', 14)}</a></div>
<div class="cartao trac"><div class="lin"><div><div class="rot">Apoio: peças</div><div class="s">capô, para-choque e farol no Mercado Livre</div></div>{ic('seta', 18)}</div><div class="s">Fora da conta do lance. Quem decide o conserto é você.</div></div>
</div>''' + barra_acao('Baixar PDF', 'doc', 'mic'))

t_creditos = (status_bar() + f'''<div class="corpo topo-claro">
<div class="lin">{botao_icone('voltar', 'liso')}<b>Relatórios</b><span style="width:40px"></span></div>
<div class="saldo"><div class="rot cl">Seu saldo</div><div class="lance">2 relatórios</div><div class="cl2">Use antes do leilão: cada relatório leva de 2 a 6 min.</div></div>
<div class="rot">Comprar mais</div>
<div class="opcao">{'<i class="radio"></i>'}<div class="meio"><b>1 relatório</b><div class="s">para um lote só</div></div><b>R$ ?</b></div>
<div class="opcao on"><i class="radio on"></i><div class="meio"><b>5 relatórios</b> {etiqueta('Mais escolhido', 'marca', False)}<div class="s">favoritos de um leilão</div></div><b>R$ ?</b></div>
<div class="opcao"><i class="radio"></i><div class="meio"><b>15 relatórios</b><div class="s">para quem revende</div></div><b>R$ ?</b></div>
<div class="nota">{ic('info', 16)}<span>Se o relatório falhar, o crédito volta. É estimativa automática, não vistoria.</span></div>
</div>''' + barra_acao('Pagar com Pix', 'pix') + nav('Minha conta'))

celular = ''.join([
    fone('1 · Ao vivo', t_vivo, 'Só o que decide na hora: vídeo, lance, uma etiqueta e a faixa.'),
    fone('2 · Ao vivo com detalhe aberto', t_vivo_det, 'A gaveta sobe; o vídeo encolhe mas continua tocando.'),
    fone('3 · Leilão (agenda)', t_agenda, 'Não é mais grade: é a ordem do leilão, como um placar de jogos.'),
    fone('4 · Busca no texto', t_busca, 'Mostra o trecho e de onde veio: lote, edital ou relatório.'),
    fone('5 · Ficha, com a IA trabalhando', t_ficha, 'O botão mostra o mesmo andamento da ficha: um status só.'),
    fone('6 · Relatório pronto', t_relatorio, 'O produto pago: o que a IA viu, margem e peças como apoio.'),
    fone('7 · Comprar relatórios', t_creditos, 'Compra antes do leilão, com Pix.'),
])

temas = ''.join(f'<div class="col tema t{k}"><h3>{n}</h3><div class="fone pequeno">{t_vivo}</div></div>'
                for k, n in (('a', 'A · Azul-noite (proposta)'), ('b', 'B · Grafite e violeta'), ('c', 'C · Claro e azul')))

web_vivo = f'''<div class="web"><aside class="trilho">{ic('vivo', 22)}{ic('agenda', 22)}{ic('pessoa', 22)}</aside>
<div class="wmeio">{video('l28_1.jpg', 400)}
<div class="wplacar">{placar()}<div class="wacoes">{botao('Abrir no site do leiloeiro', 'cheio', 'externo')}{botao('Favorito', 'tonal', 'estrela')}</div></div></div>
<div class="wlado">{abas(['Conta', 'Margem', 'Fotos', 'Riscos', 'Perguntar'], 'Margem', 'pilulas')}{margem_conteudo()}<div class="div"></div>{conta_conteudo()}</div></div>'''

web_leilao = f'''<div class="web"><aside class="trilho">{ic('vivo', 22)}{ic('agenda', 22)}{ic('pessoa', 22)}</aside>
<div class="wmeio claro"><div class="lin"><div><div class="rot">Freitas · seg 07/12 · 10h</div><div class="h1 esc">Leilão 8220</div></div><div class="campo" style="width:360px">{ic('busca', 18)}<span>Buscar em lotes, editais e relatórios</span></div></div>
<div class="agora-c claro">{foto('l28_1.jpg', cls='th')}<div class="meio">{vivo_tag('Passando agora')}<div class="t">Lote 28 · Honda PCX 160 · lance R$ 12.800</div></div>{botao('Voltar ao vivo', 'tonal', 'vivo', False)}</div>
{secao('Seus favoritos · 13', 'Ver todos')}
<div class="carrossel">{cartao_fav('l32_1.jpg', 'Lote 32 · Shineray 175', 'em 4 lotes', etiqueta('Relatório pronto', 'ok'))}{cartao_fav('l117_1.jpg', 'Lote 117 · HR-V', 'em ~89 lotes', etiqueta('Gerando 7/15', 'marca'))}{cartao_fav('l121_1.jpg', 'Lote 121 · Tiggo 5X', 'em ~93 lotes', etiqueta('Sem relatório'))}{cartao_fav('l62_1.jpg', 'Lote 62 · BYD Dolphin', 'em ~34 lotes', etiqueta('Na fila · 2º', 'marca'))}</div>
{secao('Próximos no leilão')}
<div class="lista">{linha_lote('29', 'Renault Duster 2014', 'inicial 18.000 · FIPE 47.526', ic('seta', 18))}{linha_lote('30', 'VW Gol Track 2016', 'inicial 18.000 · FIPE 44.468', ic('seta', 18))}{linha_lote('32', 'Shineray SHI 175S 2026', 'inicial 7.000 · FIPE 14.696', etiqueta('Pronto', 'ok'), 'l32_1.jpg', True)}</div></div>
<div class="wlado ficha-lado">{foto('l117_1.jpg', 210)}<div class="rot">Lote 117</div><div class="h1 esc" style="font-size:20px">Honda HR-V EX CVT 2016</div><div class="lin g8 wrap">{etiqueta('Pequena monta · frente', 'aviso')}{etiqueta('Financeira')}</div>{relatorio_andando()}</div></div>'''

CSS = '''
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
:root{--ink:#0B1533;--ink2:#17224A;--bg:#F2F4FA;--card:#fff;--tx:#0B1533;--mu:#5B6480;--ln:#E6E9F2;
--marca:#4F5BFF;--marca-s:#ECEEFF;--marca-t:#3340E0;--vivo:#FF3B30;
--ok:#12B76A;--ok-s:#E3F8EE;--ok-t:#067647;--av:#F5A524;--av-s:#FEF3DD;--av-t:#9A5B00;--rv:#F04438;--rv-s:#FEE9E7;--rv-t:#B42318;
--placar:#0B1533;--placar-tx:#fff;--placar-mu:#A9B1CC;
--sombra:0 1px 2px rgba(11,21,51,.06),0 10px 28px rgba(11,21,51,.08)}
.tb{--ink:#18161F;--ink2:#25252E;--bg:#F5F4F8;--marca:#7C5CFF;--marca-s:#F0ECFF;--marca-t:#5B3DE6;--placar:linear-gradient(140deg,#3A2A8F,#18161F 70%);--placar-mu:#B9B3D6}
.tc{--placar:#fff;--placar-tx:#0B1533;--placar-mu:#5B6480;--marca:#2563EB;--marca-s:#E8F0FE;--marca-t:#1D4ED8}
*{box-sizing:border-box;margin:0;padding:0}
body{font:15px/1.4 'Plus Jakarta Sans',system-ui,sans-serif;background:#E9ECF4;color:var(--tx);padding:28px;width:1720px;-webkit-font-smoothing:antialiased}
h1.pg{font-size:28px;font-weight:800;letter-spacing:-.5px}.pgsub{color:var(--mu);margin:4px 0 8px}
h2{font-size:20px;font-weight:800;margin:34px 0 4px;letter-spacing:-.3px}
h3{font-size:14px;font-weight:700;margin:16px 0 2px}.sub{font-size:12.5px;color:var(--mu);margin-bottom:8px;min-height:34px}
.grade{display:flex;flex-wrap:wrap;gap:26px;align-items:flex-start}.col{width:390px}
.fone{width:390px;height:844px;background:var(--bg);border-radius:46px;border:10px solid #0A0E1A;overflow:hidden;position:relative;box-shadow:0 30px 60px rgba(11,21,51,.18);display:flex;flex-direction:column}
.fone.pequeno{transform:scale(.8);transform-origin:top left;margin-bottom:-170px}
.ic{flex:none}
.lin{display:flex;justify-content:space-between;align-items:center;gap:10px}.g8{gap:8px;justify-content:flex-start}.wrap{flex-wrap:wrap}
.rot{font-size:11px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--mu)}.rot.cl{color:var(--placar-mu)}
.h1{font-size:24px;font-weight:800;letter-spacing:-.4px;color:#fff}.h1.esc{color:var(--tx)}
.s{font-size:12.5px;color:var(--mu)}.pq{font-size:12.5px}
.lk{color:var(--marca-t);font-weight:700;font-size:14px;display:inline-flex;align-items:center;gap:2px;cursor:pointer}
.v2{font-size:20px;font-weight:800;font-variant-numeric:tabular-nums;letter-spacing:-.3px}.okt{color:var(--ok-t)}.dir{text-align:right;white-space:nowrap}
.sbar{height:44px;display:flex;justify-content:space-between;align-items:center;padding:0 28px;font-size:14px;color:var(--tx);flex:none}
.sbar.esc{position:absolute;top:0;left:0;right:0;color:#fff;z-index:5}
/* etiquetas */
.eti{display:inline-flex;align-items:center;gap:6px;font-size:12.5px;font-weight:700;border-radius:999px;padding:5px 11px;white-space:nowrap;background:#EEF0F6;color:#3D4663}
.eti .pt{width:7px;height:7px;border-radius:50%;background:currentColor}
.eti.ok{background:var(--ok-s);color:var(--ok-t)}.eti.aviso{background:var(--av-s);color:var(--av-t)}.eti.ruim{background:var(--rv-s);color:var(--rv-t)}
.eti.marca{background:var(--marca-s);color:var(--marca-t)}
.eti.vivo{background:var(--vivo);color:#fff;text-transform:uppercase;font-size:11px;letter-spacing:.06em;padding:4px 10px}
.pisca{background:#fff!important;box-shadow:0 0 0 3px rgba(255,255,255,.35)}
/* botões */
.bt{display:inline-flex;align-items:center;justify-content:center;gap:8px;height:52px;padding:0 22px;border-radius:999px;border:0;font:700 15.5px 'Plus Jakarta Sans',system-ui;cursor:pointer;white-space:nowrap}
.w100{flex:1}.bt.cheio{background:var(--marca);color:#fff;box-shadow:0 6px 16px color-mix(in srgb,var(--marca) 35%,transparent)}
.bt.tonal{background:var(--marca-s);color:var(--marca-t)}
.bti{width:52px;height:52px;border-radius:999px;border:0;display:inline-flex;align-items:center;justify-content:center;flex:none}
.bti.tonal{background:var(--marca-s);color:var(--marca-t)}.bti.liso{background:transparent;color:var(--tx);width:40px;height:40px}
.bti.vidro{background:rgba(255,255,255,.18);color:#fff;backdrop-filter:blur(10px);width:42px;height:42px;border:1px solid rgba(255,255,255,.25)}
/* vídeo e placar */
.video{background-size:cover;background-position:center;position:relative;flex:none;padding:52px 16px 40px;display:flex;flex-direction:column;justify-content:space-between}
.vtopo{display:flex;justify-content:space-between;align-items:center}
.vchip{font-size:12px;font-weight:600;color:#fff;background:rgba(5,10,30,.45);backdrop-filter:blur(8px);border-radius:999px;padding:4px 10px}
.legenda{color:#fff;font-size:13px;font-weight:600;opacity:.92}
.sob{margin:-26px 14px 0;position:relative;z-index:2}.sob.c{margin-top:-20px}
.placar{background:var(--placar);color:var(--placar-tx);border-radius:26px;padding:16px 18px 14px;box-shadow:var(--sombra)}
.tc .placar{border:1px solid var(--ln)}
.tit-placar{font-size:16px;font-weight:700;margin-top:2px;opacity:.95}
.lance{white-space:nowrap;font-size:44px;font-weight:800;letter-spacing:-1.5px;font-variant-numeric:tabular-nums;line-height:1.1;margin:4px 0 10px}
.lance-m{font-size:24px;font-weight:800;letter-spacing:-.6px;font-variant-numeric:tabular-nums}
.placar.mini{display:flex;justify-content:space-between;align-items:center;padding:12px 16px;border-radius:20px}
.cl2{font-size:13px;color:var(--placar-mu)}.cl2 b{color:var(--placar-tx)}
.estrela-on{color:#FFC53D}.estrela-on svg{fill:#FFC53D}
.faixa{display:flex;position:relative;height:8px;border-radius:99px;margin:14px 0 6px;background:transparent}
.sg{height:8px}.sg:first-child{border-radius:99px 0 0 99px}.sg:last-of-type{border-radius:0 99px 99px 0}
.sg.ok{background:var(--ok)}.sg.av{background:var(--av)}.sg.rv{background:var(--rv)}
.faixa i{position:absolute;top:-6px;width:20px;height:20px;margin-left:-10px;border-radius:50%;background:#fff;border:4px solid var(--ink);box-shadow:0 2px 6px rgba(0,0,0,.3)}
.faixa-rot{display:flex;font-size:11px;font-weight:600;color:var(--placar-mu)}.faixa-rot span{white-space:nowrap}.fim-base{align-items:flex-end}.pagaria{font-size:18px;font-weight:800;font-variant-numeric:tabular-nums;margin-bottom:14px}
/* gaveta */
.gaveta{margin:12px 14px 0;background:var(--card);border-radius:24px;padding:8px 14px 14px;box-shadow:var(--sombra);display:flex;flex-direction:column;gap:12px}
.gaveta.aberta{flex:1;margin:10px 0 0;border-radius:28px 28px 0 0;padding-bottom:10px;overflow:hidden}
.alca{width:40px;height:5px;border-radius:9px;background:#D5DAE6;margin:2px auto 0}
.dica{font-size:12px;color:var(--mu);text-align:center;margin-top:-4px}
.abas{display:flex;gap:6px}
.abas.pilulas{overflow:hidden}.abas.pilulas span{padding:8px 12px;border-radius:999px;font-size:13px;font-weight:700;color:var(--mu);background:#F1F3F8;white-space:nowrap}
.abas.pilulas span.on{background:var(--ink);color:#fff}
.abas.segmento{background:#E9ECF4;border-radius:14px;padding:4px}.abas.segmento span{flex:1;text-align:center;padding:9px 0;border-radius:11px;font-size:13.5px;font-weight:700;color:var(--mu)}
.abas.segmento span.on{background:#fff;color:var(--tx);box-shadow:0 1px 3px rgba(11,21,51,.12)}
.cartao{background:var(--card);border-radius:20px;padding:14px 16px;display:flex;flex-direction:column;gap:9px;box-shadow:0 0 0 1px var(--ln)}
.cartao.trac{box-shadow:none;border:1.5px dashed #CDD3E1}
.div{height:1px;background:var(--ln)}
.nota{display:flex;gap:8px;font-size:12.5px;color:var(--mu);align-items:flex-start}.nota svg{margin-top:1px}
/* barra e navegação */
.barra{margin-top:auto;display:flex;gap:10px;padding:12px 16px 10px;background:linear-gradient(180deg,rgba(242,244,250,0),var(--bg) 30%)}
.nav{display:flex;justify-content:space-around;padding:8px 18px 22px;background:var(--card);border-top:1px solid var(--ln);flex:none}
.nav span{display:flex;flex-direction:column;align-items:center;gap:3px;color:#8A93AE;padding:6px 18px;border-radius:16px}
.nav small{font-size:11px;font-weight:700}.nav span.on{color:var(--marca-t);background:var(--marca-s)}
/* agenda */
.topo-esc{background:var(--ink);padding:52px 18px 18px;border-radius:0 0 28px 28px;display:flex;flex-direction:column;gap:14px;flex:none}
.campo{display:flex;align-items:center;gap:10px;height:48px;border-radius:16px;background:var(--card);padding:0 14px;color:var(--mu);font-size:14px;box-shadow:0 0 0 1px var(--ln);flex:1}
.campo.esc{background:rgba(255,255,255,.1);color:#C3C9DD;box-shadow:none}.campo.ativo{box-shadow:0 0 0 2px var(--marca);color:var(--tx)}
.corpo{padding:14px 16px;display:flex;flex-direction:column;gap:12px;overflow:hidden;flex:1}.corpo>*,.folha>*,.topo-esc>*,.gaveta>*{flex-shrink:0}.meio .eti{align-self:flex-start}
.topo-claro{padding-top:4px}
.agora-c{display:flex;align-items:center;gap:12px;background:var(--card);border-radius:20px;padding:10px;box-shadow:var(--sombra)}
.agora-c .meio{display:flex;flex-direction:column;gap:3px}
.img{background-size:cover;background-position:center;border-radius:16px;flex:none}
.th{width:64px;height:56px;border-radius:14px}
.semfoto{border-radius:14px;background:#E4E8F2;color:#97A0BB;display:flex;align-items:center;justify-content:center;flex:none}
.meio{flex:1;min-width:0}.t{font-weight:700;font-size:14.5px}
.sec{display:flex;justify-content:space-between;align-items:baseline;margin-top:4px}.sec h4{font-size:17px;font-weight:800;letter-spacing:-.2px}
.carrossel{display:flex;gap:12px;overflow:hidden;margin-right:-16px}
.fav{width:164px;flex:none;background:var(--card);border-radius:20px;overflow:hidden;box-shadow:0 0 0 1px var(--ln)}
.fav .img{border-radius:0}.favc{padding:10px 12px 12px;display:flex;flex-direction:column;gap:4px;align-items:flex-start}
.lista{background:var(--card);border-radius:20px;box-shadow:0 0 0 1px var(--ln);overflow:hidden}
.linha{display:flex;align-items:center;gap:12px;padding:10px 14px}.linha+.linha{border-top:1px solid var(--ln)}
.ordem{width:28px;font-size:17px;font-weight:800;color:#9AA3BD;font-variant-numeric:tabular-nums;text-align:center}
.linha .th,.linha .semfoto{width:56px;height:48px}.fim{color:#9AA3BD}
.passaram{text-align:center;font-size:13px;color:var(--mu)}
/* busca */
.chips{display:flex;gap:8px}.chip{padding:8px 14px;border-radius:999px;font-size:13px;font-weight:700;background:var(--card);box-shadow:0 0 0 1px var(--ln);color:var(--mu)}
.chip.on{background:var(--ink);color:#fff;box-shadow:none}
.res{display:flex;gap:12px;background:var(--card);border-radius:20px;padding:12px;box-shadow:0 0 0 1px var(--ln)}
.res .th{width:64px;height:64px}.res .meio{display:flex;flex-direction:column;gap:6px}
.trecho{font-size:13px;color:#3D4663;line-height:1.45}mark{background:#FFE58F;border-radius:4px;padding:0 3px;color:var(--tx)}
/* ficha */
.heroi{position:relative;flex:none}.heroi .img{border-radius:0}
.heroi-topo{position:absolute;top:50px;left:16px;right:16px;display:flex;justify-content:space-between}
.contador{position:absolute;bottom:40px;right:16px;display:inline-flex;gap:6px;align-items:center;font-size:12px;font-weight:700;color:#fff;background:rgba(5,10,30,.55);border-radius:999px;padding:5px 10px}
.folha{margin-top:-28px;background:var(--bg);border-radius:28px 28px 0 0;position:relative;padding:18px 16px 0;display:flex;flex-direction:column;gap:10px;flex:1;overflow:hidden}
.grade2{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.tile{background:var(--card);border-radius:18px;padding:12px 14px;box-shadow:0 0 0 1px var(--ln);display:flex;flex-direction:column;gap:2px}
.ia-cartao{border-radius:22px;padding:14px 16px;background:linear-gradient(var(--card),var(--card)) padding-box,linear-gradient(135deg,var(--marca),#22D3EE,#A855F7) border-box;border:2px solid transparent;display:flex;flex-direction:column;gap:10px}
.brandc{color:var(--marca)}.passos{display:flex;flex-direction:column;gap:6px}
.ps{font-size:13.5px;color:#9AA3BD;display:flex;gap:8px;align-items:center}.ps.ok{color:var(--ok-t)}.ps.ag{color:var(--marca-t);font-weight:700}
.agora{font-size:12.5px;color:var(--mu);background:#F5F6FB;border-radius:12px;padding:8px 10px;margin-left:24px}
.spin{width:14px;height:14px;border-radius:50%;border:2.5px solid var(--marca-s);border-top-color:var(--marca);flex:none}
.prog{height:6px;border-radius:9px;background:var(--marca-s);overflow:hidden}.prog i{display:block;height:100%;background:var(--marca);border-radius:9px}
.achado{display:flex;gap:10px;align-items:flex-start;padding:4px 0}.achado.ruim{color:var(--rv-t)}.achado.aviso{color:var(--av-t)}.achado.bom{color:var(--ok-t)}
.achado b{color:var(--tx);font-size:14px}
/* créditos */
.saldo{background:var(--ink);color:#fff;border-radius:24px;padding:18px;display:flex;flex-direction:column;gap:2px;--placar-mu:#A9B1CC;--placar-tx:#fff}
.opcao{display:flex;align-items:center;gap:12px;background:var(--card);border-radius:18px;padding:14px;box-shadow:0 0 0 1px var(--ln)}
.opcao.on{box-shadow:0 0 0 2px var(--marca)}
.radio{width:20px;height:20px;border-radius:50%;border:2px solid #C3C9DD;flex:none}.radio.on{border:6px solid var(--marca)}
/* web */
.web{display:flex;background:var(--bg);border-radius:22px;overflow:hidden;box-shadow:0 30px 60px rgba(11,21,51,.14);min-height:640px;margin-top:8px}
.trilho{width:72px;background:var(--ink);display:flex;flex-direction:column;align-items:center;gap:26px;padding-top:28px;color:#8A93AE}.trilho svg:first-child{color:#fff}
.wmeio{flex:1;padding:20px;display:flex;flex-direction:column;gap:14px;min-width:0}.wmeio .video{border-radius:22px}
.wplacar{display:flex;gap:14px;align-items:stretch}.wplacar .placar{flex:1}.wacoes{display:flex;flex-direction:column;gap:10px;justify-content:center;width:270px}.wacoes .bt{flex:none;width:100%}
.wlado{width:400px;padding:20px 20px 20px 0;display:flex;flex-direction:column;gap:12px}
.ficha-lado{padding-left:0}.ficha-lado .img{border-radius:20px}
.agora-c.claro .meio{gap:6px}
.estudo-grade{display:grid;grid-template-columns:repeat(4,1fr);gap:18px}
.ref{background:#fff;border-radius:18px;overflow:hidden;box-shadow:var(--sombra)}.ref img{width:100%;display:block}
.ref div{padding:12px 14px}.ref b{display:block;margin-bottom:4px}.ref span{font-size:13px;color:var(--mu)}
.regras{display:grid;grid-template-columns:repeat(3,1fr);gap:18px;margin-top:10px}
.regra{background:#fff;border-radius:18px;padding:16px 18px;box-shadow:var(--sombra)}.regra h4{font-size:16px;margin-bottom:8px}
.regra li{margin:5px 0 5px 18px;font-size:14px}.regra .exemplo{margin-top:12px;display:flex;gap:8px;flex-wrap:wrap;align-items:center}
'''

def pagina(titulo, corpo):
    return (f'<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{titulo}</title><style>{CSS}</style></head><body>{corpo}</body></html>')

telas = pagina('Telas v4', f'''<h1 class="pg">Telas v4 · rascunho</h1>
<div class="pgsub">Só desenho. Lotes, fotos e FIPE são do leilão 8220; lance, margem e anúncios são exemplos.</div>
<h2>Celular</h2><div class="grade">{celular}</div>
<h2>Três tons para escolher (mesma tela, só muda a cor)</h2>
<div class="pgsub">Verde, amarelo e vermelho ficam reservados para a margem. Por isso a cor da marca é azul ou violeta.</div>
<div class="grade">{temas}</div>
<h2>Computador · Ao vivo</h2>{web_vivo}
<h2>Computador · Leilão, com a mesma ficha ao lado</h2>{web_leilao}''')
(AQUI / 'telas-v4.html').write_text(telas.replace('class="col tema tb"', 'class="col tema tb"'), encoding='utf-8')

# ---------------- estudo ----------------
if EST:
    def corta(arq, caixa, nome):
        Image.open(EST / arq).convert('RGB').crop(caixa).save(IMG / nome, quality=88)
    def tile(j): x = 10 + (j % 2) * 605; y = 10 + (j // 2) * 460; return (x, y, x + 600, y + 450)
    corta('img/folha_car-auction-app_0.png', tile(1), 'ref_bidbus.jpg')
    corta('img/folha_car-auction-app_0.png', tile(3), 'ref_redcar.jpg')
    corta('img/folha_car-auction-app_1.png', tile(1), 'ref_laranja.jpg')
    corta('img/folha_live-score-app_0.png', tile(2), 'ref_scoresync.jpg')
    corta('img/folha_live-score-app_2.png', tile(0), 'ref_vidro.jpg')
    corta('img/folha_live-score-app_2.png', tile(4), 'ref_playtime.jpg')
    corta('img/folha_live-score-app_1.png', tile(5), 'ref_skora.jpg')
    corta('m3_buttons.png', (175, 1625, 1180, 2000), 'ref_m3.jpg')

refs = [
 ('ref_bidbus.jpg', 'Bidbus (leilão de carro)', 'Cartão "ao vivo" com etiqueta LIVE, lance grande e tempo. Uma cor forte só, para destaque.'),
 ('ref_redcar.jpg', 'Redcar (leilão de carro)', 'Barra fixa embaixo com o lance atual e um botão. Lista com etiqueta de situação.'),
 ('ref_laranja.jpg', 'Leilão em laranja', 'Lance enorme no centro, o resto pequeno. Botão em pílula ocupando a largura.'),
 ('ref_scoresync.jpg', 'ScoreSync (placar ao vivo)', 'Placar fixo no alto e abas embaixo: o detalhe abre sem sair da tela.'),
 ('ref_vidro.jpg', 'Detalhe do jogo', 'Abas em segmento (escalação, estatística, linha do tempo) sob o placar.'),
 ('ref_playtime.jpg', 'PlayTime (vídeo ao vivo)', 'Vídeo com a etiqueta Live por cima e o placar logo abaixo.'),
 ('ref_skora.jpg', 'Skora', 'Fundo escuro e uma cor de destaque. Listas densas, mas com respiro.'),
 ('ref_m3.jpg', 'Material 3 (Google)', 'Cinco tipos de botão: cheio, tonal, contorno, texto e elevado. Texto curto, só a primeira letra maiúscula.'),
]
estudo = pagina('Estudo de design', f'''<h1 class="pg">Estudo de design · antes da v4</h1>
<div class="pgsub">Abri as buscas do Dribbble e do Behance (leilão de carro, lance e placar ao vivo), o guia de botões do Google e dois artigos de tendências de 2026.</div>
<h2>O que copiei de cada referência</h2>
<div class="estudo-grade">{''.join(f'<div class="ref"><img src="img/{a}"><div><b>{t}</b><span>{d}</span></div></div>' for a, t, d in refs)}</div>
<h2>Regras que saíram do estudo</h2>
<div class="regras">
<div class="regra"><h4>Botões</h4><ul><li>Pílula, 52 de altura, texto curto com só a primeira letra maiúscula.</li><li>Um botão cheio por tela. O segundo é tonal (fundo claro da mesma cor), nunca contorno fino.</li><li>Ícone à esquerda quando ajuda a entender.</li></ul>
<div class="exemplo">{botao('Abrir no site', 'cheio', 'externo', False)}{botao('Favorito', 'tonal', 'estrela', False)}{botao_icone('mic')}</div></div>
<div class="regra"><h4>Texto</h4><ul><li>Uma fonte com personalidade (Plus Jakarta Sans) no lugar da fonte do sistema.</li><li>Número grande e grosso, com largura fixa para não pular ao mudar.</li><li>Sobretítulo pequeno em caixa alta para dizer o que é o número.</li></ul>
<div class="exemplo"><div><div class="rot">Lance atual</div><div class="v2" style="font-size:32px">R$ 12.800</div></div></div></div>
<div class="regra"><h4>Etiquetas</h4><ul><li>Pílula com fundo claro, texto escuro da mesma cor e um ponto.</li><li>Situação sempre escrita, nunca só cor.</li><li>“Ao vivo” é a única etiqueta vermelha cheia.</li></ul>
<div class="exemplo">{vivo_tag()}{etiqueta('Sobra vendendo rápido', 'ok')}{etiqueta('Só sem pressa', 'aviso')}{etiqueta('Gerando 7/15', 'marca')}</div></div>
<div class="regra"><h4>Divisões</h4><ul><li>Cartões com sombra leve e cantos de 20, sem borda grossa.</li><li>Seções com título forte e “Ver todos” à direita.</li><li>Lista dentro de um só cartão, separada por linha fina.</li></ul></div>
<div class="regra"><h4>Cor</h4><ul><li>Base escura (azul-noite) no placar e no topo: dá peso e contraste.</li><li>Uma cor de marca (índigo) só para ação.</li><li>Verde, amarelo e vermelho só para margem; por isso a marca não é verde.</li></ul></div>
<div class="regra"><h4>Ao vivo</h4><ul><li>Como placar de jogo: o número grande fica fixo e o resto vai para abas.</li><li>O detalhe sobe numa gaveta; o vídeo encolhe e não para.</li><li>Lista do leilão em ordem, como agenda de jogos, e não em grade.</li></ul></div>
</div>''')
(AQUI / 'estudo.html').write_text(estudo, encoding='utf-8')
print('ok')
