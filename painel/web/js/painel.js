// O PAINEL — segue o vídeo escolhido no assistente. O VÍDEO MANDA: lote / lance / fase do card vêm de /api/cena
// (leitura da tela naquele ponto, por aba). Se a leitura falhar: "lendo a tela do vídeo…" com o último lote lido — nunca outro lote.
import { $, R, K, api, esc, hhmmss, pintar, esquecer, toast, urlSegura, maiuscula, linkOlx, blocoMercado, pedirPrecoIA } from './util.js';
import { COMISSAO, contaTxt, decidir, fechado, limiteDe, lanceDoPct, logDe, nomeCurto, riscos, taxaDe, totalSeGanhar } from './decisao.js';
import { prefsDo, sessao, som, fala } from './prefs.js';
import { Player } from './video.js';
import { avisar, bip, enquantoFora } from './avisos.js';

const ABA = Math.random().toString(36).slice(2, 10);       // cada aba tem o seu "último lote lido"
let okCena = 0;                                    // última resposta boa do servidor (para nunca mostrar lance velho como se valesse)
let S = null, estado = null, cenaSrv = null, prefs = null, gavetaLote = null, cenaAtual = null, loops = [], player = null, trocar = null;

const pelo_site = () => S.fonte === 'site';      // VIP: a disputa vem do site do leiloeiro (não da imagem do vídeo)
const siteLote = n => { const l = estado && estado.lotes.find(x => x.lote === n); return (l && l.link) || `https://www.freitasleiloeiro.com.br/Leiloes/LoteDetalhes?leilaoId=${S.leilao}&loteNumero=${n}`; };

// ================= dados =================
async function carregarEstado() {
  try {
    estado = await api(pelo_site() ? `/api/painel?leilao=${S.leilao}&site=1` : `/api/painel?leilao=${S.leilao}&video=${S.video}&vivo=${S.ao_vivo ? 1 : 0}`);
  } catch (e) { $('#saude').innerHTML = '<span class="ponto ruim"></span>sem conexão com o servidor'; return; }
  if (pelo_site() && estado.transmissao && player.url !== estado.transmissao) { S.transmissao = estado.transmissao; sessao.gravar(S); player.abrirPagina(S.transmissao, estado.link_ao_vivo); }
  if (!pelo_site() && S.ao_vivo && estado.live && estado.live.ao_vivo === false) {      // a live acabou: segue como gravação, mesmo vídeo
    S.ao_vivo = false; sessao.gravar(S); toast('A transmissão terminou. O painel agora segue a gravação.'); abrirPlayer(); return carregarEstado();
  }
  $('#nomeLeilao').textContent = estado.nome || `Leilão ${S.leilao}`;
  montarIrPara(estado.indice || {});
  desenhar();
}

async function lerCena() {
  if (!estado || !player) return;
  let u;
  if (pelo_site()) u = `/api/cena?aba=${ABA}&site=1&leilao=${S.leilao}`;
  else if (S.ao_vivo) { const T = player.hora(); u = `/api/cena?aba=${ABA}&vivo=1&leilao=${S.leilao}${T && !player.seguindo ? '&ts=' + T.toFixed(1) : ''}`; }
  else { const t = player.tempo(); if (t == null) return; u = `/api/cena?aba=${ABA}&leilao=${S.leilao}&video=${S.video}&t=${t.toFixed(1)}`; }
  try { cenaSrv = await api(u); okCena = Date.now(); } catch (e) {}
  desenhar();
}

// lote da tela + dados do banco
function pgDaCena(c, lotes) {
  if (!c) return null;
  const n = c.estado === 'ok' ? c.lote : c.ultimo_lote, base = n && lotes.find(l => l.lote === n);
  if (!base) return null;
  const l = Object.assign({}, base);
  if (c.estado === 'ok') {
    if (c.lance) { l.valor = c.lance; l.tem_lance = true; } else if (c.inicial) { l.valor = c.inicial; l.tem_lance = false; } else if (!S.ao_vivo) l.tem_lance = false;
    l.status = c.final ? c.fase : 'EM PREGAO'; l.fase = c.final ? '' : c.fase; l.fonte = c.fonte;
  } else {
    if (c.ultimo_lance) { l.valor = c.ultimo_lance; l.tem_lance = true; }
    if (!fechado(l.status) || !S.ao_vivo) l.status = 'EM PREGAO';
    l.fase = c.ultima_fase || ''; l.fonte = 'tela';
  }
  return l;
}
// gravação: os lotes depois do que está na tela ainda não tinham acontecido naquele momento
function lotesNoMomento(lotes, pg) {
  const g = estado.gravacao;
  if (S.ao_vivo || !pg || !g || !g.inicio || player.tempo() == null) return lotes;
  const Ts = g.inicio + player.tempo() - 15;   // o site registra o lance ~15 s antes de aparecer no vídeo
  return lotes.map(l => {
    if (l.lote === pg.lote) return pg;
    if (l.lote < pg.lote) return l;
    const x = Object.assign({}, l, { status: 'ABERTO PARA LANCES' }), ant = (l.hist || []).filter(h => h[0] <= Ts);
    if (ant.length) { x.valor = ant[ant.length - 1][1]; x.tem_lance = true; } else { x.tem_lance = false; if (l.hist && l.hist.length) x.valor = l.hist[0][1]; }
    return x;
  });
}

