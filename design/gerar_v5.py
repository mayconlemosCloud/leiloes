# Gera design/telas-v5.html: tom B (grafite e violeta) em claro e escuro.
# Reaproveita as peças e telas da v4 (gerar_v4.py); aqui só entram os tokens novos,
# a tela de Aparência e a montagem. Claro e escuro usam o MESMO HTML: muda só o data-tema.
import pathlib
import gerar_v4 as v4
from gerar_v4 import ic, etiqueta, botao, botao_icone, secao, status_bar, nav, barra_acao

AQUI = pathlib.Path(__file__).parent

v4.P['sol'] = '<circle cx="12" cy="12" r="4.5"/><path d="M12 2v2.5M12 19.5V22M4.2 4.2l1.8 1.8M18 18l1.8 1.8M2 12h2.5M19.5 12H22M4.2 19.8 6 18M18 6l1.8-1.8"/>'
v4.P['lua'] = '<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/>'
v4.P['auto'] = '<circle cx="12" cy="12" r="9"/><path d="M12 3a9 9 0 0 1 0 18z" fill="currentColor"/>'
v4.P['sair'] = '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/>'

# ---------------- tokens ----------------
# camada 1 (base): a paleta crua. camada 2 (significado): o que as telas usam. camada 3: cada peça só lê a camada 2.
BASE = '''
--violeta-50:#F0ECFF;--violeta-200:#C3B5FF;--violeta-500:#7652FA;--violeta-700:#5B3DE6;--violeta-950:#2A2448;
--grafite-0:#FFFFFF;--grafite-50:#F5F4F8;--grafite-100:#F0EEF5;--grafite-150:#E8E6EF;--grafite-300:#D3D0DD;
--grafite-400:#9792AD;--grafite-500:#5E5A73;--grafite-800:#33323D;--grafite-850:#24232C;--grafite-900:#1A1921;
--grafite-950:#0F0E13;--grafite-tinta:#18161F;
'''
CLARO = '''
--fundo:var(--grafite-50);--sup:var(--grafite-0);--sup2:var(--grafite-100);--sup3:var(--grafite-150);--sup-alta:var(--grafite-0);
--tx:var(--grafite-tinta);--tx2:var(--grafite-500);--tx3:var(--grafite-400);--tx-eti:#4A4660;--ln:var(--grafite-150);--ln2:var(--grafite-300);
--marca:var(--violeta-500);--marca-s:var(--violeta-50);--marca-t:var(--violeta-700);
--forte:var(--grafite-tinta);--sobre-forte:#fff;
--topo:linear-gradient(160deg,#2B2163,#18161F 62%);--trilho:#18161F;
--placar:linear-gradient(140deg,#3A2A8F,#18161F 70%);--placar-tx:#fff;--placar-mu:#B9B3D6;--placar-borda:transparent;--placar-anel:#18161F;
--ok:#12B76A;--ok-s:#E3F8EE;--ok-t:#067647;--av:#F5A524;--av-s:#FEF3DD;--av-t:#9A5B00;--rv:#F04438;--rv-s:#FEE9E7;--rv-t:#B42318;
--realce:#FFE58F;--realce-tx:#18161F;--semfoto:var(--grafite-150);--semfoto-tx:var(--grafite-400);
--sombra:0 1px 2px rgba(24,22,31,.06),0 10px 28px rgba(24,22,31,.08);
'''
ESCURO = '''
--fundo:var(--grafite-950);--sup:var(--grafite-900);--sup2:var(--grafite-850);--sup3:#22212A;--sup-alta:var(--grafite-800);
--tx:#F1EFF7;--tx2:#A8A4BA;--tx3:#6E6A82;--tx-eti:#C9C5D9;--ln:#2A2932;--ln2:#3B3A46;
--marca:var(--violeta-500);--marca-s:var(--violeta-950);--marca-t:var(--violeta-200);
--forte:#F1EFF7;--sobre-forte:var(--grafite-tinta);
--topo:linear-gradient(160deg,#2B2163,#15141B 62%);--trilho:#15141B;
--placar:linear-gradient(140deg,#3A2A8F,#1A1921 72%);--placar-tx:#fff;--placar-mu:#B9B3D6;--placar-borda:rgba(255,255,255,.08);--placar-anel:#18161F;
--ok:#32D583;--ok-s:#123224;--ok-t:#6CE9A6;--av:#FDB022;--av-s:#36290F;--av-t:#FEC84B;--rv:#F97066;--rv-s:#3A1A1C;--rv-t:#FDA29B;
--realce:rgba(253,176,34,.38);--realce-tx:#fff;--semfoto:var(--grafite-850);--semfoto-tx:#6E6A82;
--sombra:0 0 0 1px rgba(255,255,255,.06),0 10px 28px rgba(0,0,0,.45);
'''

