# Gera design/prototipo-v6.html: protótipo CLICÁVEL (como o modo Protótipo do Figma) da aba Leilões v6.
# Peças e estilo vêm do gerar_v6.py. Cada elemento clicável tem data-ir (tela), data-folha (abre por cima),
# data-aba (troca aba) ou data-aviso (mostra o que aconteceria). Clicar fora de um alvo acende as áreas clicáveis.
import gerar_v6 as g
from gerar_v6 import eti, faixa, video, linha, CSS, TOK, AQUI

def topo_lei():
    return '<div class="topo"><span class="volta" data-ir="leiloes" data-como="volta">‹ Leilões</span><span class="ttl">Freitas 04/12 · Financeiras</span><span class="ic" data-ir="busca">⌕</span></div>'

def nav(ativa='leiloes'):
    return (f'<div class="nav"><span class="{"on" if ativa=="leiloes" else ""}" data-ir="leiloes">☰<small>Leilões</small></span>'
            f'<span class="{"on" if ativa=="conta" else ""}" data-ir="conta">◯<small>Minha conta</small></span></div>')

def placar_cl():
    return f'''<div class="placar">
<div class="lin"><span class="rot cl">Lote 63 · lido há 2 s</span><span class="estr" data-aviso="★ Lote 63 virou favorito. Ele aparece na aba Favoritos.">★</span></div>
<div class="tit">Hyundai HB20 10M Comfort · 2024</div>
<div class="lin fim"><div class="lance">R$ 47.500</div><div class="dir"><span class="rot cl">Você pagaria</span><b class="pg">R$ 52.405</b></div></div>
{faixa()}
<div class="lin fim2">{eti('Dentro do máximo','aviso')}<span class="fase">DOU-LHE UMA</span><span class="bt-det" data-folha="det63">Detalhes ›</span></div></div>'''

def item(n, t, s, fim, foto=None, fav=False, folha='det117'):
    return linha(n, t, s, fim, foto, fav).replace('<div class="li">', f'<div class="li" data-folha="{folha}">', 1)

PROX = (item(64,'VW Gol Track 2016','inicial 18.000 · FIPE 44.468 · máx 21.900',eti('Pronto','ok',False))
        + item(65,'Fiat Uno Vivace 2015','inicial 12.000 · FIPE 27.154 · máx 14.300','<span class="seta">›</span>')
        + item(66,'Shineray SHI 175S 2026','inicial 7.000 · FIPE 14.696',eti('Gerando 7/15','marca',False),'l32_1.jpg',True)
        + item(67,'Renault Duster 2014','inicial 18.000 · FIPE 47.526 · máx 24.100','<span class="seta">›</span>'))
FAVS = (item(117,'Honda HR-V EX CVT 2016','em ~54 lotes · máx 41.200',eti('Relatório pronto','ok',False),'l117_1.jpg',True)
        + item(66,'Shineray SHI 175S 2026','em 3 lotes',eti('Gerando 7/15','marca',False),'l32_1.jpg',True)
        + item(121,'Caoa Chery Tiggo 5X 2021','em ~58 lotes',eti('Sem relatório',ponto=False),'l121_1.jpg',True))

def seg(nome, itens, ativa):
    return f'<div class="seg" data-grupo="{nome}">' + ''.join(
        f'<span class="{"on" if v==ativa else ""}" data-aba="{nome}:{v}">{t}</span>' for v, t in itens) + '</div>'

LISTA = f'''<div class="lista">{seg('lista',[('prox','Próximos'),('fav','Favoritos · 3'),('todos','Todos · 240')],'prox')}
<div class="busca" data-ir="busca">⌕ <span>Ir para o lote: número, carro ou palavra</span></div>
<div data-painel="lista:prox">{PROX}<div class="pass">62 lotes já passaram · <u data-aba="lista:todos">ver resultados</u></div></div>
<div data-painel="lista:fav" hidden>{FAVS}<div class="nota">Avisamos 3 lotes antes de um favorito entrar.</div></div>
<div data-painel="lista:todos" hidden>{item(1,'Nissan Versa Excl 2024','vendido R$ 54.000 · condicional',eti('Passou','neutra',False))}{item(2,'Fiat Argo Drive 2022','vendido R$ 32.000',eti('Passou','neutra',False))}<div class="nota">… todos os 240 lotes, em ordem.</div></div>
</div>'''