// ================= desenho =================
function desenhar() {
  if (!estado) return;
  const c = cenaSrv, pg = pgDaCena(c, estado.lotes);
  const lotes = lotesNoMomento(estado.lotes, pg).map(l => pg && l.lote === pg.lote ? pg : l);
  const lendo = c && c.estado === 'lendo' ? c : null;
  cenaAtual = { pg, lotes, lendo };
  pintar('#card', card(pg, lendo));
  pintar('#prox', proximos(lotes, pg));
  pintar('#meu', meuCarro(lotes, pg));
  saude();
  avisar(pg, lotes, prefs, S.ao_vivo);
  tituloAba(pg);
  // a gaveta agora é a ficha de Análises (iframe): ela mesma se atualiza; não repinta aqui
}

function saude() {
  const s = estado.site || {}, lv = estado.live || {}, ft = estado.ia_todos;
  const partes = [];
  if (estado.importando && !/^pronto/.test(estado.importando)) partes.push(esc(estado.importando));
  if (ft && ft.rodando) partes.push(`analisando ${ft.feitos}/${ft.total}`);
  if (S.ao_vivo) partes.push(`site ${s.consultas_min || 0}/min`);
  const erro = s.erro || lv.erro || (estado.gravacao && estado.gravacao.erro);
  if (erro) partes.push(esc(String(erro).slice(0, 80)));
  pintar('#saude', `<span class="ponto ${erro ? 'atencao-p' : 'ok'}"></span>${partes.join(' · ') || 'tudo certo'}`);
}