CSS = f'''
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
:root{{{BASE}--vivo:#FF3B30}}
[data-tema=claro]{{{CLARO}}}
[data-tema=escuro]{{{ESCURO}color-scheme:dark}}
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font:15px/1.4 'Plus Jakarta Sans',system-ui,sans-serif;background:#E4E2EB;color:#18161F;padding:28px;width:1720px;-webkit-font-smoothing:antialiased}}
h1.pg{{font-size:28px;font-weight:800;letter-spacing:-.5px}}.pgsub{{color:#5E5A73;margin:4px 0 8px;max-width:1100px}}
h2{{font-size:20px;font-weight:800;margin:34px 0 4px;letter-spacing:-.3px}}
h3{{font-size:14px;font-weight:700;margin:16px 0 2px}}.sub{{font-size:12.5px;color:#5E5A73;margin-bottom:8px;min-height:34px}}
.grade{{display:flex;flex-wrap:wrap;gap:26px;align-items:flex-start}}.col{{width:390px}}
.fone{{width:390px;height:844px;background:var(--fundo);color:var(--tx);border-radius:46px;border:10px solid #0A0A0F;overflow:hidden;position:relative;box-shadow:0 30px 60px rgba(24,22,31,.2);display:flex;flex-direction:column}}
.ic{{flex:none}}
.lin{{display:flex;justify-content:space-between;align-items:center;gap:10px}}.g8{{gap:8px;justify-content:flex-start}}.wrap{{flex-wrap:wrap}}
.rot{{font-size:11px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--tx2)}}.rot.cl{{color:var(--placar-mu)}}
.h1{{font-size:24px;font-weight:800;letter-spacing:-.4px;color:#fff}}.h1.esc{{color:var(--tx)}}
.s{{font-size:12.5px;color:var(--tx2)}}.pq{{font-size:12.5px}}
.lk{{color:var(--marca-t);font-weight:700;font-size:14px;display:inline-flex;align-items:center;gap:2px;cursor:pointer}}
.v2{{font-size:20px;font-weight:800;font-variant-numeric:tabular-nums;letter-spacing:-.3px}}.okt{{color:var(--ok-t)}}.dir{{text-align:right;white-space:nowrap}}
.sbar{{height:44px;display:flex;justify-content:space-between;align-items:center;padding:0 28px;font-size:14px;color:var(--tx);flex:none}}
.sbar.esc{{position:absolute;top:0;left:0;right:0;color:#fff;z-index:5}}
/* etiquetas */
.eti{{display:inline-flex;align-items:center;gap:6px;font-size:12.5px;font-weight:700;border-radius:999px;padding:5px 11px;white-space:nowrap;background:var(--sup2);color:var(--tx-eti)}}
.eti .pt{{width:7px;height:7px;border-radius:50%;background:currentColor}}
.eti.ok{{background:var(--ok-s);color:var(--ok-t)}}.eti.aviso{{background:var(--av-s);color:var(--av-t)}}.eti.ruim{{background:var(--rv-s);color:var(--rv-t)}}
.eti.marca{{background:var(--marca-s);color:var(--marca-t)}}
.eti.vivo{{background:var(--vivo);color:#fff;text-transform:uppercase;font-size:11px;letter-spacing:.06em;padding:4px 10px}}
.pisca{{background:#fff!important;box-shadow:0 0 0 3px rgba(255,255,255,.35)}}
.placar .eti.ok{{background:rgba(50,213,131,.16);color:#7EF0B5}}
/* botões */
.bt{{display:inline-flex;align-items:center;justify-content:center;gap:8px;height:52px;padding:0 22px;border-radius:999px;border:0;font:700 15.5px 'Plus Jakarta Sans',system-ui;cursor:pointer;white-space:nowrap}}
.w100{{flex:1}}.bt.cheio{{background:var(--marca);color:#fff;box-shadow:0 6px 16px color-mix(in srgb,var(--marca) 35%,transparent)}}
.bt.tonal{{background:var(--marca-s);color:var(--marca-t)}}
.bti{{width:52px;height:52px;border-radius:999px;border:0;display:inline-flex;align-items:center;justify-content:center;flex:none}}
.bti.tonal{{background:var(--marca-s);color:var(--marca-t)}}.bti.liso{{background:transparent;color:var(--tx);width:40px;height:40px}}
.bti.vidro{{background:rgba(255,255,255,.18);color:#fff;backdrop-filter:blur(10px);width:42px;height:42px;border:1px solid rgba(255,255,255,.25)}}
/* vídeo e placar */
.video{{background-size:cover;background-position:center;position:relative;flex:none;padding:52px 16px 40px;display:flex;flex-direction:column;justify-content:space-between}}
.vtopo{{display:flex;justify-content:space-between;align-items:center}}
.vchip{{font-size:12px;font-weight:600;color:#fff;background:rgba(5,5,12,.45);backdrop-filter:blur(8px);border-radius:999px;padding:4px 10px}}
.legenda{{color:#fff;font-size:13px;font-weight:600;opacity:.92}}
.sob{{margin:-26px 14px 0;position:relative;z-index:2}}.sob.c{{margin-top:-20px}}
.placar{{background:var(--placar);color:var(--placar-tx);border-radius:26px;padding:16px 18px 14px;box-shadow:var(--sombra);border:1px solid var(--placar-borda)}}
.tit-placar{{font-size:16px;font-weight:700;margin-top:2px;opacity:.95}}
.lance{{white-space:nowrap;font-size:44px;font-weight:800;letter-spacing:-1.5px;font-variant-numeric:tabular-nums;line-height:1.1;margin:4px 0 10px}}
.lance-m{{font-size:24px;font-weight:800;letter-spacing:-.6px;font-variant-numeric:tabular-nums}}
.placar.mini{{display:flex;justify-content:space-between;align-items:center;padding:12px 16px;border-radius:20px}}
.cl2{{font-size:13px;color:var(--placar-mu)}}.cl2 b{{color:var(--placar-tx)}}
.estrela-on{{color:#FFC53D}}.estrela-on svg{{fill:#FFC53D}}
.faixa{{display:flex;position:relative;height:8px;border-radius:99px;margin:14px 0 6px}}
.sg{{height:8px}}.sg:first-child{{border-radius:99px 0 0 99px}}.sg:last-of-type{{border-radius:0 99px 99px 0}}
.sg.ok{{background:var(--ok)}}.sg.av{{background:var(--av)}}.sg.rv{{background:var(--rv)}}
.faixa i{{position:absolute;top:-6px;width:20px;height:20px;margin-left:-10px;border-radius:50%;background:#fff;border:4px solid var(--placar-anel);box-shadow:0 2px 6px rgba(0,0,0,.3)}}
.faixa-rot{{display:flex;font-size:11px;font-weight:600;color:var(--placar-mu)}}.faixa-rot span{{white-space:nowrap}}.fim-base{{align-items:flex-end}}.pagaria{{font-size:18px;font-weight:800;font-variant-numeric:tabular-nums;margin-bottom:14px}}
/* gaveta */
.gaveta{{margin:12px 14px 0;background:var(--sup);border-radius:24px;padding:8px 14px 14px;box-shadow:var(--sombra);display:flex;flex-direction:column;gap:12px}}
.gaveta.aberta{{flex:1;margin:10px 0 0;border-radius:28px 28px 0 0;padding-bottom:10px;overflow:hidden}}
.alca{{width:40px;height:5px;border-radius:9px;background:var(--ln2);margin:2px auto 0}}
.dica{{font-size:12px;color:var(--tx2);text-align:center;margin-top:-4px}}
.abas{{display:flex;gap:6px}}
.abas.pilulas{{overflow:hidden}}.abas.pilulas span{{padding:8px 12px;border-radius:999px;font-size:13px;font-weight:700;color:var(--tx2);background:var(--sup2);white-space:nowrap}}
.abas.pilulas span.on{{background:var(--forte);color:var(--sobre-forte)}}
.abas.segmento{{background:var(--sup3);border-radius:14px;padding:4px}}.abas.segmento span{{flex:1;text-align:center;padding:9px 0;border-radius:11px;font-size:13.5px;font-weight:700;color:var(--tx2)}}
.abas.segmento span.on{{background:var(--sup-alta);color:var(--tx);box-shadow:0 1px 3px rgba(0,0,0,.14)}}
.cartao{{background:var(--sup);border-radius:20px;padding:14px 16px;display:flex;flex-direction:column;gap:9px;box-shadow:0 0 0 1px var(--ln)}}
.cartao.trac{{box-shadow:none;border:1.5px dashed var(--ln2)}}
.div{{height:1px;background:var(--ln)}}
.nota{{display:flex;gap:8px;font-size:12.5px;color:var(--tx2);align-items:flex-start}}.nota svg{{margin-top:1px}}
/* barra e navegação */
.barra{{margin-top:auto;display:flex;gap:10px;padding:12px 16px 10px;background:linear-gradient(180deg,transparent,var(--fundo) 30%)}}
.nav{{display:flex;justify-content:space-around;padding:8px 18px 22px;background:var(--sup);border-top:1px solid var(--ln);flex:none}}
.nav span{{display:flex;flex-direction:column;align-items:center;gap:3px;color:var(--tx3);padding:6px 18px;border-radius:16px}}
.nav small{{font-size:11px;font-weight:700}}.nav span.on{{color:var(--marca-t);background:var(--marca-s)}}
/* agenda */
.topo-esc{{background:var(--topo);padding:52px 18px 18px;border-radius:0 0 28px 28px;display:flex;flex-direction:column;gap:14px;flex:none}}
.campo{{display:flex;align-items:center;gap:10px;height:48px;border-radius:16px;background:var(--sup);padding:0 14px;color:var(--tx2);font-size:14px;box-shadow:0 0 0 1px var(--ln);flex:1}}
.campo.esc{{background:rgba(255,255,255,.1);color:#C9C5D9;box-shadow:none;flex:none}}.campo.ativo{{box-shadow:0 0 0 2px var(--marca);color:var(--tx)}}
.corpo{{padding:14px 16px;display:flex;flex-direction:column;gap:12px;overflow:hidden;flex:1}}.corpo>*,.folha>*,.topo-esc>*,.gaveta>*{{flex-shrink:0}}.meio .eti{{align-self:flex-start}}
.topo-claro{{padding-top:4px}}
.agora-c{{display:flex;align-items:center;gap:12px;background:var(--sup);border-radius:20px;padding:10px;box-shadow:var(--sombra)}}
.agora-c .meio{{display:flex;flex-direction:column;gap:3px}}
.img{{background-size:cover;background-position:center;border-radius:16px;flex:none}}
.th{{width:64px;height:56px;border-radius:14px}}
.semfoto{{border-radius:14px;background:var(--semfoto);color:var(--semfoto-tx);display:flex;align-items:center;justify-content:center;flex:none}}
.meio{{flex:1;min-width:0}}.t{{font-weight:700;font-size:14.5px}}
.sec{{display:flex;justify-content:space-between;align-items:baseline;margin-top:4px}}.sec h4{{font-size:17px;font-weight:800;letter-spacing:-.2px}}
.carrossel{{display:flex;gap:12px;overflow:hidden;margin-right:-16px}}
.fav{{width:164px;flex:none;background:var(--sup);border-radius:20px;overflow:hidden;box-shadow:0 0 0 1px var(--ln)}}
.fav .img{{border-radius:0}}.favc{{padding:10px 12px 12px;display:flex;flex-direction:column;gap:4px;align-items:flex-start}}
.lista{{background:var(--sup);border-radius:20px;box-shadow:0 0 0 1px var(--ln);overflow:hidden}}
.linha{{display:flex;align-items:center;gap:12px;padding:10px 14px}}.linha+.linha{{border-top:1px solid var(--ln)}}
.ordem{{width:28px;font-size:17px;font-weight:800;color:var(--tx3);font-variant-numeric:tabular-nums;text-align:center}}
.linha .th,.linha .semfoto{{width:56px;height:48px}}.fim{{color:var(--tx3)}}
.passaram{{text-align:center;font-size:13px;color:var(--tx2)}}
/* busca */
.chips{{display:flex;gap:8px}}.chip{{padding:8px 14px;border-radius:999px;font-size:13px;font-weight:700;background:var(--sup);box-shadow:0 0 0 1px var(--ln);color:var(--tx2)}}
.chip.on{{background:var(--forte);color:var(--sobre-forte);box-shadow:none}}
.res{{display:flex;gap:12px;background:var(--sup);border-radius:20px;padding:12px;box-shadow:0 0 0 1px var(--ln)}}
.res .th{{width:64px;height:64px}}.res .meio{{display:flex;flex-direction:column;gap:6px}}
.trecho{{font-size:13px;color:var(--tx-eti);line-height:1.45}}mark{{background:var(--realce);border-radius:4px;padding:0 3px;color:var(--realce-tx)}}
/* ficha */
.heroi{{position:relative;flex:none}}.heroi .img{{border-radius:0}}
.heroi-topo{{position:absolute;top:50px;left:16px;right:16px;display:flex;justify-content:space-between}}
.contador{{position:absolute;bottom:40px;right:16px;display:inline-flex;gap:6px;align-items:center;font-size:12px;font-weight:700;color:#fff;background:rgba(5,5,12,.55);border-radius:999px;padding:5px 10px}}
.folha{{margin-top:-28px;background:var(--fundo);border-radius:28px 28px 0 0;position:relative;padding:18px 16px 0;display:flex;flex-direction:column;gap:10px;flex:1;overflow:hidden}}
.grade2{{display:grid;grid-template-columns:1fr 1fr;gap:10px}}
.tile{{background:var(--sup);border-radius:18px;padding:12px 14px;box-shadow:0 0 0 1px var(--ln);display:flex;flex-direction:column;gap:2px}}
.ia-cartao{{border-radius:22px;padding:14px 16px;background:linear-gradient(var(--sup),var(--sup)) padding-box,linear-gradient(135deg,var(--marca),#22D3EE,#A855F7) border-box;border:2px solid transparent;display:flex;flex-direction:column;gap:10px}}
.brandc{{color:var(--marca-t)}}.passos{{display:flex;flex-direction:column;gap:6px}}
.ps{{font-size:13.5px;color:var(--tx3);display:flex;gap:8px;align-items:center}}.ps.ok{{color:var(--ok-t)}}.ps.ag{{color:var(--marca-t);font-weight:700}}
.agora{{font-size:12.5px;color:var(--tx2);background:var(--sup2);border-radius:12px;padding:8px 10px;margin-left:24px}}
.spin{{width:14px;height:14px;border-radius:50%;border:2.5px solid var(--marca-s);border-top-color:var(--marca);flex:none}}
.prog{{height:6px;border-radius:9px;background:var(--marca-s);overflow:hidden}}.prog i{{display:block;height:100%;background:var(--marca);border-radius:9px}}
.achado{{display:flex;gap:10px;align-items:flex-start;padding:4px 0}}.achado.ruim{{color:var(--rv-t)}}.achado.aviso{{color:var(--av-t)}}.achado.bom{{color:var(--ok-t)}}
.achado b{{color:var(--tx);font-size:14px}}
/* créditos */
.saldo{{background:var(--placar);color:#fff;border-radius:24px;padding:18px;display:flex;flex-direction:column;gap:2px;border:1px solid var(--placar-borda)}}
.opcao{{display:flex;align-items:center;gap:12px;background:var(--sup);border-radius:18px;padding:14px;box-shadow:0 0 0 1px var(--ln)}}
.opcao.on{{box-shadow:0 0 0 2px var(--marca)}}
.radio{{width:20px;height:20px;border-radius:50%;border:2px solid var(--ln2);flex:none}}.radio.on{{border:6px solid var(--marca)}}
/* aparência */
.temas3{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}}
.tema-op{{background:var(--sup);border-radius:18px;padding:8px 8px 10px;box-shadow:0 0 0 1px var(--ln);display:flex;flex-direction:column;gap:8px;align-items:center}}
.tema-op.on{{box-shadow:0 0 0 2px var(--marca)}}.tema-op b{{font-size:13.5px;display:flex;gap:6px;align-items:center}}.tema-op .s{{margin-top:-6px;font-size:11.5px}}
.mini{{width:100%;height:92px;border-radius:12px;overflow:hidden;display:flex;flex-direction:column;gap:5px;padding:0 0 6px;position:relative}}
.mini .mv{{height:30px;background:linear-gradient(135deg,#55506a,#2a2733)}}.mini .mp{{height:22px;margin:-10px 6px 0;border-radius:7px;background:linear-gradient(140deg,#3A2A8F,#18161F 70%)}}
.mini .ml{{height:7px;margin:0 6px;border-radius:4px}}.mini .ml.c{{width:60%}}
.mini.cl{{background:#F5F4F8}}.mini.cl .ml{{background:#E3E0EA}}.mini.es{{background:#0F0E13}}.mini.es .ml{{background:#2A2932}}
.mini.au{{background:linear-gradient(90deg,#F5F4F8 50%,#0F0E13 50%)}}.mini.au .ml{{background:linear-gradient(90deg,#E3E0EA 50%,#2A2932 50%)}}
.chave{{width:46px;height:28px;border-radius:99px;background:var(--ln2);position:relative;flex:none}}.chave::after{{content:'';position:absolute;top:3px;left:3px;width:22px;height:22px;border-radius:50%;background:#fff;box-shadow:0 1px 3px rgba(0,0,0,.3)}}
.chave.on{{background:var(--marca)}}.chave.on::after{{left:21px}}
.menu .linha{{padding:13px 14px}}.menu .ico{{width:36px;height:36px;border-radius:12px;background:var(--sup2);color:var(--tx2);display:flex;align-items:center;justify-content:center;flex:none}}
/* web */
.web{{display:flex;background:var(--fundo);color:var(--tx);border-radius:22px;overflow:hidden;box-shadow:0 30px 60px rgba(24,22,31,.16);min-height:640px;margin-top:8px}}
.trilho{{width:72px;background:var(--trilho);display:flex;flex-direction:column;align-items:center;gap:26px;padding:28px 0 22px;color:#8E8AA3}}.trilho>svg:first-child{{color:#fff}}
.trilho .tema-bt{{margin-top:auto;width:44px;height:44px;border-radius:14px;background:rgba(255,255,255,.08);display:flex;align-items:center;justify-content:center;color:#fff}}
.wmeio{{flex:1;padding:20px;display:flex;flex-direction:column;gap:14px;min-width:0}}.wmeio .video{{border-radius:22px}}
.wplacar{{display:flex;gap:14px;align-items:stretch}}.wplacar .placar{{flex:1}}.wacoes{{display:flex;flex-direction:column;gap:10px;justify-content:center;width:270px}}.wacoes .bt{{flex:none;width:100%}}
.wlado{{width:400px;padding:20px 20px 20px 0;display:flex;flex-direction:column;gap:12px}}
.ficha-lado{{padding-left:0}}.ficha-lado .img{{border-radius:20px}}
.agora-c.claro .meio{{gap:6px}}
/* quadro de tokens */
.tok{{display:grid;grid-template-columns:repeat(2,1fr);gap:18px;margin-top:8px}}
.tokc{{background:var(--fundo);color:var(--tx);border-radius:20px;padding:18px;box-shadow:0 10px 30px rgba(24,22,31,.12)}}
.tokc h4{{font-size:16px;margin-bottom:12px;display:flex;gap:8px;align-items:center}}
.sw{{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}}
.sw div{{border-radius:14px;padding:10px;font-size:12px;font-weight:700;min-height:74px;display:flex;flex-direction:column;justify-content:flex-end;box-shadow:0 0 0 1px var(--ln)}}
.sw small{{font-weight:500;opacity:.75;font-family:ui-monospace,Consolas,monospace;font-size:11px}}
.codigo{{background:#15141B;color:#E6E3F0;border-radius:18px;padding:16px 18px;font:12.5px/1.6 ui-monospace,Consolas,monospace;white-space:pre;margin-top:12px;overflow:hidden}}
.codigo i{{color:#8E8AA3;font-style:normal}}.codigo b{{color:#C3B5FF;font-weight:500}}
'''


