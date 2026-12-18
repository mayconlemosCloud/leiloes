# Gera design/telas-v3.html. Cada peça é uma função usada no celular e no computador (nada duplicado).
import pathlib

# ---------- peças ----------
def foto(h=150, txt='foto do lote', tag=''):
    t = f'<span class="tagfoto">{tag}</span>' if tag else ''
    return f'<div class="foto" style="height:{h}px">{t}<span>{txt}</span></div>'

def video(h=190):
    return (f'<div class="video" style="height:{h}px">▶ vídeo do leilão</div>'
            '<div class="lin mini"><span>atraso 6 s · “doze e oitocentos…”</span><a>Voltar ao vivo</a></div>')

def relatorio(estado):  # status único do relatório: o mesmo selo em toda tela
    m = {'pronto': ('ok', '✓ Relatório pronto'), 'gerando': ('and', '● Gerando · fotos 6/15'),
         'fila': ('and', '◷ Na fila · 2º'), 'nao': ('neu', 'Sem relatório')}
    c, t = m[estado]
    return f'<span class="st {c}">{t}</span>'

def faixa(marca=67):
    return f'''<div class="faixa">
 <div class="seg verde" style="width:76%"></div><div class="seg amar" style="width:12%"></div><div class="seg verm" style="width:12%"></div>
 <i style="left:{marca}%"></i></div>
<div class="rot mini"><span style="left:76%">14.420</span><span style="left:88%">16.800</span></div>
<div class="leg"><span><b class="pt verde"></b>sobra vendendo rápido</span><span><b class="pt amar"></b>só sem pressa</span><span><b class="pt verm"></b>não sobra</span></div>'''

def margem():
    return '''<div class="cx"><div class="lin"><span>Vendendo rápido (R$ 16.000)</span><b class="pos">sobra R$ 1.710</b></div>
<div class="lin"><span>Sem pressa (R$ 18.500)</span><b class="pos">sobra R$ 4.210</b></div>
<div class="mini">Sobra não desconta conserto nem documento. <a>Por quê?</a></div></div>'''

def lance(com_relatorio=True):
    topo = '<div class="lin"><b>Lote 28 · Honda PCX 160 2026</b><span>☆</span></div>'
    base = f'''{topo}<div class="lin mini"><span>lido do vídeo há 2 s · dou-lhe uma</span>{relatorio('pronto' if com_relatorio else 'nao')}</div>
<div class="lance">R$ 12.800</div>
<div class="lin"><span>Você pagaria</span><b>R$ 14.290 <a class="mini">ver conta</a></b></div>'''
    if com_relatorio:
        return base + faixa() + margem()
    return base + '''<div class="cx neutro"><b>Sem faixa de margem</b><div class="mini">A margem vem do relatório do lote. Sem ele, mostramos só os fatos.</div></div>
<div class="lin"><span>FIPE dez/26</span><b>R$ 22.000 <a class="mini">conferir ↗</a></b></div>'''

def fatos():
    return '''<div class="cx"><div class="lin"><span>FIPE dez/26 · versão PCX 160 DLX</span><b>22.000</b></div>
<div class="lin"><a>Conferir na FIPE ↗</a><a>Trocar versão</a></div></div>
<div class="risco">⚠ Sem teste e sem garantia · Documento de leilão <a>ver</a></div>'''

def conta():
    return '''<div class="cx"><b>Você pagaria R$ 14.290</b>
<div class="lin"><span>Lance</span><span>12.800</span></div>
<div class="lin"><span>+ 5% do leiloeiro</span><span>640</span></div>
<div class="lin"><span>+ taxa do pátio (edital)</span><span>850</span></div>
<div class="mini">Frete, documento, conserto e peças não entram.</div></div>
<div class="cx"><b>Preço de venda: de onde vem</b>
<div class="lin"><span>Vendendo rápido</span><b>R$ 16.000</b></div>
<div class="mini">mais barato entre 14 anúncios no RJ, 03/12</div>
<div class="lin"><span>Sem pressa</span><b>R$ 18.500</b></div>
<div class="mini">preço do meio dos mesmos anúncios</div>
<div class="mini">Inclui 3 anúncios de moto de leilão. É preço anunciado, não vendido. <a>Ver os 14 anúncios</a></div></div>
<div class="cx"><b>Os cortes da faixa</b>
<div class="mini">Até R$ 14.420 de lance ainda sobra vendendo rápido. Até R$ 16.800 só sobra sem pressa. Acima disso, não sobra.</div></div>'''