function card(pg, lendo) {
  if (!pg) return `<div class="card cartao vazio"><div>${lendo
    ? `<div class="lendo" style="text-align:left"><b>${pelo_site() ? 'Lendo o site do leiloeiro…' : 'Lendo a tela do vídeo…'}</b><br><span class="mut">${esc(lendo.motivo || '')}</span></div>`
    : (pelo_site() ? 'Lendo o site do leiloeiro…' : 'Lendo a tela do vídeo…')}<p class="peq mut2">O card aparece assim que o número do lote estiver na tela${pelo_site() ? ' do site' : ''}.</p></div></div>`;
  const f = pg.faixa || {}, d = decidir(pg, prefs), lim = limiteDe(pg, prefs), fim = fechado(pg.status), fav = prefs.favs().has(pg.lote);
  const semServidor = okCena && Date.now() - okCena > 8000;
  const siteParado = pelo_site() && lendo && lendo.parado;          // o site/ponte parou de mandar dados
  // sem o lote atual ("lendo…"): o card é do ÚLTIMO lote lido e pode já ter passado -> cinza, nunca colorido como se valesse
  const aguardando = !!lendo && !semServidor && !siteParado;
  const parado = semServidor || siteParado || aguardando;
  const desde = semServidor ? `Sem resposta do painel desde ${new Date(okCena).toLocaleTimeString('pt-BR')}` : 'Sem dados novos do leiloeiro';
  const semLance = !pg.tem_lance;
  const rotulo = semLance ? 'Lance inicial · ninguém deu lance ainda' : S.ao_vivo ? 'Lance agora' : 'Lance naquele momento';
  const fonte = pelo_site() ? (lendo ? 'último valor lido no site' : 'do site do leiloeiro') : lendo ? 'último valor lido' : pg.fonte === 'site' ? 'do site (lote lido na tela)' : 'lido na tela do vídeo';
  const fase = fim ? '' : /DOU-LHE|HOMOLOG/.test(pg.fase || '') ? maiuscula(pg.fase.toLowerCase()) : '';
  const dec = aguardando
    ? `<div class="decisao k-fim"><div class="palavra">AGUARDANDO O LOTE ATUAL</div><div class="motivo">abaixo: lote ${pg.lote}, o último lido · não use este lance</div></div>`
    : parado
    ? `<div class="decisao k-fim"><div class="palavra">DADOS PARADOS</div><div class="motivo">${desde} · não use este lance</div></div>`
    : fim
    ? `<div class="decisao k-fim"><div class="palavra">Encerrado · ${esc(pg.status.toLowerCase())}</div><div class="motivo">${pg.tem_lance ? 'Último lance ' + R(pg.valor) : 'Sem lance'}${lim.v ? (pg.valor <= lim.v ? ' · dentro do limite' : ' · acima do limite') : ''}</div></div>`
    : `<div class="decisao k-${d.k}"><div class="palavra">${esc(d.t)}</div><div class="motivo">${esc(d.s)}</div></div>`;
  const rs = riscos(pg, { condicional: /CONDICIONAL/.test(pg.fase || pg.status) });
  return `<div class="card cartao${parado ? ' parado' : ''}">
    ${semServidor ? `<div class="lendo"><b>Sem conexão com o servidor do painel</b> desde ${new Date(okCena).toLocaleTimeString('pt-BR')}. O lance abaixo é o último recebido e pode estar velho.</div>` : ''}
    ${lendo && !semServidor ? `<div class="lendo"><b>${pelo_site() ? 'Lendo o site do leiloeiro…' : 'Lendo a tela do vídeo…'}</b> último lote lido: ${pg.lote}${lendo.ha != null ? ` há ${lendo.ha} s` : ''}<br><span class="mut xpeq">${esc(lendo.motivo || '')}</span></div>` : ''}
    <div class="card-topo">
      <span class="lote">${pg.lote >= 1000 ? "LOTE SEM Nº" : "LOTE " + pg.lote}</span>
      <button class="estrela ${fav ? 'on' : ''}" data-fav="${pg.lote}" title="${fav ? 'Tirar dos meus carros' : 'Marcar como meu carro'}">${fav ? '★' : '☆'}</button>
      ${fase ? `<span class="fase">${esc(fase)}</span>` : ''}
      <span class="dir">${S.ao_vivo && !fim ? `<a class="btn btn-p" href="${siteLote(pg.lote)}" target="_blank" rel="noopener">Dar lance no site ↗</a>` : ''}</span>
    </div>
    <h2>${esc(f.nome || pg.titulo)} <small>${esc(pg.ano)}</small></h2>
    <div class="peq mut">${[f.nota != null ? `nota ${f.nota}/10` : '', f.km ? Number(f.km).toLocaleString('pt-BR') + ' km' : '', f.patio].filter(Boolean).map(esc).join(' · ')}</div>
    <div class="heroi">
      <div class="lance" id="lanceBox"><small>${rotulo}</small><b>${R(pg.valor)}<span class="delta" id="delta"></span></b><span class="fonte">${fonte}</span></div>
      ${dec}
    </div>
    ${fim ? '' : regua(pg, lim.v, d.k)}
    ${f.maximo && !fim ? `<div class="faixa-txt"><span>ótimo até <b>${K(f.bom)}</b></span><span>bom até <b>${K(f.medio)}</b></span><span>máximo <b>${K(f.maximo)}</b></span>${f.desconto ? `<span>desconto ${Math.round(f.desconto * 100)}%</span>` : ''}</div>` : ''}
    <div class="contas">
      <div class="cartao-2 valor destaque"><small>Se ganhar agora, paga</small><b>${R(totalSeGanhar(pg.valor, pg))}</b><span>${contaTxt(pg)}</span></div>
      <div class="cartao-2 valor"><small>No limite, paga no máximo</small><b>${lim.v ? R(totalSeGanhar(lim.v, pg)) : '—'}</b><span title="${esc(lim.origem)}">${lim.v ? `limite ${R(lim.v)} · ${esc(lim.origem)}` : 'sem limite calculado'}</span></div>
      <div class="cartao-2 valor"><small>Tabela FIPE</small><b>${R(f.fipe)}</b><span title="${esc(f.modelo_fipe)}">${pg.mercado && pg.mercado.comum && pg.mercado.comum.mediana ? 'OLX ' + K(pg.mercado.comum.mediana) + (pg.mercado.leilao && pg.mercado.leilao.mediana ? ' · de leilão ' + K(pg.mercado.leilao.mediana) : '') : esc(f.modelo_fipe || (f.fipe ? '' : 'sem FIPE'))}</span></div>
    </div>
    ${f.defeitos && !/^estimativa/i.test(f.defeitos) ? `<div class="defeitos"><b>Defeitos:</b> ${esc(f.defeitos)}</div>` : ''}
    ${rs.length ? `<ul class="atencao">${rs.map(x => `<li>${esc(x)}</li>`).join('')}</ul>` : ''}
    ${analisando(pg)}
    <div class="card-acoes">
      <button class="btn btn-p" data-acao="detalhes" data-lote="${pg.lote}">Detalhes</button>
      <button class="btn btn-p" data-acao="limite" data-lote="${pg.lote}">Meu limite</button>
      ${podeAnalisar(pg) ? `<button class="btn btn-p" data-acao="analisar" data-lote="${pg.lote}" title="Lê a ficha do lote e a FIPE e grava no banco, etapa por etapa">Analisar este lote</button>` : ''}
    </div>
  </div>`;
}