# ---------------- tela nova: Minha conta · Aparência ----------------
def t_aparencia(escolhido):
    def op(cls, icone, nome, sub):
        on = ' on' if nome == escolhido else ''
        radio = '<i class="radio on"></i>' if on else '<i class="radio"></i>'
        return (f'<div class="tema-op{on}"><div class="mini {cls}"><div class="mv"></div><div class="mp"></div>'
                f'<div class="ml"></div><div class="ml c"></div></div><b>{ic(icone, 15)}{nome}</b><div class="s">{sub}</div>{radio}</div>')
    def item(icone, txt, fim):
        return f'<div class="linha"><div class="ico">{ic(icone, 18)}</div><div class="meio"><div class="t">{txt}</div></div>{fim}</div>'
    return (status_bar() + f'''<div class="corpo topo-claro">
<div class="h1 esc" style="margin-top:6px">Minha conta</div>
<div class="saldo"><div class="lin"><div><div class="rot cl">Seu saldo</div><div class="lance-m">2 relatórios</div></div>{botao('Comprar', 'tonal', None, False)}</div></div>
{secao('Aparência')}
<div class="temas3">{op('au', 'auto', 'Automático', 'segue o celular')}{op('cl', 'sol', 'Claro', 'de dia')}{op('es', 'lua', 'Escuro', 'no escurinho')}</div>
<div class="nota">{ic('info', 16)}<span>O vídeo e o placar ficam iguais nos dois. Só o resto da tela clareia ou escurece.</span></div>
{secao('Avisos')}
<div class="lista menu">{item('sino', 'Avisar quando o relatório ficar pronto', '<i class="chave on"></i>')}
{item('estrela', 'Avisar 5 lotes antes de um favorito', '<i class="chave on"></i>')}
{item('sair', 'Sair', ic('seta', 18))}</div>
</div>''' + nav('Minha conta'))


