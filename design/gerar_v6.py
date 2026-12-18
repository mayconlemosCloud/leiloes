# Gera design/telas-v6.html: a aba Leilão única (ao vivo + lotes + detalhe), celular e computador.
# Tokens = os mesmos do sistema novo (frontend/src/lib/estilo/tokens.css): tom B, claro e escuro.
import pathlib
AQUI = pathlib.Path(__file__).parent
TOK = (AQUI.parent / '.claude/worktrees/sistema-novo/sistema/frontend/src/lib/estilo/tokens.css').read_text(encoding='utf-8')

def eti(t, tom='neutra', ponto=True):
    return f'<span class="eti {tom}">{"<i></i>" if ponto else ""}{t}</span>'

def faixa(marca=72, ot='35.355', mx='50.507'):
    return f'''<div class="fx"><span class="g" style="width:55%"></span><span class="a" style="width:24%"></span><span class="r"></span><b style="left:{marca}%"></b></div>
<div class="fxr"><span>ótimo até {ot}</span><span>máximo {mx}</span></div>'''

def video(h=196):
    return f'''<div class="video" style="height:{h}px;background-image:linear-gradient(180deg,rgba(5,10,30,.5),rgba(5,10,30,0) 40%),url(img/l28_1.jpg)">
<div class="vtopo">{eti('Ao vivo','vivo')}<span class="chip">placar 3 s à frente</span></div></div>'''

def placar(detalhe=True):
    return f'''<div class="placar">
<div class="lin"><span class="rot cl">Lote 63 · lido há 2 s</span><span class="estr">★</span></div>
<div class="tit">Hyundai HB20 10M Comfort · 2024</div>
<div class="lin fim"><div class="lance">R$ 47.500</div><div class="dir"><span class="rot cl">Você pagaria</span><b class="pg">R$ 52.405</b></div></div>
{faixa()}
<div class="lin fim2">{eti('Dentro do máximo','aviso')}<span class="fase">DOU-LHE UMA</span>{'<span class="bt-det">Detalhes ›</span>' if detalhe else ''}</div>
</div>'''

def linha(n, t, s, fim='', foto=None, fav=False, on=False):
    th = f'<span class="th" style="background-image:url(img/{foto})"></span>' if foto else '<span class="th sem"></span>'
    return f'<div class="li{" on" if on else ""}"><span class="num">{n}</span>{th}<span class="meio"><b>{t}{" <em>★</em>" if fav else ""}</b><small>{s}</small></span>{fim}</div>'

PROX = (linha(64, 'VW Gol Track 2016', 'inicial 18.000 · FIPE 44.468 · máx 21.900', eti('Pronto','ok',False), 'l30_1.jpg' if (AQUI/'img/l30_1.jpg').exists() else None)
        + linha(65, 'Fiat Uno Vivace 2015', 'inicial 12.000 · FIPE 27.154 · máx 14.300', '<span class="seta">›</span>')
        + linha(66, 'Shineray SHI 175S 2026', 'inicial 7.000 · FIPE 14.696', eti('Gerando 7/15','marca',False), 'l32_1.jpg', True)
        + linha(67, 'Renault Duster 2014', 'inicial 18.000 · FIPE 47.526 · máx 24.100', '<span class="seta">›</span>'))

def abas(itens, ativa):
    return '<div class="seg">' + ''.join(f'<span class="{"on" if i == ativa else ""}">{i}</span>' for i in itens) + '</div>'

def topo(nome='Freitas 04/12 · Financeiras'):
    return f'<div class="topo"><span class="volta">‹ Leilões</span><span class="ttl">{nome}</span><span class="ic">⌕</span></div>'

def barra(txt='Abrir lote 63 no site ↗'):
    return f'<div class="barra"><span class="cta">{txt}</span></div><div class="nav"><span class="on">☰<small>Leilões</small></span><span>◯<small>Minha conta</small></span></div>'

lista = f'''<div class="lista">{abas(['Próximos','Favoritos · 3','Todos · 240'],'Próximos')}
<div class="busca">⌕ <span>Ir para o lote: número, carro ou palavra</span></div>{PROX}
<div class="pass">62 lotes já passaram · <u>ver resultados</u></div></div>'''

t1 = topo() + video() + placar() + lista + barra()