const stIA = n => (estado.ia || {})[n];
const podeAnalisar = l => (!l.faixa || l.faixa.estimada || !l.faixa.maximo) && !(stIA(l.lote) && stIA(l.lote).estado === 'gerando');
function analisando(l) {
  const st = stIA(l.lote);
  if (!st) return '';
  if (st.estado === 'gerando') return `<div class="lendo"><b>Analisando…</b> <span class="mut">${esc(st.msg)}${st.passos ? ' · ' + st.passos.filter(p => p.estado === 'ok').length + ' etapa(s) prontas' : ''}</span></div>`;
  if (st.estado === 'erro') return `<ul class="atencao"><li>Análise: ${esc(st.msg)}</li></ul>`;
  return '';
}

// régua: onde está o lance em relação a ótimo / bom / apertado / passou (as únicas cores fortes, sempre com o nome da faixa)
function regua(l, lim, k) {
  const f = l.faixa || {};
  if (!f.maximo) return '';
  const meu = prefs.meu(l.lote);
  const fim = Math.max(f.maximo * 1.2, l.valor * 1.06, (meu || 0) * 1.08), p = v => Math.max(0, Math.min(100, v / fim * 100));
  const zona = (de, ate, cor) => `<div class="z" style="left:${p(de)}%;width:${p(ate) - p(de)}%;background:${cor}"></div>`;
  const rot = (de, ate, txt) => p(ate) - p(de) > 13 ? `<div class="rot" style="left:${(p(de) + p(ate)) / 2}%">${txt}</div>` : '';
  const corPtr = { vale: 'var(--otimo)', limite: 'var(--apertado)', nao: 'var(--passou)', evite: 'var(--evite)' }[k];
  return `<div class="regua"><div class="trilho">
      ${zona(0, f.bom, 'var(--otimo)')}${zona(f.bom, f.medio, 'var(--bom)')}${zona(f.medio, f.maximo, 'var(--apertado)')}${zona(f.maximo, fim, 'var(--passou)')}</div>
    ${rot(0, f.bom, 'ÓTIMO')}${rot(f.bom, f.medio, 'BOM')}${rot(f.medio, f.maximo, 'APERTADO')}${rot(f.maximo, fim, 'PASSOU')}
    ${lim && lim !== f.maximo && lim < fim ? `<div class="mk meu" style="left:${p(lim)}%" title="seu limite ${R(lim)}"></div>` : ''}
    <div class="ptr" style="left:${p(l.valor)}%"><span ${corPtr ? `style="background:${corPtr};color:${['nao', 'evite'].includes(k) ? '#fff' : '#0b0d0f'}"` : ''}>${K(l.valor)}</span><i></i></div></div>`;
}

function proximos(lotes, pg) {
  const fv = prefs.favs(), atual = pg ? pg.lote : 0;
  const lista = lotes.filter(l => !fechado(l.status) && l.lote > atual && (fv.has(l.lote) || ['vale', 'limite'].includes(decidir(l, prefs).k))).slice(0, 5);
  if (!lista.length) return '<div class="peq mut2" style="padding:6px 0">Nenhum carro bom pela frente (pelo preço atual).</div>';
  return lista.map(l => { const d = decidir(l, prefs), lim = limiteDe(l, prefs).v;
    return `<div class="prox-item" data-lote="${l.lote}"><span class="n">${fv.has(l.lote) ? '★' : ''}${l.lote}</span>
      <span class="nome">${esc(nomeCurto(l))} <span class="mut2">${esc((l.ano || '').slice(-4))}</span></span>
      <span class="marca-status k-${d.k}">${d.k === 'vale' ? 'vale' : 'no limite'}</span>
      <span class="lim">até ${K(lim)}${pg ? ` · ~${Math.max(1, Math.round((l.lote - atual) * 1.6))} min` : ''}</span></div>`; }).join('');
}