def barra_site():
    return '<div class="barra"><span class="cta" data-aviso="Abre a página do lote 63 no site da Freitas, numa aba nova. É lá que se dá o lance.">Abrir lote 63 no site ↗</span></div>'


def form_novo():
    return f'''<div data-painel="novo:form">
<label class="campo"><span>Link do leilão no site</span><span class="inp">https://www.freitasleiloeiro.com.br/Leiloes/…leilaoId=8230</span><small>Freitas, VIP ou Sodré. O sistema descobre qual é.</small></label>
<label class="campo"><span>Link do vídeo no YouTube</span><span class="inp vazio">https://www.youtube.com/watch?v=…</span><small>Pode deixar para depois: a live costuma sair no dia.</small></label>
<label class="campo"><span>Nome (opcional)</span><span class="inp vazio">Ex.: Freitas 08/12 · Bradesco</span></label>
<span class="cta" data-aba="novo:busc">Cadastrar e buscar os lotes</span>
<div class="nota">Leiloeiro, comissão, taxa, lotes, fichas, fotos e a análise (ótimo/máximo) vêm sozinhos. Nada para digitar.</div>
<span class="rot">Ou traga um que já está no painel (sem link)</span>
<div class="li"><span class="meio"><b>Freitas 04/12 · Veículos</b><small>438 lotes · tem vídeo</small></span><span class="cta2" data-aba="novo:busc">Trazer</span></div>
<div class="li"><span class="meio"><b>Sodré 03/12 · Bancos</b><small>337 lotes</small></span><span class="cta2" data-aba="novo:busc">Trazer</span></div>
</div>
<div data-painel="novo:busc" hidden>
<div class="ia"><div class="lin"><b>Freitas 08/12 · Bradesco</b>{eti('Buscando','marca')}</div>
<div class="ps ok">✓ Link reconhecido: Freitas Leiloeiro, leilão 8230</div><div class="ps ok">✓ 312 lotes na lista</div>
<div class="ps ag"><i class="spin"></i>Lendo fichas e fotos: 96 de 312</div>
<div class="prog"><i style="width:31%"></i></div><small class="mu">Devagar de propósito (o site bloqueia quem vai rápido). Pode sair: continua sozinho.</small></div>
<span class="cta" data-ir="aovivo">Abrir o leilão (já dá para ver os lotes)</span></div>'''

T = {}
T['leiloes'] = f'''<div class="topo"><span class="ttl">Leilões</span></div><div class="corpo">
<span class="cta novo" data-ir="novo">+ Novo leilão <small>só equipe</small></span>
<span class="rot">Ao vivo agora</span>
<div class="vivo-c" data-ir="aovivo"><span class="th g" style="background-image:url(img/l28_1.jpg)"></span><div class="meio"><span>{eti('Ao vivo','vivo')}</span><b>Freitas 04/12 · Financeiras</b><small>lote 63 · lance R$ 47.500</small></div><span class="cta2">Assistir</span></div>
<span class="rot">Próximos</span>
<div class="li" data-ir="aovivo"><span class="meio"><b>Freitas 08/12 · Bradesco</b><small>seg 08/12 · 10h · 312 lotes · 2 favoritos</small></span><span class="seta">›</span></div>
<div class="li" data-ir="aovivo"><span class="meio"><b>VIP · Financeiras</b><small>qua 10/12 · 14h · 226 lotes</small></span><span class="seta">›</span></div>
<span class="rot">Já passaram (gravação)</span>
<div class="li" data-ir="aovivo"><span class="meio"><b>Sodré 03/12 · Bancos</b><small>337 lotes · ver como foi</small></span><span class="seta">›</span></div>
</div>{nav()}'''
T['aovivo'] = topo_lei() + video() + placar_cl() + LISTA + barra_site() + nav()
T['novo'] = f'''<div class="topo"><span class="volta" data-ir="leiloes" data-como="volta">‹ Leilões</span><span class="ttl">Novo leilão</span><span></span></div><div class="corpo">{form_novo()}</div>{nav()}'''
T['busca'] = f'''<div class="topo"><span class="volta" data-ir="aovivo" data-como="volta">‹ Voltar</span><span class="ttl">Ir para o lote</span><span></span></div><div class="corpo">
<div class="busca ativa">⌕ <b>117</b><span class="lp" data-ir="aovivo" data-como="volta">✕</span></div>
<div class="nota">Achou pelo número. Também acha por carro ("hrv 2016") ou palavra da ficha ("radiador").</div>
{item(117,'Honda HR-V EX CVT 2016','inicial 33.000 · FIPE 80.770 · máx 41.200',eti('Relatório pronto','ok',False),'l117_1.jpg',True)}
<div class="nota">Toque no lote para ver o detalhe.</div></div>{nav()}'''
T['conta'] = f'''<div class="topo"><span class="ttl">Minha conta</span></div><div class="corpo">
<div class="sem"><b>Pessoa de teste</b><small>2 relatórios de saldo</small><span class="cta2" data-aviso="Abre a compra de relatórios (Pix). Fica para a fase paga.">Comprar relatórios</span></div>
<span class="rot">Aparência</span>{seg('tema',[('auto','Automático'),('claro','Claro'),('escuro','Escuro')],'auto')}
<span class="cta2 linha" data-aviso="Sai da conta e volta para a tela Entrar.">Sair</span></div>{nav('conta')}'''