folha_rel = f'''<div class="veu"></div><div class="folha">
<div class="alca"></div>
<div class="fcab"><span class="th g" style="background-image:url(img/l28_2.jpg)"></span><div><span class="rot">Lote 63 · passando agora</span><b class="h2">Hyundai HB20 10M Comfort 2024</b></div><span class="x">✕</span></div>
{abas(['Resumo','Relatório','Fotos','Conta','Edital'],'Relatório')}
<div class="ia"><div class="lin"><b>✦ Relatório do lote</b>{eti('Gerando','marca')}</div>
<div class="ps ok">✓ Ficha e edital lidos</div><div class="ps ag"><i class="spin"></i>Olhando a foto 7 de 15</div>
<div class="agora">Agora: para-choque dianteiro riscado, farol direito ok. Conferindo o capô.</div>
<div class="ps">○ Preço de revenda</div><div class="ps">○ Montando o relatório</div>
<div class="prog"><i style="width:46%"></i></div><small class="mu">Pode fechar: a gente avisa quando terminar. Se falhar, o crédito volta.</small></div>
<div class="sem"><b>Sem relatório ainda?</b><small>1 crédito · 2 a 6 min · você tem 2</small><span class="cta2">Pedir relatório</span></div>
</div>'''
t2 = topo() + video(150) + placar(False) + folha_rel

t3 = topo() + f'''<div class="corpo">
<div class="busca ativa">⌕ <b>117</b><span class="lp">✕</span></div>
<div class="nota">Achou pelo número do lote. Também acha por carro ("hrv 2016") ou palavra da ficha ("radiador").</div>
{linha(117,'Honda HR-V EX CVT 2016','inicial 33.000 · FIPE 80.770 · máx 41.200',eti('Relatório pronto','ok',False),'l117_1.jpg',True,True)}
{abas(['Próximos','Favoritos · 3','Todos · 240'],'Favoritos · 3')}
<div class="favs">
<div class="fav"><span class="ft" style="background-image:url(img/l117_1.jpg)"></span><b>117 · HR-V 2016</b><small>em ~54 lotes</small>{eti('Relatório pronto','ok')}</div>
<div class="fav"><span class="ft" style="background-image:url(img/l32_1.jpg)"></span><b>66 · Shineray 175</b><small>em 3 lotes</small>{eti('Gerando 7/15','marca')}</div>
<div class="fav"><span class="ft" style="background-image:url(img/l121_1.jpg)"></span><b>121 · Tiggo 5X</b><small>em ~58 lotes</small>{eti('Sem relatório')}</div></div>
<div class="nota">Favorito: toque na ★ do placar, da lista ou do detalhe. Avisamos 3 lotes antes de ele entrar.</div>
</div>''' + barra('Voltar ao lote 63 ao vivo')

hub = f'''<div class="topo"><span class="ttl">Leilões</span><span class="ic">⌕</span></div><div class="corpo">
<span class="rot">Ao vivo agora</span>
<div class="vivo-c"><span class="th g" style="background-image:url(img/l28_1.jpg)"></span><div class="meio"><span>{eti('Ao vivo','vivo')}</span><b>Freitas 04/12 · Financeiras</b><small>lote 63 · lance R$ 47.500</small></div><span class="cta2">Assistir</span></div>
<span class="rot">Próximos</span>
<div class="li"><span class="meio"><b>Freitas 08/12 · Bradesco</b><small>seg 08/12 · 10h · 312 lotes · 2 favoritos</small></span><span class="seta">›</span></div>
<div class="li"><span class="meio"><b>VIP · Financeiras</b><small>qua 10/12 · 14h · 226 lotes</small></span><span class="seta">›</span></div>
<span class="rot">Já passaram (gravação)</span>
<div class="li"><span class="meio"><b>Sodré 03/12 · Bancos</b><small>337 lotes · ver como foi</small></span><span class="seta">›</span></div>
<div class="nota">Tela inicial. Sempre a um toque pela aba <b>Leilões</b> embaixo, ou pelo <b>‹ Leilões</b> no topo de qualquer leilão.</div>
</div>''' + barra('Assistir o leilão ao vivo')
t4 = hub

def fone(tit, sub, corpo, tema='escuro'):
    return f'<div class="col"><h3>{tit}</h3><p class="sub">{sub}</p><div class="fone" data-tema="{tema}">{corpo}</div></div>'