def fone(titulo, corpo, sub, tema):
    s = f'<div class="sub">{sub}</div>'
    return f'<div class="col"><h3>{titulo}</h3>{s}<div class="fone" data-tema="{tema}">{corpo}</div></div>'


telas = [
    ('1 · Ao vivo', v4.t_vivo, 'Vídeo, lance, uma etiqueta e a faixa.'),
    ('2 · Detalhe aberto', v4.t_vivo_det, 'A gaveta sobe; o vídeo continua.'),
    ('3 · Leilão (agenda)', v4.t_agenda, 'A ordem do leilão, como agenda de jogos.'),
    ('4 · Busca no texto', v4.t_busca, 'Trecho e origem: lote, edital ou relatório.'),
    ('5 · Ficha com a IA trabalhando', v4.t_ficha, 'Um status só para etiqueta, botão e ficha.'),
    ('6 · Relatório pronto', v4.t_relatorio, 'O que a IA viu, margem e peças como apoio.'),
    ('7 · Comprar relatórios', v4.t_creditos, 'Compra antes do leilão, com Pix.'),
]


def celular(tema, escolhido):
    itens = telas + [('8 · Minha conta · Aparência', t_aparencia(escolhido), 'Automático, Claro ou Escuro. O padrão é Automático.')]
    return '<div class="grade">' + ''.join(fone(t, c, s, tema) for t, c, s in itens) + '</div>'