def cartao(n, carro, sub, tag, est, achado=''):
    a = f'<div class="mini achado">{achado}</div>' if achado else ''
    return f'''<div class="cartao">{foto(110, '', tag)}<div class="cc"><div class="lin"><b>{n} · {carro}</b><span>☆</span></div>
<div class="mini">{sub}</div>{a}<div>{relatorio(est)}</div></div></div>'''

def busca():
    return '''<div class="busca">🔍 radiador</div>
<div class="chips"><span class="chip on">Todos</span><span class="chip">★ Favoritos</span><span class="chip">Carros</span><span class="chip">Motos</span><span class="chip">Com relatório</span></div>
<div class="mini">3 lotes citam “radiador” na descrição, no edital ou no relatório</div>'''

def lista():
    return (cartao('117', 'Honda HR-V 2016', 'pequena monta · Campo Grande/RJ · lance inicial 30.000', 'Pequena monta', 'gerando',
                   'No relatório: “…suspeita no <mark>radiador</mark> pela foto 7…”')
          + cartao('64', 'VW Gol 2013', 'Campo Grande/RJ · lance inicial 9.000', 'Financeira', 'pronto',
                   'Na descrição: “…sem <mark>radiador</mark>…”')
          + cartao('90', 'Chevrolet Cobalt 2017', 'Campo Grande/RJ · lance inicial 19.000', 'Financeira', 'nao',
                   'No edital, pág. 3: “…<mark>radiador</mark>…”'))

def andamento():
    return '''<div class="cx"><div class="lin"><b>Relatório do lote</b>{}</div>
<div class="passo ok">✓ Ficha e edital lidos</div><div class="passo ag">● Olhando as fotos (6 de 15)</div>
<div class="passo">○ Buscando preços de venda</div><div class="passo">○ Montando o relatório</div>
<div class="mini">Pode sair da tela. Avisamos quando terminar.</div></div>'''.format(relatorio('gerando'))

def ficha():
    return f'''{foto(170, '15 fotos ›', 'Pequena monta')}
<div class="lin"><b>Lote 117 · Honda HR-V EX 2016</b><span>☆</span></div>
<div class="mini">82.000 km · Campo Grande/RJ · leilão 07/12 10h</div>
<div class="risco">⚠ Pequena monta: batida na frente <a>ver edital</a></div>
{andamento()}
<div class="cx"><b>Seções</b>
<div class="lin"><span>O que a IA viu nas fotos</span><span>›</span></div>
<div class="lin"><span>Margem de revenda</span><span>›</span></div>
<div class="lin"><span>FIPE e versão</span><a>conferir ↗</a></div>
<div class="lin"><span>Dados da ficha</span><a>ver no site ↗</a></div></div>
<div class="cx tracejado"><b>Apoio: conserto e peças ▸</b>
<div class="mini">Links do Mercado Livre. Fica fora do lance: quem decide o gasto é você.</div></div>
<div class="btn">Tirar dúvida sobre este lote</div>'''

def creditos():
    return '''<b>Relatórios do lote</b>
<div class="cx">✓ IA olha todas as fotos<br>✓ Margem vendendo rápido e sem pressa<br>✓ Riscos e o que ver na visita<br>✓ Peças como apoio, com link<br>✓ PDF<div><a>Ver um relatório de exemplo</a></div></div>
<div class="mini">Grátis sempre: ao vivo, lance, conta e FIPE.</div>
<div class="cx destaque"><div class="lin"><b>Seu saldo</b><b>2 relatórios</b></div></div>
<div class="cx"><div class="lin"><span>1 relatório</span><b>R$ ?</b></div></div>
<div class="cx"><div class="lin"><span>Pacote com 10</span><b>R$ ?</b></div></div>
<div class="btn p">Comprar com Pix</div>
<div class="mini">Compre antes do leilão: o relatório leva alguns minutos. Se falhar, o crédito volta. Estimativa automática, não é vistoria.</div>'''

def aviso_favorito():
    return '<div class="toast">★ Seu favorito <b>lote 52 · XRE 300</b> está chegando (faltam 3 lotes)</div>'

def leitura_ruim():
    return '''<div class="lin"><b>Lote ?</b></div><div class="cx neutro"><b>Sem leitura confiável há 25 s</b>
<div class="mini">Lance e faixa ficam escondidos até a leitura voltar. Confira no site do leiloeiro.</div></div>'''