web = lambda tema, direita: f'''<div class="web" data-tema="{tema}"><aside class="trilho"><span class="on">☰<small>Leilões</small></span><span>◯<small>Conta</small></span></aside>
<div class="wesq"><div class="topo w">{'<span class="volta">‹ Leilões</span><span class="ttl">Freitas 04/12 · Financeiras</span>'}<span class="mu">sex 04/12 · 240 lotes</span></div>{video(330)}{placar()}<span class="cta">Abrir lote 63 no site ↗</span></div>
<div class="wdir">{direita}</div></div>'''
dir_lista = f'''<div class="busca">⌕ <span>Ir para o lote: número, carro ou palavra</span></div>{abas(['Próximos','Favoritos · 3','Todos · 240'],'Próximos')}{PROX}{linha(68,'Chevrolet Onix 2019','inicial 22.000 · FIPE 58.000 · máx 29.800','<span class="seta">›</span>')}<div class="pass">62 lotes já passaram · <u>ver resultados</u></div>'''
dir_det = f'''<span class="voltar">‹ Voltar aos lotes</span><div class="fotos"><span style="background-image:url(img/l117_1.jpg)"></span><span style="background-image:url(img/l117_2.jpg)"></span><span style="background-image:url(img/l117_3.jpg)"></span></div>
<span class="rot">Lote 117 · em ~54 lotes</span><b class="h2">Honda HR-V EX CVT 2016 <em>★</em></b>{abas(['Resumo','Relatório','Fotos','Conta','Edital'],'Resumo')}
<div class="tiles"><div><span class="rot">FIPE</span><b>R$ 80.770</b></div><div><span class="rot">Lance inicial</span><b>R$ 33.000</b><small>pagaria R$ 37.000</small></div><div><span class="rot">Ótimo até</span><b>R$ 35.000</b></div><div><span class="rot">Máximo</span><b>R$ 41.200</b></div></div>
<div class="nota">Pequena monta na frente. Pátio Santo André/SP. Documento normal.</div>
<div class="sem"><b>{eti('Relatório pronto','ok')}</b><small>O que a IA viu nas 15 fotos e o preço de revenda</small><span class="cta2">Abrir relatório</span></div>'''