def com_botao_tema(web, icone):
    return web.replace('</aside>', f'<span class="tema-bt">{ic(icone, 20)}</span></aside>', 1)


def amostra(nome, var, tx='var(--tx)'):
    return f'<div style="background:var({var});color:{tx}">{nome}<small>{var}</small></div>'


def quadro_tokens(tema, titulo, icone):
    return f'''<div class="tokc" data-tema="{tema}"><h4>{ic(icone, 18)}{titulo}</h4><div class="sw">
{amostra('Fundo', '--fundo')}{amostra('Cartão', '--sup')}{amostra('Aba, chip', '--sup2')}{amostra('Texto', '--tx', 'var(--fundo)')}
<div style="background:var(--placar);color:#fff">Placar<small>--placar</small></div>{amostra('Marca', '--marca', '#fff')}{amostra('Marca suave', '--marca-s', 'var(--marca-t)')}{amostra('Texto suave', '--tx2', 'var(--fundo)')}
{amostra('Sobra', '--ok-s', 'var(--ok-t)')}{amostra('Só sem pressa', '--av-s', 'var(--av-t)')}{amostra('Não sobra', '--rv-s', 'var(--rv-t)')}<div style="background:var(--vivo);color:#fff">Ao vivo<small>--vivo</small></div>
</div></div>'''