# ---------- molduras ----------
def fone(titulo, corpo, aba, rodape=''):
    abas = ''.join(f'<span class="{"on" if x == aba else ""}">{x}</span>' for x in ('Ao vivo', 'Lotes', 'Meus lotes'))
    r = f'<div class="fixo">{rodape}</div>' if rodape else ''
    return f'<div class="col"><h3>{titulo}</h3><div class="fone"><div class="corpo">{corpo}</div>{r}<div class="abas">{abas}</div></div></div>'

def web(titulo, corpo, aba):
    abas = ''.join(f'<span class="{"on" if x == aba else ""}">{x}</span>' for x in ('Ao vivo', 'Lotes', 'Meus lotes'))
    return (f'<h3>{titulo}</h3><div class="web"><div class="topo"><div>{abas}</div>'
            f'<div class="mini">Freitas 07/12 ▾ &nbsp; 🔍 Buscar &nbsp; {relatorio("gerando")} &nbsp; saldo: 2 relatórios</div></div>'
            f'<div class="area">{corpo}</div></div>')

site = '<div class="btn p">Abrir no site do leiloeiro ↗</div>'
cel = ''.join([
    fone('1. Ao vivo, com relatório', video() + lance(True) + fatos(), 'Ao vivo', site),
    fone('2. Ao vivo, sem relatório', video() + lance(False) + '<div class="risco">⚠ Sem teste e sem garantia</div>', 'Ao vivo', site),
    fone('3. Por quê? (abre ao tocar num valor)', conta(), 'Ao vivo'),
    fone('4. Lotes e busca no texto', busca() + lista(), 'Lotes', '<div class="btn p">Gerar relatório dos ★ favoritos (usa 3)</div>'),
    fone('5. Ficha do lote', ficha(), 'Lotes'),
    fone('6. Relatórios e saldo', creditos(), 'Meus lotes'),
    fone('7. Avisos: favorito chegando e leitura ruim', aviso_favorito() + video(150) + leitura_ruim(), 'Ao vivo', site),
])
pc_vivo = (f'<div style="flex:1.6">{video(330)}{site}</div>'
           f'<div style="flex:1">{lance(True)}{fatos()}</div><div style="flex:1">{conta()}</div>')
pc_lotes = (f'<div style="flex:1.4">{busca()}<div class="grade3">{lista()}</div></div>'
            f'<div style="flex:1" class="lado">{ficha()}</div>')