def detalhe(id_, n, titulo, sub, foto, fipe, inicial, pagaria, otimo, maximo, rel):
    rel_html = (f'''<div class="ia"><div class="lin"><b>✦ Relatório do lote</b>{eti('Pronto','ok')}</div><div class="ps ok">✓ Frente batida (fotos 1, 4, 7)</div><div class="ps">⚠ Radiador: só suspeita, conferir na visita</div><div class="ps ok">✓ Airbags fechados, interior inteiro</div><span class="cta2" data-aviso="Abre o relatório completo em tela cheia.">Ver relatório completo</span></div>'''
                if rel == 'pronto' else
                f'''<div class="sem" data-estado="pedir"><b>Ainda sem relatório</b><small>A IA olha as fotos e acha o preço de revenda. 1 crédito · 2 a 6 min · você tem 2.</small><span class="cta2" data-gerar>Pedir relatório</span></div>
<div class="ia" data-estado="gerando" hidden><div class="lin"><b>✦ Relatório do lote</b>{eti('Gerando','marca')}</div><div class="ps ok">✓ Ficha e edital lidos</div><div class="ps ag"><i class="spin"></i>Olhando a foto 2 de 15</div><div class="agora">Agora: frente, para-choque e farol direito.</div><div class="prog"><i style="width:15%"></i></div><small class="mu">Pode fechar: a gente avisa quando terminar.</small></div>''')
    return f'''<div class="veu" data-fechar></div><div class="folha" data-id="{id_}">
<div class="alca" data-fechar></div>
<div class="fcab"><span class="th g" style="background-image:url(img/{foto})"></span><div><span class="rot">Lote {n} · {sub}</span><b class="h2">{titulo}</b></div><span class="x" data-fechar>✕</span></div>
{seg(id_,[('res','Resumo'),('rel','Relatório'),('fot','Fotos'),('conta','Conta'),('ed','Edital')],'res')}
<div data-painel="{id_}:res"><div class="tiles"><div><span class="rot">FIPE</span><b>{fipe}</b></div><div><span class="rot">Lance inicial</span><b>{inicial}</b><small>pagaria {pagaria}</small></div><div><span class="rot">Ótimo até</span><b>{otimo}</b></div><div><span class="rot">Máximo</span><b>{maximo}</b></div></div><div class="nota">Pátio Santo André/SP · documento normal · IPVA 2026 pago.</div></div>
<div data-painel="{id_}:rel" hidden>{rel_html}</div>
<div data-painel="{id_}:fot" hidden><div class="fotos"><span style="background-image:url(img/{foto})"></span><span style="background-image:url(img/l117_2.jpg)"></span><span style="background-image:url(img/l117_3.jpg)"></span></div><small class="mu">15 fotos · toque para ampliar</small></div>
<div data-painel="{id_}:conta" hidden><div class="tiles"><div><span class="rot">Lance</span><b>R$ 47.500</b></div><div><span class="rot">5% do leiloeiro</span><b>R$ 2.375</b></div><div><span class="rot">Taxa (edital)</span><b>R$ 2.530</b></div><div><span class="rot">Você pagaria</span><b>R$ 52.405</b></div></div><div class="nota">Frete, documento e conserto não entram.</div></div>
<div data-painel="{id_}:ed" hidden><div class="nota">Taxa: despesas operacionais R$ 2.350 + logística R$ 180. Pagamento em 2 dias úteis.</div><span class="cta2" data-aviso="Abre o PDF do edital numa aba nova.">Abrir edital ↗</span></div>
</div>'''