codigo = '''<i>/* tokens/base.css · camada 1: a paleta crua, nunca usada direto nas telas */</i>
:root { <b>--violeta-500</b>: #7652FA;  <b>--grafite-950</b>: #0F0E13;  <b>--grafite-50</b>: #F5F4F8; … }

<i>/* tokens/tema.css · camada 2: o significado. Claro e escuro trocam só aqui */</i>
[data-tema="claro"]  { <b>--fundo</b>: var(--grafite-50);  <b>--sup</b>: #fff;              <b>--marca-t</b>: var(--violeta-700); }
[data-tema="escuro"] { <b>--fundo</b>: var(--grafite-950); <b>--sup</b>: var(--grafite-900); <b>--marca-t</b>: var(--violeta-200); }

<i>/* componentes · camada 3: cada peça lê só a camada 2. Botão, etiqueta e placar não sabem qual é o tema */</i>
.bt.tonal { background: var(<b>--marca-s</b>); color: var(<b>--marca-t</b>); }

<i>// tema.svelte.ts · "Automático" segue o celular; a escolha fica salva no aparelho</i>
export const tema = $state({ escolha: localStorage.tema ?? 'automatico' });
export function aplicar() {
  const escuro = matchMedia('(prefers-color-scheme: dark)').matches;
  document.documentElement.dataset.tema =
    tema.escolha === 'automatico' ? (escuro ? 'escuro' : 'claro') : tema.escolha;
}'''