function meuCarro(lotes, pg) {
  const atual = pg ? pg.lote : 0;
  const prox = [...prefs.favs()].filter(n => n > atual).sort((a, b) => a - b).map(n => lotes.find(l => l.lote === n)).filter(l => l && !fechado(l.status))[0];
  const geral = prefs.pctGeral != null ? `Seu limite geral: FIPE −${prefs.pctGeral}% (já com custos). ` : '';
  return geral + (prox ? `★ Seu próximo carro: <b>${prox.lote} ${esc(nomeCurto(prox))}</b>${pg ? ` · faltam ${prox.lote - atual} lotes (~${Math.max(1, Math.round((prox.lote - atual) * 1.6))} min)` : ''}`
    : '<span class="mut2">Marque com ☆ os carros que você quer: o painel avisa quando estiverem chegando.</span>');
}

// ================= gaveta de detalhes =================
function gaveta(l) {
  if (!l) return '<button class="btn btn-fant" data-acao="fechar">Fechar ✕</button><p class="mut">Nenhum carro selecionado.</p>';
  const f = l.faixa || {}, lim = limiteDe(l, prefs), d = decidir(l, prefs);
  const lin = (a, b) => b == null || b === '' ? '' : `<div class="lin"><span>${a}</span><span>${b}</span></div>`;
  const origem = { planilha: 'planilha', ia: 'IA', auto: 'regras da planilha (automática)', manual: 'corrigida por você', fipe: 'só estimativa FIPE', sem: 'sem análise' }[l.origem] || l.origem;
  const rs = riscos(l).concat(l.alertas || []).filter((x, i, a) => a.indexOf(x) === i);
  return `<div style="display:flex;justify-content:space-between;align-items:center"><span class="titulo-secao">Lote ${l.lote}</span><button class="btn btn-fant btn-p" data-acao="fechar">Fechar ✕</button></div>
    <h2 style="margin-top:6px">${esc(f.nome || l.titulo)} <small class="mut2">${esc(l.ano)}</small></h2>
    <div class="decisao k-${d.k}" style="margin-top:12px"><div class="palavra">${esc(d.t)}</div><div class="motivo">${esc(d.s)}</div></div>
    ${rs.length ? `<h4 class="titulo-secao">Atenção</h4><ul class="atencao">${rs.map(x => `<li>${esc(x)}</li>`).join('')}</ul>` : ''}
    <h4 class="titulo-secao">Quanto paga</h4>
    ${lin('Lance', R(l.valor) + (l.tem_lance ? '' : ' (inicial)'))}
    ${lin('Se ganhar com esse lance', R(totalSeGanhar(l.valor, l)))}
    ${lin('Limite usado', lim.v ? R(lim.v) + ' · ' + esc(lim.origem) : '—')}
    ${lin('No limite, paga no máximo', lim.v ? R(totalSeGanhar(lim.v, l)) : '—')}
    ${lin('Ótimo até · bom até', f.bom ? R(f.bom) + ' · ' + R(f.medio) : '—')}
    ${lin('Taxa do lote', R(taxaDe(l)))}${lin('Logística', logDe(l) ? `${+(logDe(l) * 100).toFixed(1)}% do lance · ${R((l.valor || 0) * logDe(l))} neste lance` : `não informada · <a href="/analises.html?leilao=${S.leilao}&lote=${l.lote}" target="_blank" rel="noopener">colocar o %</a>`)}${lin('Desconto por ser de leilão', f.desconto ? Math.round(f.desconto * 100) + '%' : '—')}
    <p class="xpeq mut2">Total = lance + comissão de 5% + logística (se houver) + taxa do lote. Não entram frete, transferência nem reparo.</p>
    <h4 class="titulo-secao">Preço de referência</h4>
    ${lin('FIPE', R(f.fipe))}${f.modelo_fipe ? lin('Versão FIPE', esc(f.modelo_fipe)) : ''}
    <h4 class="titulo-secao">Mercado (OLX no RJ)</h4>
    ${blocoMercado(l.mercado, S.leilao, l.lote, l.titulo, f.nome, l.ano)}
    <h4 class="titulo-secao">Carro</h4>
    ${lin('Nota', f.nota != null ? f.nota + ' de 10' : '—')}${lin('Quilometragem', f.km ? Number(f.km).toLocaleString('pt-BR') + ' km' : 'não informada')}
    ${lin('Documento', esc(f.documento))}${lin('Revenda', esc(f.revenda))}${lin('Pátio', esc(f.patio))}${lin('Análise', esc(origem))}
    ${f.defeitos ? `<h4 class="titulo-secao">Defeitos declarados</h4><p class="peq">${esc(f.defeitos)}</p>` : ''}
    ${f.opiniao ? `<h4 class="titulo-secao">Opinião</h4><p class="peq">${esc(f.opiniao)}</p>` : ''}
    ${f.chines ? `<h4 class="titulo-secao">Risco de desvalorizar (carros chineses)</h4><p class="peq">${esc(f.chines)}</p>` : ''}
    ${analisando(l)}
    <div class="card-acoes" style="margin-top:16px">
      <a class="btn btn-p" href="${siteLote(l.lote)}" target="_blank" rel="noopener">Ficha no site ↗</a>
      <a class="btn btn-p" href="/analises?leilao=${S.leilao}&lote=${l.lote}" target="analises">Corrigir a análise</a>
      ${podeAnalisar(l) ? `<button class="btn btn-p" data-acao="analisar" data-lote="${l.lote}">Analisar este lote</button>` : ''}
    </div>`;
}
function abrirGaveta(n) {
  // a MESMA ficha da página Análises (tudo: conta, versão FIPE, corrigir campos, análise profunda, fotos…)
  gavetaLote = n; const g = $('#gaveta');
  g.classList.add('aberta', 'gaveta-ficha');
  g.innerHTML = `<iframe class="ficha-frame" title="Ficha do lote ${n}" src="/analises.html?leilao=${encodeURIComponent(S.leilao)}&lote=${n}&embed=1"></iframe>`;
  esquecer(); desenhar();
}
function fecharGaveta() { const g = $('#gaveta'); g.classList.remove('aberta', 'gaveta-ficha'); g.innerHTML = ''; gavetaLote = null; }
window.addEventListener('message', e => { if (e.origin === location.origin && e.data === 'fechar-ficha') fecharGaveta(); });