FOLHAS = {
    'det63': detalhe('det63', 63, 'Hyundai HB20 10M Comfort 2024', 'passando agora', 'l28_2.jpg', 'R$ 72.100', 'R$ 38.000', 'R$ 42.430', 'R$ 35.355', 'R$ 50.507', 'pedir'),
    'det117': detalhe('det117', 117, 'Honda HR-V EX CVT 2016', 'em ~54 lotes', 'l117_1.jpg', 'R$ 80.770', 'R$ 33.000', 'R$ 37.000', 'R$ 35.000', 'R$ 41.200', 'pronto'),
}

FLUXO = [
    ('Leilões', 'card “Ao vivo agora” / Assistir', 'Leilão ao vivo', 'tela nova (entra da direita)'),
    ('Leilões', '+ Novo leilão (só equipe)', 'Novo leilão', 'tela nova'),
    ('Novo leilão', 'Cadastrar e buscar os lotes / Trazer', 'andamento da busca', 'troca no lugar; pode sair'),
    ('Novo leilão', 'Abrir o leilão', 'Leilão (lotes já aparecem)', 'tela nova'),
    ('Leilões', 'um leilão em Próximos ou Já passaram', 'Leilão (agenda ou gravação)', 'tela nova'),
    ('Leilão ao vivo', '‹ Leilões (topo) ou aba Leilões (baixo)', 'Leilões', 'volta (sai pela direita)'),
    ('Leilão ao vivo', 'Detalhes › no placar', 'Detalhe do lote que está passando', 'folha sobe por cima; vídeo segue tocando'),
    ('Leilão ao vivo', 'um lote da lista', 'Detalhe daquele lote', 'folha sobe por cima'),
    ('Leilão ao vivo', 'Próximos / Favoritos / Todos', 'outra lista', 'troca no lugar'),
    ('Leilão ao vivo', 'Ir para o lote (busca) ou ⌕', 'Ir para o lote', 'tela nova com teclado aberto'),
    ('Leilão ao vivo', '★ no placar', '—', 'vira favorito (aviso rápido)'),
    ('Leilão ao vivo', 'Abrir lote no site', 'site do leiloeiro', 'aba nova do navegador'),
    ('Detalhe', 'Resumo / Relatório / Fotos / Conta / Edital', 'parte do detalhe', 'troca no lugar'),
    ('Detalhe', 'Pedir relatório', 'andamento da IA', 'troca no lugar; dá para fechar'),
    ('Detalhe', '✕, alça ou fundo escuro', 'Leilão ao vivo', 'folha desce'),
    ('Ir para o lote', 'um resultado', 'Detalhe daquele lote', 'folha sobe por cima'),
    ('Computador', 'um lote, Detalhes ou a busca', 'detalhe / busca na coluna da direita', 'desliza da direita no lugar da lista; ‹ Voltar aos lotes'),
    ('Computador', 'Leilões / Conta na barra lateral', 'Leilões / Minha conta', 'troca a tela inteira'),
]

def trilho(ativa='leiloes'):
    return (f'<aside class="trilho"><span class="{"on" if ativa=="leiloes" else ""}" data-ir="leiloes">☰<small>Leilões</small></span>'
            f'<span class="{"on" if ativa=="conta" else ""}" data-ir="conta">◯<small>Conta</small></span></aside>')