html =(f'<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>Telas v5</title><style>{CSS}</style></head><body>'
        f'''<h1 class="pg">Telas v5 · tom B, grafite e violeta, claro e escuro</h1>
<div class="pgsub">As mesmas telas com o mesmo código. Só trocam os tokens de cor. A pessoa escolhe em Minha conta → Aparência; o padrão é Automático, que segue o modo do celular. Lotes, fotos e FIPE são do leilão 8220; lance, margem e anúncios são exemplos.</div>
<h2>Celular · escuro</h2><div class="pgsub">Fundo cinza bem escuro, nunca preto puro. Cartões um pouco mais claros que o fundo. Violeta e verde mais suaves para não ofuscar.</div>{celular('escuro', 'Escuro')}
<h2>Celular · claro</h2>{celular('claro', 'Claro')}
<h2>Computador · Ao vivo · escuro</h2><div data-tema="escuro" style="background:none">{com_botao_tema(v4.web_vivo, 'lua')}</div>
<h2>Computador · Leilão · claro</h2><div data-tema="claro" style="background:none">{com_botao_tema(v4.web_leilao, 'sol')}</div>
<h2>Tokens: o que muda entre claro e escuro</h2>
<div class="pgsub">Três camadas: paleta crua → significado → peça. As peças só leem o significado, por isso o modo escuro não duplica nenhuma tela.</div>
<div class="tok">{quadro_tokens('claro', 'Claro', 'sol')}{quadro_tokens('escuro', 'Escuro', 'lua')}</div>
<div class="codigo">{codigo}</div>
</body></html>''')
(AQUI / 'telas-v5.html').write_text(html, encoding='utf-8')
print('v5 ok')