// ================= meu limite =================
function limitePop(n, alvo) {
  const l = cenaAtual && cenaAtual.lotes.find(x => x.lote === n); if (!l) return;
  const f = l.faixa || {}, taxa = taxaDe(l), lg = logDe(l), atual = limiteDe(l, prefs).v || 0;
  const pctAtual = f.fipe && atual ? Math.round((1 - (atual * (1 + COMISSAO) + taxa) / f.fipe) * 100) : 20;
  const p = $('#limPop'), r = alvo.getBoundingClientRect();
  p.innerHTML = `<b>Meu limite · lote ${n}</b> <span class="mut peq">FIPE ${R(f.fipe)}</span>
    <div style="margin-top:10px"><label class="check"><input type="radio" name="limModo" value="pct" checked> Desconto sobre a FIPE</label>
      <input id="limPct" class="campo-txt" type="number" step="1" min="0" max="90" value="${pctAtual}" style="width:70px"> %</div>
    <div style="margin-top:6px"><label class="check"><input type="radio" name="limModo" value="rs"> Lance máximo</label>
      R$ <input id="limRs" class="campo-txt" type="number" step="500" value="${Math.round(atual)}" style="width:120px"></div>
    <div id="limConta" class="cartao-2 peq" style="margin:12px 0;line-height:1.7"></div>
    <label class="check peq"><input type="checkbox" id="limTodos"> usar este % para todos os carros</label>
    <div class="card-acoes" style="margin-top:10px"><button class="btn btn-pri btn-p" id="limOk">Salvar</button><button class="btn btn-p" id="limLimpa">Usar o da análise</button></div>`;
  p.hidden = false; p.style.left = Math.max(8, Math.min(innerWidth - 400, r.left)) + 'px'; p.style.top = Math.max(8, Math.min(innerHeight - 340, r.bottom + 6)) + 'px';
  const modo = () => p.querySelector('input[name=limModo]:checked').value;
  const lance = () => modo() === 'pct' ? lanceDoPct(f, +$('#limPct').value) : +$('#limRs').value;
  const conta = () => {
    const v = lance() || 0, com = v * COMISSAO, lgv = v * lg, tot = v + com + lgv + taxa;
    $('#limConta').innerHTML = `Lance máximo <b>${R(v)}</b><br>+ comissão 5%: ${R(com)}${lg ? `<br>+ logística ${+(lg * 100).toFixed(1)}%: ${R(lgv)}` : ''}<br>+ taxa do lote: ${R(taxa)}<br>= <b>total que você paga: ${R(tot)}</b>${f.fipe ? ` <span class="mut">(${Math.round((1 - tot / f.fipe) * 100)}% abaixo da FIPE)</span>` : ''}`;
    if (modo() === 'pct') $('#limRs').value = Math.round(v); else if (f.fipe) $('#limPct').value = Math.round((1 - tot / f.fipe) * 100);
  };
  p.querySelectorAll('input').forEach(i => i.oninput = conta);
  $('#limPct').onfocus = () => { p.querySelector('input[value=pct]').checked = true; conta(); };
  $('#limRs').onfocus = () => { p.querySelector('input[value=rs]').checked = true; conta(); };
  conta(); $('#limPct').focus();
  $('#limOk').onclick = () => {
    const v = lance();
    if ($('#limTodos').checked && modo() === 'pct') { prefs.salvarPctGeral(+$('#limPct').value); prefs.limparLimite(n); }
    else if (v > 0) prefs.salvarLimite(n, v, modo() === 'pct' ? +$('#limPct').value : null);
    p.hidden = true; esquecer(); desenhar();
  };
  $('#limLimpa').onclick = () => { prefs.limparLimite(n, $('#limTodos').checked); p.hidden = true; esquecer(); desenhar(); };
}