LISTA_D = LISTA.replace('<div class="busca" data-ir="busca">', '<div class="busca" data-folha="buscaD">')
D = {}
D['leiloes'] = trilho() + f'''<div class="wcentro"><div class="lin"><div class="h1d">Leilões</div><span class="cta novo" data-ir="novo">+ Novo leilão <small>só equipe</small></span></div>
<span class="rot">Ao vivo agora</span>
<div class="vivo-c grande" data-ir="aovivo"><span class="th gg" style="background-image:url(img/l28_1.jpg)"></span><div class="meio"><span>{eti('Ao vivo','vivo')}</span><b>Freitas 04/12 · Financeiras</b><small>lote 63 · lance R$ 47.500 · 240 lotes</small></div><span class="cta2">Assistir</span></div>
<span class="rot">Próximos</span><div class="cards">
<div class="cardd" data-ir="aovivo"><b>Freitas 08/12 · Bradesco</b><small>seg 08/12 · 10h · 312 lotes · 2 favoritos</small></div>
<div class="cardd" data-ir="aovivo"><b>VIP · Financeiras</b><small>qua 10/12 · 14h · 226 lotes</small></div>
<div class="cardd" data-ir="aovivo"><b>Sodré 03/12 · Bancos</b><small>já passou · ver gravação</small></div></div></div>'''
D['aovivo'] = trilho() + f'''<div class="wesq"><div class="topo w"><span class="volta" data-ir="leiloes" data-como="volta">‹ Leilões</span><span class="ttl">Freitas 04/12 · Financeiras</span><span class="mu">sex 04/12 · 240 lotes</span></div>
{video(330)}{placar_cl()}<span class="cta" data-aviso="Abre a página do lote 63 no site da Freitas, numa aba nova.">Abrir lote 63 no site ↗</span></div>
<div class="wdir">{LISTA_D}</div>'''
D['novo'] = trilho() + f'''<div class="wcentro estreito"><div class="lin"><span class="volta" data-ir="leiloes" data-como="volta">‹ Leilões</span></div><div class="h1d">Novo leilão</div>{form_novo()}</div>'''
D['conta'] = trilho('conta') + f'''<div class="wcentro"><div class="h1d">Minha conta</div><div class="sem"><b>Pessoa de teste</b><small>2 relatórios de saldo</small><span class="cta2" data-aviso="Abre a compra de relatórios (Pix). Fica para a fase paga.">Comprar relatórios</span></div>
<span class="rot">Aparência</span>{seg('temaD',[('auto','Automático'),('claro','Claro'),('escuro','Escuro')],'auto')}</div>'''
BUSCA_D = f'''<div class="folha"><span class="voltar" data-fechar>‹ Voltar aos lotes</span><div class="busca ativa">⌕ <b>117</b></div>
<div class="nota">Achou pelo número. Também acha por carro ("hrv 2016") ou palavra da ficha ("radiador").</div>
{item(117,'Honda HR-V EX CVT 2016','inicial 33.000 · FIPE 80.770 · máx 41.200',eti('Relatório pronto','ok',False),'l117_1.jpg',True)}</div>'''

telas = ''.join(f'<section class="tela" data-tela="{k}"{"" if k=="leiloes" else " hidden"}>{v}</section>' for k, v in T.items())
folhas = ''.join(f'<section class="camada" data-camada="{k}" hidden>{v}</section>' for k, v in FOLHAS.items())
telasD = ''.join(f'<section class="tela telad" data-tela="{k}"{"" if k=="leiloes" else " hidden"}>{v}</section>' for k, v in D.items())
folhasD = ''.join(f'<section class="camada" data-camada="{k}" hidden>{v.replace("<div class=\"alca\" data-fechar></div>", "<span class=\"voltar\" data-fechar>‹ Voltar aos lotes</span>")}</section>' for k, v in FOLHAS.items()) + f'<section class="camada" data-camada="buscaD" hidden>{BUSCA_D}</section>'
fluxo = ''.join(f'<tr><td>{a}</td><td>{b}</td><td>→ {c}</td><td>{d}</td></tr>' for a, b, c, d in FLUXO)