css = '''*{box-sizing:border-box}body{font:14px/1.45 system-ui,"Segoe UI",sans-serif;background:#f3f4f6;color:#1f2933;margin:0;padding:24px;width:1270px}
h1{font-size:22px;margin:0 0 4px}h2{margin:30px 0 8px;font-size:18px}h3{font-size:13px;margin:12px 0 6px;color:#52606d}
.grade{display:flex;flex-wrap:wrap;gap:18px;align-items:flex-start}.col{width:390px}
.fone{background:#fff;border:7px solid #2b3440;border-radius:32px;overflow:hidden;display:flex;flex-direction:column;min-height:780px}
.corpo{padding:12px 14px;display:flex;flex-direction:column;gap:9px;flex:1}
.fixo{padding:8px 14px;border-top:1px solid #e4e7eb;background:#fff}
.abas{display:flex;border-top:1px solid #e4e7eb}.abas span,.topo span{flex:1;text-align:center;padding:11px 0;color:#7b8794}.on{color:#2f5fd0!important;font-weight:700}
.cx{border:1px solid #e4e7eb;border-radius:12px;padding:10px 12px;background:#fff;display:flex;flex-direction:column;gap:3px}
.neutro{background:#f5f7fa}.destaque{border-color:#2f5fd0}.tracejado{border-style:dashed}
.lin{display:flex;justify-content:space-between;gap:8px;align-items:center}.mini{color:#616e7c;font-size:12px}
.lance{font-size:34px;font-weight:800;font-variant-numeric:tabular-nums;letter-spacing:-.5px}
.faixa{display:flex;position:relative;height:14px;border-radius:7px;overflow:visible;margin-top:4px}.seg{height:14px}.faixa .seg:first-child{border-radius:7px 0 0 7px}.faixa .seg:nth-child(3){border-radius:0 7px 7px 0}
.faixa i{position:absolute;top:-6px;width:4px;height:26px;background:#1f2933;border-radius:2px;box-shadow:0 0 0 2px #fff}
.verde{background:#9fd8b0}.amar{background:#f6d58e}.verm{background:#f4b4ad}
.rot{position:relative;height:16px}.rot span{position:absolute;transform:translateX(-50%)}.leg{display:flex;gap:10px;flex-wrap:wrap;font-size:12px;color:#52606d}.pt{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:4px}
.pos{color:#1e6b3a}
.st{font-size:12px;font-weight:600;border-radius:20px;padding:2px 9px;white-space:nowrap}.ok{background:#e6f4ea;color:#1e6b3a}.and{background:#e8effc;color:#2f5fd0}.neu{background:#eef0f3;color:#52606d}
.risco{background:#fdf0d5;color:#7a4a00;border-radius:10px;padding:7px 10px;font-size:13px}
.btn{border:1.5px solid #2f5fd0;color:#2f5fd0;border-radius:12px;padding:11px;text-align:center;font-weight:600}.p{background:#2f5fd0;color:#fff}
a{color:#2f5fd0;font-weight:600}
.video{background:#1f2933;color:#9aa5b1;border-radius:12px;display:flex;align-items:center;justify-content:center}
.foto{background:linear-gradient(135deg,#d9dee4,#eef1f4);border-radius:12px;position:relative;display:flex;align-items:flex-end;justify-content:flex-end;padding:8px;color:#52606d;font-size:12px}
.tagfoto{position:absolute;top:8px;left:8px;background:#fff;border-radius:20px;padding:2px 9px;font-size:11px;font-weight:600;color:#52606d}
.cartao{border:1px solid #e4e7eb;border-radius:14px;overflow:hidden;background:#fff}.cartao .foto{border-radius:0}.cc{padding:9px 12px;display:flex;flex-direction:column;gap:4px}
.achado{background:#fafbfc;border-left:3px solid #f6d58e;padding:3px 7px}mark{background:#fbe7a6;padding:0 2px}
.busca{border:1px solid #cbd2d9;border-radius:12px;padding:10px 12px}.chips{display:flex;gap:6px;flex-wrap:wrap}.chip{border:1px solid #cbd2d9;border-radius:20px;padding:4px 11px;font-size:12px}.chip.on{background:#1f2933;color:#fff;border-color:#1f2933}
.passo{font-size:13px;color:#9aa5b1}.passo.ok{color:#1e6b3a;background:none}.passo.ag{color:#2f5fd0;font-weight:600}
.toast{background:#1f2933;color:#fff;border-radius:12px;padding:10px 12px;font-size:13px}
.web{background:#fff;border:1px solid #cbd2d9;border-radius:14px;overflow:hidden}.topo{display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #e4e7eb;padding:0 16px}.topo>div:first-child{display:flex;width:360px}
.area{display:flex;gap:16px;padding:16px;align-items:flex-start}.area>div{display:flex;flex-direction:column;gap:9px}
.grade3{display:grid;grid-template-columns:1fr 1fr;gap:12px}.lado{border-left:1px solid #e4e7eb;padding-left:16px}
.notas{background:#fff;border-radius:12px;padding:14px 20px;margin-top:24px}.notas li{margin:3px 0}'''

html = f'''<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Telas v3</title><style>{css}</style></head><body>
<h1>Telas v3 · rascunho</h1><div class="mini">Só desenho. Lotes, preços e anúncios são exemplos. Fotos são espaços reservados.</div>
<h2>Celular</h2><div class="grade">{cel}</div>
<h2>Computador</h2>
{web('A. Ao vivo: vídeo, lance e a conta aberta lado a lado', pc_vivo, 'Ao vivo')}
{web('B. Lotes em grade, com a mesma ficha ao lado', pc_lotes, 'Lotes')}
<div class="notas"><b>Regras deste desenho</b><ul>
<li>A faixa é de <b>margem de revenda</b>: cada corte é o lance em que a sobra zera. Sem relatório, não há faixa nem cor.</li>
<li>O app não diz “dê lance”: mostra o que você pagaria e quanto sobraria.</li>
<li>Todo número abre o “Por quê?”, com conta, fonte, data e link.</li>
<li>Conserto e peças ficam em “Apoio”, fora da conta.</li>
<li>O selo do relatório (sem relatório, na fila, gerando, pronto) é uma peça só, igual em todas as telas.</li>
<li>Sem “a seguir”: no lugar, aviso quando um favorito está chegando.</li>
<li>Leitura duvidosa esconde lance e faixa.</li>
<li>Cores suaves: tom forte só no marcador da faixa e no botão principal.</li></ul></div>
</body></html>'''
pathlib.Path(__file__).with_name('telas-v3.html').write_text(html, encoding='utf-8')
print('ok')