// ================= ações =================
async function analisarLote(n) {
  try { const st = await api(`/api/ia?leilao=${S.leilao}&lote=${n}`); estado.ia = Object.assign({}, estado.ia, { [n]: st }); esquecer(); desenhar(); }
  catch (e) { toast('Não consegui falar com o servidor.'); return; }
  toast(`Analisando o lote ${n}, etapa por etapa…`);
  const vigia = setInterval(async () => { await carregarEstado(); const st = stIA(n);
    if (!st || st.estado !== 'gerando') { clearInterval(vigia); if (st) toast(`Lote ${n}: ${esc(st.msg)}.`); } }, 3000);
}

function montarIrPara(ind) {
  const sel = $('#irPara'); sel.hidden = S.ao_vivo || pelo_site() || !Object.keys(ind).length;
  const ops = Object.entries(ind).map(([n, t]) => [+n, t]).sort((a, b) => a[0] - b[0]).map(([n, t]) => {
    const l = estado.lotes.find(x => x.lote === n); return `<option value="${Math.max(0, t - 2)}">Lote ${n} · ${esc(l ? nomeCurto(l) : '')}</option>`; }).join('');
  if (pintar('#irPara', `<option value="">Ir para o lote…</option>${ops}`)) sel.value = '';
}

function tituloAba(pg) {
  const d = pg ? decidir(pg, prefs) : null;
  document.title = pg ? `${pg.lote} ${nomeCurto(pg)} · ${d.k === 'vale' ? '+' + K(limiteDe(pg, prefs).v - pg.valor) : d.t}` : 'Leilão';
  const cor = { vale: '#2fa866', limite: '#e0a526', nao: '#d9473f', evite: '#9b2c5c' }[d && d.k] || '#6f7881';
  const c = document.createElement('canvas'); c.width = c.height = 32; const g = c.getContext('2d');
  g.fillStyle = cor; g.beginPath(); g.arc(16, 16, 13, 0, 7); g.fill(); $('#favicon').href = c.toDataURL();
}

function relogio() {
  const el = $('#atraso'); $('#btnAoVivo').hidden = !S.ao_vivo || player.seguindo || pelo_site();
  if (pelo_site()) { $('#estadoVideo').textContent = '· seguindo o site do leiloeiro'; el.textContent = ''; return; }
  if (S.ao_vivo) {
    const T = player.hora(); $('#estadoVideo').textContent = '· seguindo o vídeo';
    if (!T) { el.textContent = ''; return; }
    const s = Math.max(0, Math.round(Date.now() / 1000 - T));
    el.textContent = player.seguindo ? `vídeo ${s} s atrás da transmissão` : `vídeo em ${hhmmss(T)}`;
  } else {
    const t = player.tempo(); $('#estadoVideo').textContent = '· seguindo o vídeo';
    if (t != null) { el.textContent = new Date(t * 1000).toISOString().slice(11, 19); sessao.ponto(t); }
  }
}

