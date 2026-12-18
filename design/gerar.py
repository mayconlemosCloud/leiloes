# Gera design/telas-v2.html. Cada bloco existe uma vez e é reusado no celular e na web.
import pathlib

def selo(f):  # selo único de preço
    n={'o':'ÓTIMO','b':'BOM','a':'APERTADO','u':'ULTRAPASSOU','s':'SEM ANÁLISE'}[f]
    return f'<span class="selo {f}">{n}</span>'
risco=lambda t:f'<span class="risco">⚠ {t}</span>'
def regua(pos=True):
    m='<i class="marca" style="left:62%"></i>' if pos else ''
    return f'''<div class="regua"><span class="o" style="width:43%">Ótimo<small>até 12.100</small></span><span class="b" style="width:22%">Bom<small>13.420</small></span><span class="a" style="width:22%">Apert.<small>15.950</small></span><span class="u" style="width:13%">Passou</span>{m}</div>'''
agora=f'''<div><b>Lote 28 · PCX 160 2026</b> ☆</div>
<div class="m">LANCE ATUAL · lido do vídeo há 2 s · Dou-lhe uma</div>
<div class="valor">R$ 12.800 {selo('b')}</div>
{regua()}
<div class="m">Faltam R$ 620 para APERTADO</div>
<div>{risco('Sem teste e sem garantia')} <a>ver documento</a></div>
<div class="cx"><div class="l"><span>Se arrematar agora, paga</span><b>R$ 14.290</b></div>
<div class="m">12.800 lance + 640 (5% leiloeiro) + 850 taxa</div>
<div class="l"><span>FIPE dez/26</span><b>R$ 22.000</b></div>
<div class="l"><a>Conferir FIPE ↗</a><a>Trocar versão</a></div>
<div class="btn">Ver a conta</div></div>'''
porque='''<div class="cx"><b>Seu limite: R$ 15.950</b>
<div class="l"><span>FIPE (versão, código, mês)</span><b>22.000</b></div>
<div class="l"><span>− desconto por ser de leilão 20%</span><b>4.400</b></div>
<div class="l"><span>− taxa do pátio</span><b>850</b></div>
<div class="l"><span>÷ 1,05 (comissão)</span><b>15.950</b></div>
<div class="m">Frete, documento, conserto e peças não entram.</div></div>
'''
def andamento(): return '''<div class="cx"><b>Relatório do lote · gerando</b> <span class="m">1 min 12 s</span>
<div class="passo ok">✔ Pagamento confirmado</div><div class="passo ok">✔ Ficha e documento lidos</div>
<div class="passo ag">● Olhando as fotos (6 de 15)</div><div class="passo">○ Conferindo preços de mercado</div><div class="passo">○ Montando o relatório</div>
<div class="m">Pode sair da tela. Avisamos quando ficar pronto.</div></div>'''
ficha=f'''<b>Honda HR-V EX 2016</b><div>{selo('a')} {risco('Pequena monta · frente')}</div>
<div class="m">Preço e estado do veículo são avisos separados.</div>
<div class="cx"><div class="l"><span>Limite · FIPE · total</span><a>Por quê? ›</a></div><div class="l"><span>Dados da ficha (km, documento, pátio)</span><a>Conferir no site ↗</a></div><div class="l"><span>Preços de mercado (data, quantidade)</span><a>ver anúncios ›</a></div><div class="l"><span>Fotos</span><a>15 ›</a></div></div>
{andamento()}
<div class="cx apoio"><b>Apoio: conserto e peças ▸</b><div class="m">Fica fora do lance. Quem decide o gasto é você.</div></div>
<div class="btn">Ver andamento</div>'''
busca='''<div class="cx">🔍 radiador</div>
<div><span class="chip">★ Favoritos</span> <span class="chip">Faixa</span> <span class="chip">Tipo</span> <span class="chip">Situação</span></div>'''
def item(n,s,sub,st): return f'<div class="cx"><div class="l"><b>{n}</b>{selo(s)}</div><div class="m">{sub}</div><div class="st">{st}</div></div>'
lista=busca+item('117 · HR-V ☆','a','No relatório: “…suspeita no <mark>radiador</mark>, conferir…”','Relatório: gerando, fotos 6/15')+item('64 · Gol 2013','o','Na descrição: “…sem <mark>radiador</mark>…”','Relatório: pronto')+item('90 · Cobalt','s','No PDF do edital, pág. 3: “…<mark>radiador</mark>…”','Relatório: não pedido')+'<div class="btn p">Gerar relatórios (2 marcados)</div><div class="m">1 já está pronto ou na fila e não é cobrado de novo.</div>'
pagar='''<b>Relatório do lote · 28 PCX</b><div class="cx">Fotos analisadas<br>Defeitos e o que olhar na visita<br>Preços de mercado com fonte<br>Peças como apoio<br>PDF<div><a>Ver um exemplo</a></div></div>
<div class="m">Grátis: ao vivo, faixas, limite, FIPE e a conta.</div>
<div class="cx"><div class="l"><b>1 relatório</b><b>R$ ?</b></div></div><div class="cx"><div class="l"><b>Pacote</b><b>R$ ?</b></div></div>
<div class="btn p">Pagar com Pix</div><div class="m">Falhou, o crédito volta. Estimativa automática: não é vistoria.</div>'''
def fone(t,c,aba): 
    a=''.join(f'<span class="{"on" if x==aba else ""}">{x}</span>' for x in ('Ao vivo','Lotes','Meus lotes'))
    return f'<div class="col"><h3>{t}</h3><div class="fone"><div class="corpo">{c}</div><div class="abas">{a}</div></div></div>'