CSS = '''
*{box-sizing:border-box;margin:0}body{font-family:'Plus Jakarta Sans',system-ui,sans-serif;background:#0c0b10;color:#eee;padding:32px}
h1{font-size:26px;margin-bottom:6px}h2{font-size:18px;margin:34px 0 14px;color:#cfc9ea}.intro{color:#aaa;max-width:900px;line-height:1.5}
.grade{display:flex;gap:28px;flex-wrap:wrap}.col h3{font-size:14px;color:#fff}.sub{font-size:12px;color:#9a94b5;max-width:360px;margin:4px 0 10px;min-height:32px}
.fone{width:360px;height:760px;border-radius:34px;overflow:hidden;position:relative;background:var(--fundo);color:var(--tx);border:8px solid #000;display:flex;flex-direction:column}
.fone,.web{font-size:13px}
.topo{display:flex;justify-content:space-between;align-items:center;padding:12px 14px;background:var(--sup);border-bottom:1px solid var(--ln)}
.ttl{font-weight:800;font-size:14.5px;flex:1;text-align:center}.volta{color:var(--marca-t);font-weight:800}.topo.w .ttl{text-align:left;margin-left:14px}.trilho span{display:flex;flex-direction:column;align-items:center}.trilho small{font-size:10px;font-weight:700}.vivo-c{display:flex;gap:10px;align-items:center;background:var(--sup);border:2px solid var(--vivo);border-radius:14px;padding:10px}.ttl i{font-style:normal;color:var(--marca)}.ic{font-size:18px;color:var(--tx2)}
.video{background-size:cover;background-position:center;position:relative;flex:none}.vtopo{position:absolute;top:10px;left:10px;right:10px;display:flex;justify-content:space-between}
.chip{background:rgba(20,18,28,.65);color:#fff;font-size:11px;font-weight:700;border-radius:99px;padding:3px 9px}
.placar{background:var(--placar);color:var(--placar-tx);padding:12px 14px;flex:none}.lin{display:flex;justify-content:space-between;align-items:center;gap:8px}
.rot{font-size:10.5px;font-weight:700;letter-spacing:.07em;text-transform:uppercase;color:var(--tx2)}.rot.cl{color:var(--placar-mu)}
.tit{font-weight:700;font-size:14px;margin:2px 0}.lance{font-size:34px;font-weight:800;letter-spacing:-1px}.dir{text-align:right;display:flex;flex-direction:column}.pg{font-size:17px}
.fim{align-items:flex-end}.fim2{margin-top:8px}.fase{font-size:10.5px;font-weight:700;color:var(--placar-mu);letter-spacing:.06em}
.bt-det{background:#fff;color:#18161f;font-weight:800;font-size:12px;border-radius:99px;padding:6px 12px}.estr{color:var(--av);font-size:18px}
.fx{position:relative;height:8px;border-radius:9px;display:flex;overflow:visible;margin-top:8px}.fx span{height:8px}.fx .g{background:var(--ok);border-radius:9px 0 0 9px}.fx .a{background:var(--av)}.fx .r{flex:1;background:var(--rv);border-radius:0 9px 9px 0}
.fx b{position:absolute;top:-4px;width:16px;height:16px;border-radius:50%;background:#fff;border:3px solid #18161f;transform:translateX(-50%)}
.fxr{display:flex;justify-content:space-between;font-size:10.5px;color:var(--placar-mu);margin-top:4px}
.eti{display:inline-flex;align-items:center;gap:5px;font-size:11px;font-weight:700;border-radius:99px;padding:3px 9px;background:var(--sup-alta);color:var(--tx-eti);white-space:nowrap}.eti i{width:6px;height:6px;border-radius:50%;background:currentColor}
.eti.vivo{background:var(--vivo);color:#fff}.eti.ok{background:var(--ok-s);color:var(--ok-t)}.eti.aviso{background:var(--av-s);color:var(--av-t)}.eti.marca{background:var(--marca-s);color:var(--marca-t)}
.lista,.corpo{flex:1;overflow:hidden;padding:10px 12px;display:flex;flex-direction:column;gap:8px}
.seg{display:flex;background:var(--sup-alta);border-radius:12px;padding:3px;gap:2px}.seg span{flex:1;text-align:center;font-weight:700;font-size:11.5px;padding:7px 4px;border-radius:9px;color:var(--tx2);white-space:nowrap}.seg .on{background:var(--sup);color:var(--tx);box-shadow:0 1px 3px rgba(0,0,0,.25)}
.busca{display:flex;gap:8px;align-items:center;background:var(--sup);border:1px solid var(--ln);border-radius:12px;padding:9px 12px;color:var(--tx2)}.busca.ativa{border:2px solid var(--marca);color:var(--tx)}.lp{margin-left:auto}
.li{display:flex;align-items:center;gap:10px;padding:8px 4px;border-bottom:1px solid var(--ln)}.li.on{background:var(--marca-s);border-radius:12px;border:0;padding:8px}
.num{width:28px;font-weight:800;color:var(--tx3);text-align:center;font-size:14px}.th{width:52px;height:40px;border-radius:9px;background-size:cover;background-position:center;flex:none;background-color:var(--semfoto)}.th.g{width:56px;height:56px}
.meio{flex:1;display:flex;flex-direction:column;min-width:0}.meio b{font-size:13px}.meio small{color:var(--tx2);font-size:11.5px}em{color:var(--av);font-style:normal}.seta{color:var(--tx3);font-size:20px}
.pass{text-align:center;color:var(--tx2);font-size:12px;padding:6px}
.barra{padding:8px 12px;background:var(--sup);border-top:1px solid var(--ln)}.cta{display:block;text-align:center;background:var(--marca);color:#fff;font-weight:800;border-radius:99px;padding:12px}
.nav{display:flex;justify-content:space-around;padding:6px 0 12px;background:var(--sup);color:var(--tx3);font-size:18px}.nav span{display:flex;flex-direction:column;align-items:center}.nav small{font-size:10.5px;font-weight:700}.nav .on{color:var(--marca-t)}
.veu{position:absolute;inset:0;background:rgba(0,0,0,.45)}.folha{position:absolute;left:0;right:0;bottom:0;top:250px;background:var(--sup);border-radius:22px 22px 0 0;padding:8px 14px;display:flex;flex-direction:column;gap:10px;overflow:hidden}
.alca{width:40px;height:4px;border-radius:4px;background:var(--ln2,#555);align-self:center}.fcab{display:flex;gap:10px;align-items:center}.fcab div{flex:1}.x{color:var(--tx2)}.h2{font-size:16px;font-weight:800;display:block}
.ia{background:var(--sup-alta);border-radius:14px;padding:12px;display:flex;flex-direction:column;gap:6px}.ps{font-size:12.5px;color:var(--tx2)}.ps.ok{color:var(--ok-t)}.ps.ag{color:var(--tx);font-weight:700;display:flex;gap:6px;align-items:center}
.spin{width:12px;height:12px;border-radius:50%;border:2px solid var(--marca);border-top-color:transparent;display:inline-block}.agora{background:var(--marca-s);color:var(--marca-t);font-size:12px;border-radius:9px;padding:7px 9px}
.prog{height:6px;background:var(--ln);border-radius:6px}.prog i{display:block;height:6px;background:var(--marca);border-radius:6px}.mu{color:var(--tx2);font-size:11.5px}
.sem{display:flex;flex-direction:column;gap:4px;border:1px dashed var(--ln2,#555);border-radius:14px;padding:12px}.sem small{color:var(--tx2)}.cta2{align-self:flex-start;background:var(--marca-s);color:var(--marca-t);font-weight:800;border-radius:99px;padding:8px 14px;margin-top:4px}.cta2.linha{align-self:stretch;text-align:center}
.nota{font-size:11.5px;color:var(--tx2);line-height:1.4}
.favs{display:flex;gap:8px;overflow:hidden}.fav{flex:0 0 140px;background:var(--sup);border:1px solid var(--ln);border-radius:14px;padding:8px;display:flex;flex-direction:column;gap:4px}.fav small{color:var(--tx2)}.ft{height:70px;border-radius:10px;background-size:cover;background-position:center}
.web{width:1240px;height:720px;border-radius:16px;overflow:hidden;display:flex;background:var(--fundo);color:var(--tx);border:1px solid #333;margin-bottom:28px}
.trilho{width:64px;background:var(--sup);border-right:1px solid var(--ln);display:flex;flex-direction:column;align-items:center;gap:18px;padding-top:18px;font-size:20px;color:var(--tx3)}.trilho .on{color:var(--marca-t)}
.wesq{flex:1.6;display:flex;flex-direction:column;gap:10px;padding:14px}.wesq .placar,.wesq .video{border-radius:16px}.topo.w{background:none;border:0;padding:0}
.wdir{flex:1;background:var(--sup);border-left:1px solid var(--ln);padding:14px;display:flex;flex-direction:column;gap:9px;overflow:hidden}
.voltar{color:var(--marca-t);font-weight:700}.fotos{display:grid;grid-template-columns:2fr 1fr;grid-template-rows:80px 80px;gap:6px}.fotos span{background-size:cover;background-position:center;border-radius:10px}.fotos span:first-child{grid-row:span 2}
.tiles{display:grid;grid-template-columns:1fr 1fr;gap:8px}.tiles div{background:var(--sup-alta);border-radius:12px;padding:9px 10px;display:flex;flex-direction:column}.tiles b{font-size:16px}.tiles small{color:var(--tx2)}
'''