// fala do leiloeiro (complemento; a transcrição só liga quando a caixa está aberta)
async function lerFala() {
  if (!fala.aberta() || pelo_site()) return;
  const T = player.hora(estado && estado.gravacao && estado.gravacao.inicio); if (!T) return;
  try {
    const f = await api(`/api/fala?ts=${T.toFixed(1)}&video=${S.ao_vivo ? '' : S.video}&voltado=${!S.ao_vivo || !player.seguindo ? 1 : 0}`);
    pintar('#falaCab', `${hhmmss(T)}${f.modelo ? ' · ' + esc(f.modelo) : ' · ligando a transcrição…'}${f.erro ? ' · ' + esc(f.erro) : ''}`);
    const marca = s => esc(s).replace(/(lote[\s,.:]+(?:n[úu]mero[\s,.:]+)?(?:\d{1,3}|[a-zà-ú]+(?:\s+e\s+[a-zà-ú]+)*))/gi, '<mark>$1</mark>');
    const box = $('#falaLinhas'), noFim = box.scrollHeight - box.scrollTop - box.clientHeight < 24;
    if (pintar('#falaLinhas', f.linhas.slice(-4).map(x => `<div><span class="hora">${hhmmss(x.ts)}</span>${marca(x.txt)}</div>`).join('') || '<div class="mut2">aguardando falas…</div>') && noFim) box.scrollTop = box.scrollHeight;
  } catch (e) {}
}

function pintarSom() { $('#btnSom').textContent = som.ligado() ? 'Som ligado' : 'Som desligado'; }

// ================= ciclo de vida =================
function abrirPlayer() {
  player.aoMudarSeguir = () => relogio();
  if (pelo_site()) player.abrirPagina(S.transmissao, null);
  else if (S.ao_vivo) player.abrirLive(S.video); else player.abrirGravacao(S.video, S.t || 0);
}

export function abrirPainel(sess, aoTrocar) {
  S = Object.assign({}, sess); trocar = aoTrocar; estado = null; cenaSrv = null; okCena = 0; esquecer();
  sessao.gravar(S); prefs = prefsDo(S.leilao);
  history.replaceState(null, '', pelo_site() ? `/?leilao=${S.leilao}&site=1` : `/?leilao=${S.leilao}&video=${S.video}`);
  $('#assistente').hidden = true; $('#painel').hidden = false;
  $('#lnkAnalises').href = '/analises?leilao=' + S.leilao;
  $('#fala').hidden = !fala.aberta() || pelo_site(); $('#btnFala').hidden = pelo_site(); pintarSom();
  pintar('#card', '<div class="card cartao vazio">Abrindo o vídeo…</div>');
  player = player || new Player($('#player'));
  abrirPlayer();
  loops.forEach(clearInterval);
  let n = 0;
  loops = [setInterval(lerCena, 1000), setInterval(relogio, 1000), setInterval(lerFala, 2000),
           setInterval(() => { if (++n % (S.ao_vivo || pelo_site() ? 1 : 5) === 0) carregarEstado(); }, 2000)];
  carregarEstado();
}

// ---------- cliques ----------
// pointerdown (e não click): o card é redesenhado quando o lance muda; um clique "apertou num, soltou no outro" se perderia
document.addEventListener('pointerdown', e => {
  if ($('#painel').hidden || e.button !== 0 || e.target.closest('a')) return;
  const fav = e.target.closest('[data-fav]'); if (fav) { e.stopPropagation(); prefs.alternarFav(+fav.dataset.fav); esquecer(); desenhar(); return; }
  const ac = e.target.closest('[data-acao]');
  if (ac) { const a = ac.dataset.acao, n = +ac.dataset.lote;
    if (a === 'detalhes') abrirGaveta(n); else if (a === 'fechar') fecharGaveta(); else if (a === 'limite') limitePop(n, ac); else if (a === 'analisar') analisarLote(n);
    return; }
  const ia = e.target.closest('[data-preco-ia]'); if (ia) { pedirPrecoIA(ia, () => { esquecer(); carregarEstado(); }); return; }
  if (!e.target.closest('#limPop')) $('#limPop').hidden = true;
  const item = e.target.closest('.prox-item'); if (item) abrirGaveta(+item.dataset.lote);
});
document.addEventListener('keydown', e => { if (e.key === 'Escape') { fecharGaveta(); $('#limPop').hidden = true; } });
$('#btnTrocar').onclick = () => { loops.forEach(clearInterval); loops = []; if (player) player.destruir(); fecharGaveta(); trocar(); };
$('#btnAoVivo').onclick = () => player.irAoVivo();
$('#irPara').onchange = e => { if (e.target.value) { cenaSrv = null; player.irPara(+e.target.value); } };
$('#btnFala').onclick = () => { $('#fala').hidden = !fala.alternar(); };
$('#btnSom').onclick = () => { if (som.alternar()) { bip(660); if (window.Notification && Notification.permission === 'default') Notification.requestPermission(); } pintarSom(); };
enquantoFora(() => cenaAtual, () => prefs);