EXTRA = '''
.cta.novo{display:flex;justify-content:center;gap:8px;align-items:center}.cta.novo small{font-size:10px;background:rgba(255,255,255,.2);border-radius:99px;padding:2px 7px}
.campo{display:flex;flex-direction:column;gap:4px;font-weight:700;font-size:12.5px;color:var(--tx2)}.campo small{font-weight:500}
.inp{background:var(--sup);border:1px solid var(--ln2,#555);border-radius:12px;padding:11px 12px;color:var(--tx);font-weight:500;font-size:12.5px;word-break:break-all}.inp.vazio{color:var(--tx3)}
.wcentro.estreito{max-width:620px}.wcentro [data-painel]{display:flex;flex-direction:column;gap:10px}.corpo [data-painel]{display:flex;flex-direction:column;gap:9px}

.web{position:relative;width:1180px;height:700px;margin:0;flex:none}.tela.telad{flex-direction:row}.web[hidden]{display:none}.telad{flex-direction:row}
.web .tela{display:flex}.web .tela[hidden]{display:none}
.wcentro{flex:1;padding:28px 40px;display:flex;flex-direction:column;gap:12px;overflow:hidden}.h1d{font-size:26px;font-weight:800}
.vivo-c.grande{padding:16px}.th.gg{width:180px;height:100px}.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
.cardd{background:var(--sup);border:1px solid var(--ln);border-radius:14px;padding:14px;display:flex;flex-direction:column;gap:4px}.cardd small{color:var(--tx2)}
.web .camada{left:auto;width:36%;top:0;bottom:0}.web .camada .veu{display:none}.web .camada .folha{top:0;border-radius:0;height:100%;animation:entra .28s ease;border-left:1px solid var(--ln);padding:14px}
.web .wdir .lista{padding:0}.voltar{color:var(--marca-t);font-weight:800}
[hidden]{display:none!important}
.disp{display:flex;gap:8px;margin:0 0 6px}.dispositivo[hidden]{display:none!important}.disp-area{display:flex;flex-direction:column;gap:8px}

body{display:flex;gap:40px;align-items:flex-start;flex-wrap:wrap}
.painel-lado{max-width:620px}.painel-lado p{color:#aaa;line-height:1.5;font-size:13.5px}
.ctrl{display:flex;gap:8px;margin:14px 0}.ctrl button{background:#221f2e;color:#eee;border:1px solid #3a3550;border-radius:99px;padding:8px 14px;font-weight:700;cursor:pointer}.ctrl button.on{background:#6d4cff;border-color:#6d4cff}
table{border-collapse:collapse;font-size:12.5px;margin-top:10px}td{border-bottom:1px solid #2a2735;padding:7px 8px;color:#ddd;vertical-align:top}td:first-child{color:#9a94b5;white-space:nowrap}td:nth-child(3){color:#c7b8ff;font-weight:700}
.fone{cursor:default}.tela{position:absolute;inset:0;display:flex;flex-direction:column;background:var(--fundo);transition:transform .28s ease}.tela[hidden]{display:none}
.camada{position:absolute;inset:0;z-index:5}.camada[hidden]{display:none}.camada .folha{animation:sobe .28s ease}.camada .veu{animation:fade .28s}
@keyframes sobe{from{transform:translateY(100%)}to{transform:none}}@keyframes fade{from{opacity:0}}
.entra{animation:entra .28s ease}.volta-anim{animation:voltaA .28s ease}@keyframes entra{from{transform:translateX(100%)}}@keyframes voltaA{from{transform:translateX(-30%);opacity:.6}}
[data-ir],[data-folha],[data-aba],[data-aviso],[data-fechar],[data-gerar]{cursor:pointer}
.dicas [data-ir],.dicas [data-folha],.dicas [data-aba],.dicas [data-aviso],.dicas [data-fechar],.dicas [data-gerar]{outline:2px solid #2f8cff;outline-offset:-2px;background-color:rgba(47,140,255,.18)!important}
.toast{position:absolute;left:12px;right:12px;bottom:96px;background:#18161f;color:#fff;border-radius:14px;padding:12px 14px;font-size:12.5px;z-index:9;box-shadow:0 8px 24px rgba(0,0,0,.4);animation:fade .2s}
.folha{top:200px}
'''