html = f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>Leilões · telas v6 (aba Leilão única)</title>
<style>{TOK}{CSS}</style></head><body>
<h1>Telas v6 · aba Leilão única</h1>
<p class="intro">Ao vivo e Leilão viram uma tela só. Vídeo e placar sempre à vista; o resto sob demanda: <b>Detalhes</b> abre uma folha por cima (o vídeo segue tocando), a lista tem <b>Próximos · Favoritos · Todos</b> e a busca vai direto a um lote. O botão do site fica fixo embaixo. Mesmo tom B, claro e escuro.</p>
<h2>Celular</h2><div class="grade">
{fone('1 · Leilão ao vivo', 'Vídeo fixo, placar compacto com Detalhes, lista dos próximos e o site sempre à mão.', t1)}
{fone('2 · Detalhes do lote · Relatório', 'Folha por cima do placar: Resumo, Relatório, Fotos, Conta, Edital. Pedir relatório fica aqui.', t2)}
{fone('3 · Ir para um lote e Favoritos', 'Digita 117 e cai no lote. Favoritos com quando entram e situação do relatório.', t3, 'claro')}
{fone('4 · Leilões (trocar de leilão)', 'Aba fixa embaixo + ‹ Leilões no topo: sempre visível, nada escondido em menu.', t4)}
</div>
<h2>Computador</h2>
{web('escuro', dir_lista)}
{web('claro', dir_det)}
</body></html>'''
(AQUI / 'telas-v6.html').write_text(html, encoding='utf-8')
print('ok')