def web(t,c,aba):
    a=''.join(f'<span class="{"on" if x==aba else ""}">{x}</span>' for x in ('Ao vivo','Lotes','Comparar','Relatórios'))
    return f'<h3>{t}</h3><div class="web"><div class="topo"><div>{a}</div><div>Freitas 07/12 ▾ &nbsp; 🔍 Buscar &nbsp; <b>IA: 1 gerando, 2 na fila ▾</b></div></div><div class="area">{c}</div></div>'
video='<div class="video">▶ VÍDEO DO LEILÃO</div><div class="l"><span class="m">atraso 6 s · “doze e oitocentos…”</span><a>Voltar ao vivo</a></div>'
vivo=f'<div style="flex:1.5">{video}<div class="btn">Abrir no site do leiloeiro ↗</div></div><div style="flex:1">{agora}</div><div style="flex:1">{porque}</div>'
def tr(*c): return '<tr>'+''.join(f'<td>{x}</td>' for x in c)+'</tr>'
tabela='<div style="flex:2.2">'+busca+'<table><tr><th></th><th>Lote</th><th>Preço</th><th>Risco</th><th>Lance</th><th>Limite</th><th>FIPE</th><th>Relatório</th></tr>'+tr('☑','28 PCX ☆',selo('b'),'sem teste','12.800','15.950','22.000','<a>Gerar</a>')+tr('☑','117 HR-V ☆',selo('a'),risco('pequena monta'),'…','…','…','gerando 6/15')+tr('☐','64 Gol',selo('o'),'—','…','…','…','pronto ›')+tr('☐','90 Cobalt',selo('s'),'—','…','—','—','não pedido')+'</table><div class="btn" style="width:260px">Comparar 2 lotes</div></div><div style="flex:1" class="lado">'+ficha+'</div>'
comparar='<table><tr><th></th><th>28 PCX 160</th><th>22 ADV 150</th></tr>'+tr('Preço agora',selo('b'),selo('o'))+tr('Risco','sem teste','sem teste')+tr('Lance / limite','12.800 / 15.950','… / …')+tr('Total se arrematar','14.290','…')+tr('FIPE','22.000 <a>conferir</a>','… <a>conferir</a>')+tr('Defeitos e documento','…','…')+'</table>'
css='''*{box-sizing:border-box}body{font:14px/1.4 system-ui,Segoe UI,sans-serif;background:#e8ebef;color:#111;margin:0;padding:20px;width:1180px}
h2{margin:26px 0 10px}h3{font-size:14px;margin:10px 0 6px}.grade{display:flex;gap:18px;align-items:flex-start;flex-wrap:wrap}.col{width:372px}
.fone{background:#fff;border:7px solid #1d232b;border-radius:30px;overflow:hidden}.corpo{padding:12px;display:flex;flex-direction:column;gap:8px;min-height:600px}
.abas{display:flex;border-top:1px solid #ddd}.abas span{flex:1;text-align:center;padding:10px;color:#667}.on{color:#1456d9!important;font-weight:700}
.cx{border:1px solid #d9dee5;border-radius:10px;padding:9px 11px;background:#fff}.l{display:flex;justify-content:space-between;gap:8px;align-items:center}.m{color:#667;font-size:12px}
.valor{font-size:30px;font-weight:800}.selo{font:700 11px system-ui;border-radius:5px;padding:3px 7px;color:#fff;vertical-align:middle}
.o{background:#0b6b32}.b{background:#4c8c2b}.a{background:#a35f00}.u{background:#b42318}.s{background:#7b8490}
.risco{color:#8a3b00;font-weight:600;font-size:12px}.regua{display:flex;position:relative;margin:6px 0}.regua span{color:#fff;font-size:11px;font-weight:700;text-align:center;padding:4px 0;height:38px}.regua small{display:block;font-weight:400}.marca{position:absolute;top:-6px;height:50px;width:4px;background:#000;border:1px solid #fff}
.btn{border:2px solid #1456d9;color:#1456d9;border-radius:10px;padding:10px;text-align:center;font-weight:600;margin-top:6px}.p{background:#1456d9;color:#fff}a{color:#1456d9;font-weight:600}
.chip{border:1px solid #cfd5dd;border-radius:16px;padding:3px 10px;font-size:12px}.st{font-size:12px;font-weight:600;margin-top:3px}.passo{color:#778;font-size:13px}.ok{color:#0b6b32}.ag{color:#1456d9;font-weight:700}.apoio{border-style:dashed}
.web{background:#fff;border:2px solid #1d232b;border-radius:10px}.topo{display:flex;justify-content:space-between;border-bottom:1px solid #ddd;padding:10px 14px}.topo span{margin-right:18px;color:#667}.area{display:flex;gap:14px;padding:14px;align-items:flex-start}.area>div{display:flex;flex-direction:column;gap:8px}
.fone .video{height:196px}.video{background:#222;color:#aaa;height:270px;display:flex;align-items:center;justify-content:center;border-radius:8px}table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #e3e6ea;padding:9px 6px;text-align:left}mark{background:#ffe58a}.lado{border-left:1px solid #ddd;padding-left:12px}'''
html=f'''<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Telas v2</title><style>{css}</style></head><body>
<h1>Telas v2 · rascunho</h1><p>Só desenho. Dados dos lotes são exemplos; a regra das faixas ainda está em discussão.</p>
<h2>Celular</h2><div class="grade">{fone('1. Ao vivo',video+agora+'<div class="btn p">Abrir no site do leiloeiro ↗</div><div class="btn">Meu limite</div>','Ao vivo')}{fone('2. Por que este número',porque+'<div class="m">Abre ao tocar em qualquer valor.</div>','Ao vivo')}{fone('3. Busca e lotes',lista,'Lotes')}{fone('4. Ficha e andamento da IA',ficha,'Lotes')}{fone('5. Pagar',pagar,'Lotes')}{fone('6. Leitura sem confiança',video+'<b>Lote ?</b><div class="cx s" style="color:#fff"><b>Sem leitura confiável há 25 s</b><br>As faixas ficam apagadas. Confira no site.</div><div class="btn p">Abrir no site do leiloeiro ↗</div>','Ao vivo')}</div>
<h2>Computador</h2>{web('A. Ao vivo: vídeo, lance e conta lado a lado',vivo,'Ao vivo')}{web('B. Lotes: tabela e a mesma ficha ao lado',tabela,'Lotes')}{web('C. Comparar (só no computador até 4; no celular 2)',comparar,'Comparar')}
</body></html>'''
pathlib.Path(__file__).with_name('telas-v2.html').write_text(html,encoding='utf-8')