JS = r'''
const atual=new Map();
function vis(d){return atual.get(d)||'leiloes'}
function fechar(d){d.querySelectorAll('.camada').forEach(c=>c.hidden=true)}
function ir(d,t,como){if(t===vis(d))return fechar(d);const de=d.querySelector(`[data-tela="${vis(d)}"]`),para=d.querySelector(`[data-tela="${t}"]`);
 fechar(d);de.hidden=true;para.hidden=false;para.classList.remove('entra','volta-anim');void para.offsetWidth;para.classList.add(como==='volta'?'volta-anim':'entra');atual.set(d,t)}
function aviso(d,txt){const t=document.createElement('div');t.className='toast';t.textContent=txt;d.append(t);setTimeout(()=>t.remove(),2600)}
function dicas(d,ms){d.classList.add('dicas');setTimeout(()=>d.classList.remove('dicas'),ms)}
document.querySelectorAll('.dispositivo').forEach(d=>d.addEventListener('click',e=>{
 const el=e.target.closest('[data-ir],[data-folha],[data-aba],[data-aviso],[data-fechar],[data-gerar]');
 if(!el)return dicas(d,700);
 if(el.dataset.ir)return ir(d,el.dataset.ir,el.dataset.como);
 if(el.dataset.folha){fechar(d);d.querySelector(`[data-camada="${el.dataset.folha}"]`).hidden=false;return}
 if('fechar' in el.dataset)return fechar(d);
 if(el.dataset.aviso)return aviso(d,el.dataset.aviso);
 if('gerar' in el.dataset){const f=el.closest('.folha');f.querySelector('[data-estado="pedir"]').hidden=true;f.querySelector('[data-estado="gerando"]').hidden=false;return}
 if(el.dataset.aba){const[gp,v]=el.dataset.aba.split(':');const raiz=el.closest('.folha,.tela')||d;
  raiz.querySelectorAll(`[data-grupo="${gp}"] span`).forEach(x=>x.classList.toggle('on',x.dataset.aba===el.dataset.aba));
  raiz.querySelectorAll(`[data-painel^="${gp}:"]`).forEach(x=>x.hidden=x.dataset.painel!==el.dataset.aba);
  if(gp.startsWith('tema')&&v!=='auto')d.dataset.tema=v}
}));
const ativo=()=>[...document.querySelectorAll('.dispositivo')].find(d=>!d.hidden);
document.querySelectorAll('[data-disp]').forEach(b=>b.onclick=()=>{document.querySelectorAll('.dispositivo').forEach(d=>d.hidden=!d.classList.contains(b.dataset.disp));document.querySelectorAll('[data-disp]').forEach(x=>x.classList.toggle('on',x===b))});
document.querySelectorAll('[data-tema-bt]').forEach(b=>b.onclick=()=>{document.querySelectorAll('.dispositivo').forEach(d=>d.dataset.tema=b.dataset.temaBt);document.querySelectorAll('[data-tema-bt]').forEach(x=>x.classList.toggle('on',x===b))});
document.querySelector('[data-dicas]').onclick=()=>dicas(ativo(),1500);
document.querySelector('[data-inicio]').onclick=()=>ir(ativo(),'leiloes','volta');
'''

html = f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>Leilões · protótipo clicável v6</title>
<style>{TOK}{CSS}{EXTRA}</style></head><body>
<div class="disp-area"><div class="ctrl disp"><button data-disp="fone" class="on">📱 Celular</button><button data-disp="web">🖥️ Computador</button></div>
<div class="fone dispositivo" data-tema="escuro">{telas}{folhas}</div>
<div class="web dispositivo" data-tema="escuro" hidden>{telasD}{folhasD}</div></div>
<div class="painel-lado"><h1>Protótipo clicável · v6</h1>
<p>Use como no Figma: clique nos botões, lotes, abas e na estrela do celular ao lado. <b>Clicar fora de um botão acende em azul tudo que é clicável.</b> Folhas sobem por cima, telas novas entram pela direita, voltar sai pela esquerda.</p>
<div class="ctrl"><button data-inicio>⟲ Começar de novo</button><button data-dicas>Mostrar áreas clicáveis</button><button data-tema-bt="escuro" class="on">Escuro</button><button data-tema-bt="claro">Claro</button></div>
<h2>Mapa do fluxo (clicar em → abre o quê → como)</h2><table>{fluxo}</table>
<p style="margin-top:14px">No computador é o mesmo fluxo: a lista fica fixa à direita e o detalhe abre no lugar dela, com “‹ Voltar aos lotes” (ver telas-v6.html).</p></div>
<script>{JS}</script></body></html>'''
(AQUI / 'prototipo-v6.html').write_text(html, encoding='utf-8')
print('ok')
