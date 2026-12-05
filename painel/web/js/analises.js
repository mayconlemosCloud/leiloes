// Página ANÁLISES: conferir / corrigir / pedir a análise de cada lote do leilão (nada roda sozinho: só quando você clica).
import { $, R, K, api, esc, pct, toast, guardado, linkOlx, blocoMercado, pedirPrecoIA, urlSegura } from './util.js';
import { temDitado, gravando, ditar, pararDitado } from './ditado.js';
const rascunho = {};          // lote -> texto da caixa "Conferir de novo" (a ficha redesenha sozinha; o texto não se perde)

const q = new URLSearchParams(location.search);
let lid = q.get('leilao') || (guardado.ler('sessao') || {}).leilao || '';
let dados = [], campos = {}, premissas = {}, andamento = {}, ordem = { c: 'lote', d: 1 }, aberto = q.get('lote') ? +q.get('lote') : null;
let filtro = '', mais = guardado.ler('analises:mais', false);
// ?embed=1: a página vira só a ficha do lote (o botão Detalhes do painel abre isto dentro dele: a mesma ficha, tudo igual)
const EMBED = q.get('embed') === '1';
if (EMBED) document.body.classList.add('embed');

const ORIGEM = { ia: 'IA', planilha: 'planilha', manual: 'você', fipe: 'só estimativa FIPE', sem: 'sem análise', auto: 'por regras' };
const completa = r => !['sem', 'fipe'].includes(r.origem);
const passou = r => r.encerrado;

// ---------- colunas: poucas por padrão, o resto em "mais colunas" ----------
// quando o lote foi analisado/mudado por último (regras, correção ou análise completa da IA)
function quandoCel(r) {
  if (!r.ultima) return '<span class="mut2">—</span>';
  const d = new Date(r.ultima * 1000), hoje = new Date().toDateString() === d.toDateString();
  const h = d.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });
  const quem = r.ia_quando && r.ia_quando >= (r.atualizado || 0) ? 'IA completa' : 'regras/correção';
  return `<b>${hoje ? h : d.toLocaleDateString('pt-BR', { day: '2-digit', month: '2-digit' }) + ' ' + h}</b><div class="sub">${quem}</div>`;
}
const COLS = [
  { k: 'favorito', t: '★', cel: r => estrela(r) },
  { k: 'acao', t: '', cel: r => acao(r) },
  { k: 'lote', t: 'Lote', n: 1, cel: r => r.lote >= 1000 ? '<span class="mut" title="o leiloeiro ainda não numerou este lote">s/ nº</span>' : `<b>${r.lote}</b>` },
  { k: 'carro', t: 'Carro', cel: r => `<div class="carro"><b>${esc(r.carro || r.titulo)}</b><div class="sub">${esc(r.titulo)} · ${esc(r.ano_site || '')}</div></div>` },
  { k: 'nota', t: 'Nota', n: 1, cel: r => r.nota ?? '<span class="mut2">—</span>' },
  { k: 'fipe', t: 'FIPE', n: 1, cel: r => R(r.fipe) },
  { k: 'lance_maximo', t: 'Máximo', n: 1, cel: r => r.lance_maximo ? `<b>${R(r.lance_maximo)}</b><div class="faixa-mini">ótimo ${K(r.lance_bom)} · bom ${K(r.lance_medio)}</div>` : '<span class="mut2">—</span>' },
  { k: 'situacao', t: 'Situação', cel: r => situacao(r) },
  { k: 'ultima', t: 'Analisado', n: 1, cel: r => quandoCel(r) },
  { k: 'alertas', t: 'Conferir', cel: r => r.alertas.length ? `<div class="alerta-cel"><b>⚠ ${r.alertas.length}</b>${esc(r.alertas[0])}${r.alertas.length > 1 ? ' …' : ''}</div>` : '<span class="mut2">ok</span>' },
  { k: 'modelo_fipe', t: 'Versão FIPE', extra: 1, cel: r => `<span class="txt">${esc(r.modelo_fipe || '')}${r.modelo_fipe ? (r.fipe_confere === false ? ' ⚠' : ' ✓') : ''}</span>` },
  { k: 'perfil_desconto', t: 'Perfil', extra: 1, cel: r => completa(r) ? esc((r.perfil_desconto || '').replace('Desconto – ', '')) : '' },
  { k: 'exposicao_chineses', t: 'Chineses', extra: 1, cel: r => esc(r.exposicao_chineses || '') + (/^s/i.test(r.ja_caindo || '') ? ' · caindo' : '') },
  { k: 'desconto_aplicado', t: 'Desconto', n: 1, extra: 1, cel: r => r.origem !== 'sem' && r.desconto_aplicado != null ? pct(r.desconto_aplicado) : '—' },
  { k: 'taxa', t: 'Taxa', n: 1, extra: 1, cel: r => R(r.taxa) },
  { k: 'pct', t: 'Máx/FIPE', n: 1, extra: 1, cel: r => r.pct ? pct(r.pct) : '—' },
  { k: 'defeitos', t: 'Defeitos', extra: 1, cel: r => `<div class="txt">${esc(r.defeitos || '')}</div>` },
  { k: 'documento', t: 'Documento', extra: 1, cel: r => `<div class="txt">${esc(r.documento || '')}</div>` },
  { k: 'origem', t: 'Quem analisou', extra: 1, cel: r => `<span class="mut">${ORIGEM[r.origem] || r.origem}</span>` },
];

const estrela = r => `<button class="estrela ${r.favorito ? 'on' : ''}" data-fav="${r.lote}" title="${r.favorito ? 'Tirar dos favoritos' : 'Pôr nos favoritos'}">${r.favorito ? '★' : '☆'}</button>`;
async function marcarFavorito(n) {
  const r = dados.find(x => x.lote === n); if (!r) return;
  const res = await api(`/api/favorito?leilao=${lid}&lote=${n}&sim=${r.favorito ? 0 : 1}`);
  if (res.erro) { toast('⚠ ' + esc(res.erro)); return; }
  r.favorito = res.favorito; desenhar(); if (aberto === n) abrir(n);
}

function situacao(r) {
  const st = (r.status || '').toLowerCase();
  if (!passou(r)) return `<span class="mut">${esc(st)}</span>${r.tem_lance ? `<div class="faixa-mini">lance ${K(r.valor)}</div>` : ''}`;
  if (!r.tem_lance) return `<span class="mut">${esc(st)}</span>`;
  const dentro = r.lance_maximo && r.valor <= r.lance_maximo;
  return `<span class="${r.lance_maximo ? (dentro ? 'res-ok' : 'res-caro') : ''}">${esc(st)} ${K(r.valor)}</span>${r.lance_maximo ? `<div class="faixa-mini">${dentro ? 'dentro do limite' : 'acima do limite'}</div>` : ''}`;
}

const ICONE = { ok: 'ok', erro: 'erro', andando: 'andando' };
function passosHtml(st, completo) {
  if (!st) return '';
  if (!st.passos || !st.passos.length) return st.estado === 'gerando' ? `<div class="passos"><div class="andando">${esc(st.msg || 'na fila')}</div></div>` : '';
  return `<div class="passos">${st.passos.map(p => `<div class="${ICONE[p.estado] || ''}">${esc(p.nome)}${completo && p.msg ? ` <span class="msg">— ${esc(p.msg)}</span>` : p.estado === 'erro' ? ` <span class="msg">(${esc(p.msg).slice(0, 60)})</span>` : ''}</div>`).join('')}
    ${st.estado !== 'gerando' ? `<div><b>${esc(st.msg)}</b></div>` : ''}</div>`;
}
function acao(r) {
  const st = andamento[r.lote];
  if (st && st.estado === 'gerando') return st.fila ? `<span class="na-fila">na fila · ${st.fila}º</span>` : `<div class="analisando">analisando…</div>${passosHtml(st)}`;
  // terminou há pouco: mostra o resultado na própria linha
  const recente = st && st.quando && Date.now() / 1000 - st.quando < 1800;
  const fim = recente ? (st.estado === 'erro' ? `<div class="res-erro">não analisou: ${esc(st.msg).slice(0, 80)}</div>`
    : /faltou/.test(st.msg || '') ? `<div class="res-aviso">${esc(st.msg)}</div>` : '<div class="res-ok">analisado</div>') : '';
  const incompleta = r.origem === 'auto' && (!r.gravidade || !r.fipe);      // vale também depois de reiniciar o servidor
  const falhou = (recente && (st.estado === 'erro' || /faltou/.test(st.msg || ''))) || incompleta;
  if (incompleta && !fim) return `<div class="res-aviso">faltou: ${[!r.fipe && 'FIPE', !r.gravidade && 'ficha do lote'].filter(Boolean).join(', ')}</div>`
    + `<button class="btn btn-p" data-ia="${r.lote}" title="Roda a análise deste lote de novo">Tentar de novo</button>`;
  if (falhou) return fim + `<button class="btn btn-p" data-ia="${r.lote}" title="Roda a análise deste lote de novo">Tentar de novo</button>`;
  if (completa(r)) return fim;
  return fim + `<button class="btn btn-p" data-ia="${r.lote}" title="Lê a ficha do lote e a FIPE e grava a análise no banco, etapa por etapa">Analisar</button>`;
}

// ---------- dados ----------
async function carregar() {
  const lb = await api('/api/leiloes');
  $('#leilao').innerHTML = (lid ? '' : '<option value="">escolha o leilão…</option>') + lb.leiloes.map(l =>
    `<option value="${l.id}">${esc(l.nome || 'Leilão ' + l.id)} · ${l.lotes} lotes · ${l.analisados} analisados</option>`).join('');
  $('#leilao').value = lid;
  $('#voltar').href = lid ? '/' : '/';
  if (!lid) { $('#tb').innerHTML = '<tr><td class="mut" style="padding:24px">Escolha no topo qual leilão você quer ver.</td></tr>'; return; }
  const [t, c] = await Promise.all([api('/api/analise/tabela?leilao=' + lid), campos.carro ? null : api('/api/analise/campos')]);
  if (c) { campos = c.campos; premissas = c.premissas; }
  andamento = t.andamento || {};
  dados = t.lotes.map(r => Object.assign(r, { pct: r.lance_maximo && r.fipe ? r.lance_maximo / r.fipe : null }));
  const f = t.fila;
  const imp = t.importando && !/^pronto/.test(t.importando) ? `<span>${esc(t.importando)}</span>` : '';
  const barra = f ? `<span class="progresso" title="${f.erros ? esc(f.msg) : ''}">
      <span class="barra"><i style="width:${f.total ? Math.round(f.feitos / f.total * 100) : 100}%"></i></span>
      ${f.rodando ? `analisando <b>${f.feitos}</b> de <b>${f.total}</b>${f.atual ? ` · agora: lote ${f.atual}` : ''}` : `análise pronta: <b>${f.total}</b> lotes`}
      ${f.erros ? ` · <span class="res-aviso">${f.erros} com falta</span>` : ''}</span>` : '';
  const nFaltou = dados.filter(r => r.origem === 'auto' && (!r.gravidade || !r.fipe)).length;
  const tentar = (!f || !f.rodando) && nFaltou ? `<button class="btn btn-p" id="tentarFalhas">Tentar de novo os ${nFaltou} que faltaram</button>` : '';
  const pf = t.profunda;
  const filaTxt = pf && pf.total ? `<span class="progresso" title="${pf.erros ? esc(pf.msg) : ''}">
      <span class="barra"><i style="width:${Math.round(pf.feitos / pf.total * 100)}%"></i></span>
      ${pf.rodando ? `IA completa: <b>${pf.feitos}</b> de <b>${pf.total}</b> favoritos${pf.atual ? ` · agora: lote ${pf.atual}` : ''}` : `IA completa pronta: <b>${pf.total}</b> favoritos`}
      ${pf.erros ? ` · <span class="res-aviso">${pf.erros} com erro</span>` : ''}</span>` : '';
  const av = (pf && pf.avulsos) || [];
  const avTxt = av.length ? `<span class="progresso">⏳ IA completa ${av.length > 1 ? 'nos lotes' : 'no lote'} <b>${av.join(', ')}</b> (lendo o site e analisando: 2 a 6 min cada)</span>` : '';
  const prof = [filaTxt, avTxt].filter(Boolean).join(' · ');
  // terminou algum que estava rodando: avisa
  const antes = window.__iaRodando || [];
  const agora = [...av, ...(pf && pf.rodando && pf.atual ? [pf.atual] : [])];
  antes.filter(n => !agora.includes(n)).forEach(n => { toast(`✅ Análise completa do lote ${n} pronta.`, 12000); delete iaCache[n]; if (aberto === n) lerIA(n); });
  window.__iaRodando = agora;
  if (pf && (pf.rodando || av.length) && aberto != null && iaCache[aberto]) lerIA(aberto);
  $('#status').innerHTML = [imp, barra, prof, tentar].filter(Boolean).join(' · ');
  $('#usarIA').checked = !!(t.ia && t.ia.ligada);
  desenhar();
  if (aberto != null && !$('#gaveta').contains(document.activeElement)) abrir(aberto);
}

function desenhar() {
  const visiveis = COLS.filter(c => mais || !c.extra);
  const n = fn => dados.filter(fn).length;
  const kpis = [['', 'Todos', dados.length], ['fav', '★ Favoritos', n(r => r.favorito)], ['alerta', 'Para conferir', n(r => r.alertas.length && !passou(r))], ['falta', 'Sem análise completa', n(r => !completa(r))],
    ['auto', 'Por regras', n(r => r.origem === 'auto')], ['planilha', 'Planilha', n(r => r.origem === 'planilha')], ['ia', 'IA', n(r => r.origem === 'ia')],
    ['manual', 'Corrigidas', n(r => r.origem === 'manual')], ['abertos', 'Ainda abertos', n(r => !passou(r))]];
  $('#kpis').innerHTML = kpis.map(([k, t, v]) => `<button class="chip ${filtro === k ? 'on' : ''}" data-k="${k}">${t} <b>${v}</b></button>`).join('');
  const busca = $('#fBusca').value.trim().toLowerCase();
  const pass = { fav: r => r.favorito, alerta: r => r.alertas.length && !passou(r), falta: r => !completa(r), abertos: r => !passou(r) }[filtro] || (filtro ? r => r.origem === filtro : () => true);
  let ls = dados.filter(r => pass(r) && (!$('#fCarros').checked || r.veiculo === 'carro') && (!busca || ((r.carro || '') + ' ' + r.titulo).toLowerCase().includes(busca)));
  ls.sort((a, b) => { const x = a[ordem.c] ?? -1e12, y = b[ordem.c] ?? -1e12; return (x > y ? 1 : x < y ? -1 : a.lote - b.lote) * ordem.d; });
  $('#th').innerHTML = `<tr>${visiveis.map(c => `<th data-o="${c.k}" class="${c.n ? 'n' : ''}">${c.t}${ordem.c === c.k ? (ordem.d > 0 ? ' ↑' : ' ↓') : ''}</th>`).join('')}</tr>`;
  const linha = (r, fav) => `<tr data-l="${r.lote}" class="${passou(r) ? 'passado' : ''}${fav ? ' linha-fav' : ''}">${visiveis.map(c => `<td class="${c.n ? 'n' : ''}">${c.cel(r)}</td>`).join('')}</tr>`;
  // favoritos agrupados no topo (continuam também na lista normal, abaixo)
  const favs = filtro === 'fav' ? [] : ls.filter(r => r.favorito);
  const grupo = (t, q) => `<tr class="grupo"><td colspan="${visiveis.length}">${t} <span class="mut2">${q}</span></td></tr>`;
  $('#tb').innerHTML = (favs.length ? grupo('★ Favoritos', favs.length + ' lote(s)') + favs.map(r => linha(r, true)).join('') + grupo('Todos os lotes', ls.length) : '')
    + (ls.map(r => linha(r)).join('') || `<tr><td colspan="${visiveis.length}" class="mut" style="padding:20px">Nenhum lote com esse filtro.</td></tr>`);
  $('#maisCol').textContent = mais ? 'Menos colunas' : 'Mais colunas';
}

// ---------- gaveta: conferir / corrigir / refazer ----------
const OPCOES = { exposicao_chineses: ['Alta', 'Média', 'Baixa'], revenda: ['Alta', 'Média', 'Baixa'], ja_caindo: ['Sim', 'Não'],
                 gravidade: ['Bom', 'Leve', 'Mecânico/elétrico', 'Estrutural', 'Grave (motor)'] };
function campoHtml(k, v) {
  const { coluna: titulo, tipo, explicacao: ajuda } = campos[k];
  let input;
  if (k === 'perfil_desconto') input = `<select name="${k}">${Object.keys(premissas.perfis).map(p => `<option ${p === v ? 'selected' : ''}>${esc(p)}</option>`).join('')}</select>`;
  else if (OPCOES[k]) input = `<select name="${k}"><option></option>${OPCOES[k].map(p => `<option ${p === v ? 'selected' : ''}>${p}</option>`).join('')}</select>`;
  else if (['opiniao', 'defeitos', 'chineses_texto'].includes(k)) input = `<textarea name="${k}" rows="3">${esc(v ?? '')}</textarea>`;
  else input = `<input class="campo-txt" name="${k}" value="${esc(v ?? '')}" ${tipo === 'numero' ? 'inputmode="decimal"' : ''}>`;
  return `<label class="campo"><span title="${esc(ajuda)}">${esc(titulo)}</span>${input}</label>`;
}
const lin = (a, b) => `<div class="lin"><span>${a}</span><span class="num">${b}</span></div>`;
const paga = (v, r) => v ? R(v * (1.05 + (r.logistica || 0) / 100) + (r.taxa ?? 2350)) : '—';

// seções que abrem e fecham; a ficha lembra quais você deixou abertas
const SEC_PADRAO = { ia: true, defeitos: true, mercado: false, conta: false, visita: false, corrigir: false };
const secAberta = k => { const s = guardado.ler('ficha:secoes', null) || {}; return k in s ? s[k] : SEC_PADRAO[k]; };
const secao = (k, titulo, dica, corpo) => `<details class="sec" data-sec="${k}" ${secAberta(k) ? 'open' : ''}>
    <summary><span>${titulo}</span><span class="dica">${dica || ''}</span></summary><div class="sec-corpo">${corpo}</div></details>`;

const RISCO = { baixo: 'risco baixo', medio: 'risco médio', alto: 'risco alto' };
const itemP = i => `<li class="${i.risco ? 'r-' + i.risco : ''}" title="${i.risco ? RISCO[i.risco] : ''}">${esc(i.txt)}${i.extra ? `<small>${esc(i.extra)}</small>` : ''}</li>`;
const secP = (r, titulo) => ((r.parecer || {}).secoes || []).find(s => s.titulo === titulo) || { itens: [] };
const listaP = (r, ...titulos) => titulos.map(t => secP(r, t).itens).flat();

function resumoHtml(r) {
  const p = r.parecer, st = andamento[r.lote];
  const ver = p ? p.veredito : { tom: 'atencao', titulo: r.origem === 'sem' ? 'Sem análise ainda' : 'Análise incompleta', texto: 'Clique em "Analisar" para ler a ficha e a FIPE.' };
  const riscos = listaP(r, 'Defeitos declarados', 'Documento e procedência').filter(i => i.risco);
  const n = k => riscos.filter(i => i.risco === k).length;
  const chips = [n('alto') && `<span class="pil r-alto">${n('alto')} risco alto</span>`, n('medio') && `<span class="pil r-medio">${n('medio')} médio</span>`,
    n('baixo') && `<span class="pil r-baixo">${n('baixo')} baixo</span>`, r.alertas.length && `<span class="pil conf">⚠ ${r.alertas.length} para conferir</span>`].filter(Boolean).join('');
  return `<div class="resumo">
    <div class="veredito ${esc(ver.tom)}"><b>${esc(ver.titulo)}${r.nota != null ? ` · nota ${r.nota}` : ''}</b><span class="peq">${esc(ver.texto)}</span></div>
    <div class="faixas">
      <div><small>Ótimo até</small><b>${R(r.lance_bom)}</b><span>paga ${paga(r.lance_bom, r)}</span></div>
      <div><small>Bom até</small><b>${R(r.lance_medio)}</b><span>paga ${paga(r.lance_medio, r)}</span></div>
      <div class="max"><small>Máximo</small><b>${R(r.lance_maximo)}</b><span>paga ${paga(r.lance_maximo, r)}</span></div>
    </div>
    ${chips ? `<div class="pils">${chips}</div>` : ''}
    <div class="resumo-acoes"><button class="btn btn-pri" id="completaTopo" title="IA: ficha, fotos, FIPE, conta e OLX no RJ (comum e de leilão). Substitui a análise. Tem custo.">★ Análise completa</button> <button class="btn" id="furarFila" hidden title="Tira este lote da fila e analisa já; os outros continuam. Tem custo.">▶ Análise completa agora</button></div>
    <div class="resumo-acoes"><button class="btn btn-p" id="deNovo" ${st && st.estado === 'gerando' ? 'disabled' : ''}>${completa(r) ? 'Analisar de novo' : 'Analisar agora'}</button>
      <span class="xpeq mut2">regras da planilha, grátis${$('#usarIA').checked ? ' (+ IA ligada)' : ''}</span></div>
    ${st ? passosHtml(st, true) : ''}
  </div>`;
}

function abrir(n) {
  const r = dados.find(x => x.lote === n); if (!r) return;
  const g = $('#gaveta'), rolagem = aberto === n ? g.scrollTop : 0;
  aberto = n; g.classList.add('aberta');
  const defs = listaP(r, 'Defeitos declarados'), docs = listaP(r, 'Documento e procedência'), visita = listaP(r, 'Na visita, olhe');
  const altos = defs.concat(docs).filter(i => i.risco === 'alto').length;
  const merc = (r.mercado || {}).comum;
  g.innerHTML = `<div class="ficha-topo">
      <span class="xpeq mut">Análise: ${ORIGEM[r.origem] || r.origem}${r.autor ? ' · ' + esc(r.autor) : ''}${r.atualizado ? ' · ' + new Date(r.atualizado * 1000).toLocaleString('pt-BR') : ''}</span>
      <button class="btn btn-fant btn-p" id="fechar">Fechar ✕</button></div>
    <h2 class="ficha-titulo">${estrela(r)} <span>${r.lote >= 1000 ? 'Lote s/ nº' : 'Lote ' + r.lote} · ${esc(r.carro || r.titulo)}</span></h2>
    <div class="peq mut">${esc(r.titulo)} · ${esc(r.ano_site || '')} · ${esc((r.status || '').toLowerCase())} · <a href="${esc(r.link)}" target="_blank" rel="noopener">ficha no site ↗</a></div>
    ${resumoHtml(r)}
    ${secao('ia', 'Análise completa da IA', iaDica(n), `<div id="iaBox">${iaHtml(n)}</div>`)}
    ${secao('defeitos', 'Defeitos e documento', altos ? `${altos} risco alto` : defs.length + docs.length ? 'sem risco alto' : '',
      (defs.length ? `<div class="parecer"><h5>Defeitos declarados</h5><ul>${defs.map(itemP).join('')}</ul></div>` : '<p class="peq mut">Analise o lote para ler os defeitos da ficha.</p>')
      + (docs.length ? `<div class="parecer"><h5>Documento e procedência</h5><ul>${docs.map(itemP).join('')}</ul></div>` : '')
      + (r.alertas.length ? `<div class="parecer"><h5>Para conferir</h5><ul class="atencao">${r.alertas.map(a => `<li>${esc(a)}</li>`).join('')}</ul></div>` : '')
      + (r.parecer ? `<p class="xpeq mut2">● verde = risco baixo · amarelo = médio · vermelho = alto. ${esc(r.parecer.aviso)}</p>` : ''))}
    ${secao('mercado', 'FIPE e mercado', [r.fipe && 'FIPE ' + K(r.fipe), merc && merc.mediana && 'OLX ' + K(merc.mediana)].filter(Boolean).join(' · '),
      `<div class="peq">${r.fipe ? `<b>${R(r.fipe)}</b> · ${esc(r.modelo_fipe || '')}` : '<span class="mut">sem FIPE: sem ela não há lance calculado</span>'}
        <button class="btn btn-p" id="verFipe" style="margin-left:6px">${r.fipe ? 'Trocar versão' : 'Escolher a versão'}</button></div>
      <div id="fipeDet" class="xpeq mut" style="margin-top:4px"></div><div id="fipeOps" class="peq mut"></div>
      <h5 class="sub-tit">Preço de mercado (OLX no RJ)</h5>${blocoMercado(r.mercado, lid, r.lote, r.titulo, r.carro, r.ano_site, r.veiculo === 'moto')}
      ${secP(r, 'Carro e mercado').itens.length ? `<div class="parecer"><h5>Carro e mercado</h5><ul>${secP(r, 'Carro e mercado').itens.map(itemP).join('')}</ul></div>` : ''}`)}
    ${secao('conta', 'Conta detalhada', r.lance_maximo ? 'paga até ' + paga(r.lance_maximo, r) : '',
      `<div class="calc">
        <div class="cartao-2 valor"><small>Desconto</small><b>${r.desconto_aplicado != null ? pct(r.desconto_aplicado) : '—'}</b></div>
        <div class="cartao-2 valor"><small>Valor de leilão</small><b>${R(r.valor_leilao)}</b></div>
        <div class="cartao-2 valor"><small>OLX − desconto</small><b>${R(r.olx_menos_desconto)}</b></div>
        <div class="cartao-2 valor"><small>Taxa do lote</small><b>${R(r.taxa ?? 2350)}</b></div>
        <div class="cartao-2 valor"><small>Logística</small><b>${r.logistica ? r.logistica + '% do lance' : '—'}</b></div>
      </div>
      ${secP(r, 'A conta').itens.length ? `<div class="parecer"><ul>${secP(r, 'A conta').itens.map(itemP).join('')}</ul></div>` : ''}
      <p class="xpeq mut2">Desconto = perfil + chineses (${pct(r.ajuste_chines || 0)}) · máximo = (valor de leilão − taxa) ÷ 1,05 · total a pagar = lance + 5% + taxa + logística (a logística é um valor a mais, não muda os lances), sem frete, transferência ou reparo.</p>`)}
    ${visita.length ? secao('visita', 'Na visita, olhe', visita.length + ' itens', `<div class="parecer"><ul>${visita.map(itemP).join('')}</ul></div>`) : ''}
    ${secao('corrigir', 'Corrigir campos', 'à mão',
      `<form id="form">${Object.keys(campos).map(k => campoHtml(k, r[k])).join('')}</form>
      <div class="card-acoes" style="margin-top:14px"><button class="btn btn-pri" id="salvar">Salvar correção</button>
        ${r.origem !== 'sem' ? '<button class="btn btn-fant" id="apagar">Apagar análise</button>' : ''}</div>`)}`;
  g.scrollTop = rolagem;
  g.querySelectorAll('details.sec').forEach(d => d.ontoggle = () => {
    const s = guardado.ler('ficha:secoes', null) || {}; s[d.dataset.sec] = d.open; guardado.gravar('ficha:secoes', s);
  });
  $('#fechar').onclick = fechar;
  $('#deNovo').onclick = () => analisar(n);
  ligarIA(n);
  $('#salvar').onclick = async () => {
    const corpo = {}; new FormData($('#form')).forEach((v, k) => corpo[k] = v === '' ? null : v);
    const res = await api(`/api/analise?leilao=${lid}&lote=${n}&origem=manual&autor=voc%C3%AA`, { method: 'POST', body: JSON.stringify(corpo) });
    if (res.erro) { toast('⚠ ' + esc(res.erro)); return; }
    toast(`Lote ${n} salvo. Máximo agora: ${R(res.lance_maximo)}`); carregar();
  };
  if (r.fipe && r.modelo_fipe) mostrarFipe(n);
  $('#verFipe').onclick = async () => {
    $('#fipeOps').textContent = 'Buscando as versões na tabela FIPE…';
    const o = await api(`/api/fipe/opcoes?leilao=${lid}&lote=${n}`);
    if (o.erro || !o.opcoes || !o.opcoes.length) { $('#fipeOps').textContent = 'Não achei versões parecidas. Digite a FIPE em "Corrigir campos" e salve.'; return; }
    $('#fipeOps').innerHTML = '<div style="margin-top:6px">Clique na versão certa (✓ = confere com o título do lote):</div>' + o.opcoes.map((x, i) =>
      `<div class="fipe-op"><button class="btn btn-p" data-op="${i}">usar</button><span>${x.confere ? '✓' : '⚠'} ${esc(x.modelo)} · <b>${R(x.valor)}</b></span></div>`).join('');
    $('#fipeOps').querySelectorAll('[data-op]').forEach(b => b.onclick = async () => {
      const x = o.opcoes[+b.dataset.op];
      const res = await api(`/api/analise?leilao=${lid}&lote=${n}&origem=manual&autor=voc%C3%AA`, { method: 'POST', body: JSON.stringify({ fipe: x.valor, modelo_fipe: x.modelo }) });
      if (res.erro) { toast('⚠ ' + esc(res.erro)); return; }
      toast(`FIPE do lote ${n}: ${esc(x.modelo)}. Máximo agora: ${R(res.lance_maximo)}`); await carregar();
    });
  };
  const ap = $('#apagar'); if (ap) ap.onclick = async () => {
    if (ap.dataset.certeza !== '1') { ap.dataset.certeza = '1'; ap.textContent = 'Clique de novo para apagar'; return; }
    await api(`/api/analise?leilao=${lid}&lote=${n}`, { method: 'DELETE' }); toast(`Análise do lote ${n} apagada (o lote continua no leilão).`); carregar();
  };
}

// ---------- análise completa da IA: SÓ quando você clica (tem custo); fica salva no lote ----------
const iaCache = {};          // lote -> {salvo, pedido}
const iaDica = n => { const c = iaCache[n]; return !c ? '' : c.pedido && c.pedido.estado === 'na fila' ? '🕒 na fila' : c.pedido && c.pedido.estado === 'buscando' ? '🌐 lendo o site' : c.pedido && c.pedido.estado === 'pensando' ? '⏳ pesquisando' : c.salvo ? esc(c.salvo.parecer.veredito || 'pronta') : 'não feita'; };
const TOM_IA = { 'Vale disputar': 'bom', 'Com cuidado': 'atencao', 'Evitar': 'ruim' };
const host = u => { try { return new URL(u).hostname.replace(/^www\./, ''); } catch (e) { return 'link'; } };
function iaHtml(n) {
  const c = iaCache[n];
  if (!c) return '<p class="peq mut">carregando…</p>';
  const ped = c.pedido, s = c.salvo;
  if (ped && ped.estado === 'na fila') return `<div class="ia-andando">🕒 ${esc(ped.msg)}<br><span class="xpeq mut2">Os favoritos são feitos um por vez; este entra quando chegar a vez.</span></div>`;
  if (ped && ped.estado === 'buscando') return `<div class="ia-andando">🌐 ${esc(ped.msg)}<br><span class="xpeq mut2">Abri a página do lote numa aba nova do Chrome: a ponte manda a descrição e as fotos atuais e a IA começa sozinha. A aba fecha no fim.</span></div>`;
  if (ped && ped.estado === 'pensando') return `<div class="ia-andando">⏳ ${esc(ped.msg)}<br><span class="xpeq mut2">Pode fechar a ficha e continuar usando o painel: o resultado fica salvo aqui.</span></div>`;
  const erro = ped && ped.estado === 'erro' ? `<p class="res-erro">⚠ Não deu certo: ${esc(ped.msg)}</p>` : '';
  const fotos = fotosHtml(n);
  const botao = rot => `<button class="btn btn-pri btn-p" id="iaPedir">${rot}</button>
    <span class="xpeq mut2" style="align-self:center">usa o seu Claude e pesquisa na internet · 2 a 5 min · tem custo</span>`;
  if (!s) return `${erro}${fotos}<p class="peq mut">A IA olha as fotos do site (e as que você colar), lê a ficha, a FIPE e a OLX no RJ (comum e de leilão) e pesquisa os problemas do modelo. O resultado SUBSTITUI a análise do lote, e os lances são recalculados pela regra.</p>
    <div class="card-acoes">${botao('Fazer análise completa')}</div>`;
  const p = s.parecer, li = (xs, f) => (xs || []).length ? `<ul>${xs.map(f).join('')}</ul>` : '';
  const link = u => urlSegura(u) ? ` <a href="${urlSegura(u)}" target="_blank" rel="noopener">fonte ↗</a>` : '';
  const base = x => x && x.base ? `<small><span class="base">${esc(x.base)}</span>${x.trecho ? ' “' + esc(x.trecho) + '”' : ''}${link(x.fonte)}</small>` : '';
  const txt = x => typeof x === 'string' ? esc(x) : esc(x.texto || x.titulo || '');
  return `${erro}${contaHtml(n)}<div class="veredito ${TOM_IA[p.veredito] || 'atencao'}"><b>${esc(p.veredito || 'Parecer')}</b><span class="peq">${esc(p.resumo || '')}</span></div>
    <div class="parecer">
      ${p.ate_onde_ir ? `<h5>Até onde ir</h5><p class="peq">${esc(p.ate_onde_ir)}</p>` : ''}
      ${(p.fotos_vistas || []).length ? `<h5>O que a IA viu nas fotos</h5>${li(p.fotos_vistas, x => `<li><b>foto ${esc(x.foto)}:</b> ${esc(x.o_que_vi)}</li>`)}` : ''}
      ${(p.nao_deu_para_ver || []).length ? `<h5>Não deu para ver</h5>${li(p.nao_deu_para_ver, x => `<li class="r-medio">${esc(x)}</li>`)}` : ''}
      ${(p.pontos_fortes || []).length ? `<h5>Pontos fortes</h5>${li(p.pontos_fortes, x => `<li class="r-baixo">${txt(x)}${base(x)}</li>`)}` : ''}
      ${(p.riscos || []).length ? `<h5>Riscos</h5>${li(p.riscos, x => `<li class="r-medio">${esc(x.titulo)}${x.explicacao ? ': ' + esc(x.explicacao) : ''}${x.custo ? `<small>ideia de custo: ${esc(x.custo)}</small>` : ''}${base(x)}</li>`)}` : ''}
      ${(p.problemas_do_modelo || []).length ? `<h5>Problemas conhecidos do modelo</h5>${li(p.problemas_do_modelo, x => `<li>${esc(x.titulo)}${x.explicacao ? ': ' + esc(x.explicacao) : ''}${link(x.fonte)}</li>`)}` : ''}
      ${(p.pecas || []).length ? `<h5>Peças (preço no Mercado Livre)</h5>${li(p.pecas, x => `<li class="${x.confirmado && x.preco_min ? '' : 'r-medio'}">${esc(x.peca)}: ${x.preco_min ? R(x.preco_min) + (x.preco_max ? ' a ' + R(x.preco_max) : '') : 'sem preço confirmado'}${x.confirmado ? '' : ' · só suspeita, conferir na visita'}${link(x.link)}</li>`)}` : ''}
      ${p.custo_reparo_estimado ? `<h5>Conserto, somando tudo</h5><p class="peq">${esc(p.custo_reparo_estimado)} <span class="mut2">(não entra no lance)</span></p>` : ''}
      ${(p.na_visita || []).length ? `<h5>Na visita</h5>${li(p.na_visita, x => `<li>${esc(x)}</li>`)}` : ''}
      ${(p.fontes || []).length ? `<h5>Fontes</h5><p class="xpeq">${p.fontes.filter(urlSegura).slice(0, 8).map(u => `<a href="${urlSegura(u)}" target="_blank" rel="noopener">${esc(host(u))}</a>`).join(' · ')}</p>` : ''}
    </div>
    <p class="xpeq mut2">Feita em ${new Date(s.quando * 1000).toLocaleString('pt-BR')} · ${esc(s.modelo || 'IA')} · ${p._fotos ? p._fotos + ' foto(s) vista(s)' : 'sem fotos'}</p>
    <h5>Conferir de novo</h5>
    <textarea id="iaPergunta" rows="2" style="width:100%" placeholder="Ex.: tem mesmo dano no radiador? Confira os preços das peças.">${esc(rascunho[n] || '')}</textarea>
    <div class="card-acoes">${temDitado ? `<button class="btn btn-p" id="iaMic">${gravando(`${lid}-${n}`) ? '⏹ Parar de gravar' : '🎤 Falar'}</button>` : ''}<button class="btn btn-p" id="iaConferir">Conferir esses pontos (tem custo)</button></div>
    ${fotos}<div class="card-acoes">${botao('Refazer')}</div>`;
}
// conta detalhada: quanto paga em cada faixa e quanto sobra vendendo pelo preço da OLX no RJ
function contaHtml(n) {
  const r = dados.find(x => x.lote === n); if (!r || !r.lance_maximo) return '';
  const m = r.mercado || {}, c = (m.comum || {}).mediana, l = (m.leilao || {}).mediana;
  const total = v => v * (1.05 + (r.logistica || 0) / 100) + (r.taxa ?? 2350);
  const lin = [['Ótimo', r.lance_bom], ['Bom', r.lance_medio], ['Máximo', r.lance_maximo]].map(([nome, v]) =>
    `<tr><td>${nome}</td><td>${R(v)}</td><td>${R(total(v))}</td><td>${c ? R(c - total(v)) : '—'}</td><td>${l ? R(l - total(v)) : '—'}</td></tr>`).join('');
  return `<div class="parecer"><h5>Conta detalhada</h5>
    <p class="peq">FIPE ${R(r.fipe)} · OLX RJ comum ${c ? R(c) + ' (' + m.comum.n + ')' : 'sem dados'} · OLX RJ de leilão ${l ? R(l) + ' (' + m.leilao.n + ')' : 'sem dados'}</p>
    <table class="peq" style="width:100%"><tr><th>Faixa</th><th>Lance</th><th>Total pago</th><th>Sobra (OLX comum)</th><th>Sobra (OLX leilão)</th></tr>${lin}</table></div>`;
}
let iaVigia = null;
async function lerIA(n) {
  const [pa, fo] = await Promise.all([api(`/api/parecer_ia?leilao=${lid}&lote=${n}`), api(`/api/fotos?leilao=${lid}&lote=${n}`)]);
  iaCache[n] = Object.assign(pa, { fotos: fo.fotos || [] });
  if (aberto === n && $('#iaBox')) { $('#iaBox').innerHTML = iaHtml(n); const d = $('details[data-sec="ia"] .dica'); if (d) d.innerHTML = iaDica(n); ligarIA(n, true); }
  const pensando = iaCache[n].pedido && ['pensando', 'na fila', 'buscando'].includes(iaCache[n].pedido.estado);
  clearTimeout(iaVigia); if (pensando) iaVigia = setTimeout(() => lerIA(n), 5000);
}
function fotosHtml(n) {
  const fs = (iaCache[n] || {}).fotos || [];
  return `<div class="fotos-lote">
    ${fs.map((f, i) => `<figure><a href="/api/foto?leilao=${lid}&lote=${n}&nome=${encodeURIComponent(f)}" target="_blank" rel="noopener"><img src="/api/foto?leilao=${lid}&lote=${n}&nome=${encodeURIComponent(f)}" alt="foto ${i + 1}"></a>
      <figcaption>foto ${i + 1} <button class="btn-x" data-apaga-foto="${esc(f)}" title="tirar esta foto">✕</button></figcaption></figure>`).join('')}
    <label class="soltar" id="soltarFoto" tabindex="0" title="Cole (Ctrl+V) um print, arraste ou escolha as fotos do lote">
      <input type="file" id="arqFoto" accept="image/jpeg,image/png,image/webp" multiple hidden>
      <b>+ fotos</b><span>cole (Ctrl+V), arraste ou clique</span></label>
  </div>
  <p class="xpeq mut2">O site do Sodré só mostra as fotos para quem está logado: copie da página do lote e cole aqui para a IA olhar.</p>`;
}
async function enviarFotos(n, arquivos) {
  const imgs = [...arquivos].filter(f => /^image\/(jpeg|png|webp)$/.test(f.type));
  if (!imgs.length) { toast('Só fotos JPG, PNG ou WEBP.'); return; }
  for (const f of imgs) {
    const r = await api(`/api/fotos?leilao=${lid}&lote=${n}`, { method: 'POST', body: f });
    if (r.erro) { toast('⚠ ' + esc(r.erro)); return; }
  }
  toast(`${imgs.length} foto(s) guardada(s) no lote ${n}. Peça (ou refaça) a análise completa para a IA olhar.`);
  delete iaCache[n]; lerIA(n);
}
document.addEventListener('paste', e => {
  if (aberto == null || !$('#iaBox') || /INPUT|TEXTAREA|SELECT/.test((document.activeElement || {}).tagName || '')) return;
  const fs = [...(e.clipboardData || {}).files || []]; if (fs.length) { e.preventDefault(); enviarFotos(aberto, fs); }
});
function ligarIA(n, soBotao) {
  const z = $('#soltarFoto'), a = $('#arqFoto');
  if (a) a.onchange = () => enviarFotos(n, a.files);
  if (z) { z.ondragover = e => { e.preventDefault(); z.classList.add('sobre'); }; z.ondragleave = () => z.classList.remove('sobre');
    z.ondrop = e => { e.preventDefault(); z.classList.remove('sobre'); enviarFotos(n, e.dataTransfer.files); }; }
  document.querySelectorAll('[data-apaga-foto]').forEach(x => x.onclick = async e => {
    e.preventDefault(); e.stopPropagation();
    await api(`/api/foto?leilao=${lid}&lote=${n}&nome=${encodeURIComponent(x.dataset.apagaFoto)}`, { method: 'DELETE' }); delete iaCache[n]; lerIA(n);
  });
  const caixa = $('#iaPergunta'), mic = $('#iaMic'), chave = `${lid}-${n}`;
  if (caixa) caixa.oninput = () => { rascunho[n] = caixa.value; };
  const rotuloMic = () => { const m = $('#iaMic'); if (m && aberto === n) m.textContent = gravando(chave) ? '⏹ Parar de gravar' : '🎤 Falar'; };
  if (mic) mic.onclick = () => {
    if (gravando(chave)) { pararDitado(); rotuloMic(); return; }
    ditar(chave, trecho => {
      rascunho[n] = [rascunho[n], trecho].filter(Boolean).join(' ');
      if (aberto === n && $('#iaPergunta')) $('#iaPergunta').value = rascunho[n];
    }, erro => { rotuloMic(); if (erro) toast('⚠ Microfone: ' + esc(erro) + ' (permita o microfone para esta página)', 15000); });
    rotuloMic();
  };
  const conferir = $('#iaConferir');
  if (conferir) conferir.onclick = async () => {
    const q = $('#iaPergunta').value.trim() || 'Confira de novo os riscos, os danos e os preços de conserto.';
    conferir.disabled = true; pararDitado(); delete rascunho[n];
    const r = await api(`/api/parecer_ia?leilao=${lid}&lote=${n}&pergunta=${encodeURIComponent(q)}`, { method: 'POST' });
    if (r.erro) { toast('⚠ ' + esc(r.erro)); conferir.disabled = false; return; }
    toast(`Conferindo o lote ${n} de novo (2 a 6 min).`, 10000); lerIA(n); carregar();
  };
  const furar = $('#furarFila');
  if (furar) {
    furar.hidden = ((iaCache[n] || {}).pedido || {}).estado !== 'na fila';
    furar.onclick = async () => {
      furar.disabled = true;
      const r = await api(`/api/parecer_ia?leilao=${lid}&lote=${n}&olx=1&agora=1`, { method: 'POST' });
      if (r.erro) { toast('⚠ ' + esc(r.erro)); furar.disabled = false; return; }
      toast(`▶ Lote ${n} saiu da fila e está sendo analisado agora. Os outros continuam.`, 10000); lerIA(n); carregar();
    };
  }
  const topo = $('#completaTopo');
  [$('#iaPedir'), topo].forEach(b => b && (b.onclick = async () => {
    const rotulo = b.textContent;
    b.disabled = true; b.textContent = 'pedindo…';
    // a aba é aberta JÁ no clique (senão o Chrome bloqueia o pop-up); se o leiloeiro não precisar, fecha
    const aba = window.open('about:blank', '_blank');
    const r = await api(`/api/parecer_ia?leilao=${lid}&lote=${n}&site=1&olx=1&porta=${location.port || 80}`, { method: 'POST' });
    if (r.erro) { if (aba) aba.close(); toast('⚠ ' + esc(r.erro)); b.disabled = false; b.textContent = rotulo; return; }
    if (r.abrir && aba) { aba.location.href = r.abrir; toast(`🌐 Abri a página do lote ${n} na Sodré: a ponte pega fotos e dados atuais e a IA começa sozinha.`, 12000); lerIA(n); carregar(); return; }
    if (aba) aba.close();
    toast(`⏳ Começou: a IA está fazendo a análise completa do lote ${n} (2 a 6 min). Aparece no alto da página até terminar.`, 12000); lerIA(n); carregar();
  }));
  if (!soBotao && !iaCache[n]) lerIA(n);
}
// preços da OLX: um caminho só (um lote ou os favoritos). O painel diz quais lotes esperam; a tela abre as duas buscas no RJ
const olxAbertas = new Set();
async function colherOlx() {
  if (!lid) return;
  const o = await api('/api/parecer_ia/olx?leilao=' + lid);
  for (const { lote, desde } of (o && o.lotes) || []) {
    const chave = `${lid}-${lote}-${desde}`, r = dados.find(x => x.lote === lote);
    if (!r || olxAbertas.has(chave)) continue;
    olxAbertas.add(chave);
    const abas = [false, true].map(leilao => window.open(linkOlx(r.titulo, r.carro, r.ano || r.ano_site, { moto: r.veiculo === 'moto', leilao, painel: [lid, lote] }), '_blank'));
    if (abas.some(a => !a)) toast('⚠ O Chrome bloqueou a busca da OLX: permita pop-ups para esta página.', 20000);
  }
}
setInterval(colherOlx, 3000);
// resultado oficial da FIPE (código e mês da tabela) com links para conferir no site
async function mostrarFipe(n) {
  const el = $('#fipeDet'); if (!el) return;
  el.textContent = 'buscando o código FIPE…';
  const o = await api(`/api/fipe/detalhe?leilao=${lid}&lote=${n}`);
  if (aberto !== n || !$('#fipeDet')) return;
  const d = o && o.detalhe;
  if (!d) { el.textContent = 'não consegui o código FIPE desta versão — confira pelo nome no site da FIPE.'; return; }
  const busca = 'https://www.google.com/search?q=' + encodeURIComponent(`tabela fipe ${d.codigo} ${d.ano}`);
  // página deste modelo/ano em um espelho da tabela FIPE (o site oficial não aceita link direto)
  const slug = t => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toUpperCase().replace(/\./g, '').replace(/[^A-Z0-9]/g, '-');
  const direto = `https://www.tabelafipebrasil.com/${d.tipo === 'moto' ? 'motos' : d.tipo === 'caminhao' ? 'caminhoes' : 'carros'}/${slug(d.marca)}/${slug(d.modelo)}/${d.ano}-${encodeURIComponent(d.combustivel)}`;
  el.innerHTML = `Código FIPE <b>${esc(d.codigo)}</b> <button class="btn btn-fant btn-p" id="copiarFipe" title="copiar o código">copiar</button>
    · ${esc(d.marca)} ${esc(d.modelo)} · ${esc(d.ano)} ${esc(d.combustivel)} · tabela de ${esc(d.mes)}<br>
    <a href="${direto}" target="_blank" rel="noopener"><b>abrir este modelo na tabela FIPE ↗</b></a>
    <span class="mut2">(tabelafipebrasil.com: confira se o código é o mesmo)</span><br>
    <a href="https://veiculos.fipe.org.br/" target="_blank" rel="noopener">site oficial da FIPE ↗</a>
    <span class="mut2">(aba “Consulta por código Fipe”: cole o código e escolha ${esc(d.ano)})</span> ·
    <a href="${busca}" target="_blank" rel="noopener">buscar o código no Google ↗</a>`;
  $('#copiarFipe').onclick = () => { try { navigator.clipboard.writeText(d.codigo); toast(`Código ${esc(d.codigo)} copiado`); } catch (e) {} };
}
function fechar() { if (EMBED) { parent.postMessage('fechar-ficha', location.origin); return; } $('#gaveta').classList.remove('aberta'); aberto = null; }

async function analisar(n) {
  const s = await api(`/api/ia?leilao=${lid}&lote=${n}`); andamento[n] = s; desenhar(); if (aberto === n) abrir(n); setTimeout(carregar, 800);
  toast(`Analisando o lote ${n}, etapa por etapa…`);
}

// ---------- eventos ----------
document.addEventListener('click', e => {
  const fv = e.target.closest('[data-fav]'); if (fv) { e.stopPropagation(); marcarFavorito(+fv.dataset.fav); return; }
  const b = e.target.closest('[data-ia]'); if (b) { e.stopPropagation(); analisar(+b.dataset.ia); return; }
  if (e.target.closest('#tentarFalhas')) { api('/api/ia/falhas?leilao=' + lid).then(f => { toast(`Tentando de novo ${f.total} lote(s), um por vez.`); carregar(); }); return; }
  const tr = e.target.closest('#tb tr[data-l]'); if (tr) { abrir(+tr.dataset.l); return; }
  const th = e.target.closest('th[data-o]'); if (th && th.dataset.o !== 'acao') { ordem = { c: th.dataset.o, d: ordem.c === th.dataset.o ? -ordem.d : (th.dataset.o === 'ultima' ? -1 : 1) }; /* 'Analisado': 1º clique = mais recentes primeiro */ desenhar(); return; }
  const k = e.target.closest('#kpis [data-k]'); if (k) { filtro = k.dataset.k === filtro ? '' : k.dataset.k; desenhar(); }
});
$('#fCarros').onchange = desenhar; $('#fBusca').oninput = desenhar;
$('#maisCol').onclick = () => { mais = !mais; guardado.gravar('analises:mais', mais); desenhar(); };
$('#leilao').onchange = () => { lid = $('#leilao').value; history.replaceState(null, '', '?leilao=' + lid); fechar(); carregar(); };
$('#iaFavs').onclick = async () => {
  const b = $('#iaFavs');
  if (!lid) { toast('Escolha o leilão primeiro.'); return; }
  const favs = dados.filter(r => r.favorito).length;
  if (!favs) { toast('Marque lotes com ☆ primeiro.'); return; }
  const refazer = b.dataset.refazer === '1';      // 2º modo: os favoritos já tinham análise -> o botão vira "Refazer"
  const normal = refazer ? b.dataset.textoRefazer : '★ Análise completa dos favoritos';
  if (b.dataset.certeza !== '1') {
    b.dataset.certeza = '1';
    b.textContent = refazer ? `Clique de novo: REFAZER ${favs} favoritos (tem custo)` : `Clique de novo: IA em ${favs} favoritos (tem custo)`;
    setTimeout(() => { if (b.dataset.certeza === '1') { b.dataset.certeza = ''; b.textContent = normal; } }, 6000); return;
  }
  b.dataset.certeza = ''; b.disabled = true; b.textContent = 'Enviando…';
  const f = await api('/api/parecer_ia/favoritos?olx=1&leilao=' + lid + (refazer ? '&refazer=1' : ''), { method: 'POST' });
  b.disabled = false; b.dataset.refazer = ''; b.textContent = '★ Análise completa dos favoritos';
  if (f.erro) { toast('⚠ ' + esc(f.erro), 15000); return; }
  if (f.ja_rodando || (f.rodando && f.feitos > 0)) {
    toast(`A análise completa já está rodando: ${f.feitos} de ${f.total} feitos${f.atual ? ` (agora: lote ${f.atual})` : ''}. Não precisa clicar de novo.`, 15000);
  } else if (f.total) {
    toast(`✅ Começou: a IA vai fazer ${f.total} favorito(s), um por vez, na ordem dos lotes (2 a 6 min cada). O andamento aparece aqui em cima: "IA completa: X de ${f.total}".${f.pulados ? ` ${f.pulados} já tinham análise e foram pulados.` : ''}`, 15000);
  } else if (f.rodando === false && f.pulados) {
    // nada rodou: todos já tinham análise. Antes isso passava quase despercebido; agora o botão oferece refazer.
    b.dataset.refazer = '1'; b.dataset.textoRefazer = `↻ Refazer as ${f.pulados} análises completas (tem custo)`; b.textContent = b.dataset.textoRefazer;
    toast(`ℹ Nada começou: os ${f.pulados} favoritos já têm análise completa salva. Se a FIPE, a ficha ou as fotos mudaram, use o botão "↻ Refazer" para a IA fazer de novo.`, 20000);
  }
  Object.keys(iaCache).forEach(k => delete iaCache[k]); carregar();
};
$('#iaTodos').onclick = async () => {
  if (!lid) { toast('Escolha o leilão primeiro.'); return; }
  const f = await api('/api/ia/todos?leilao=' + lid);
  toast(f.total ? `Vou analisar ${f.total} lotes, um por vez (devagar, para o site não bloquear). Cada linha mostra se está na fila, analisando ou pronta.` : 'Todos os lotes já têm análise.'); carregar();
};
$('#usarIA').onchange = async () => { const c = await api('/api/ia/config?ligar=' + ($('#usarIA').checked ? 1 : 0));
  toast(c.ligada ? 'A IA vai revisar a opinião em cada análise (pode ter custo).' : 'Análises só pelas regras da planilha (grátis).'); };
document.addEventListener('keydown', e => { if (e.key === 'Escape') fechar(); });
document.addEventListener('click', e => { const ia = e.target.closest('[data-preco-ia]'); if (ia) { pedirPrecoIA(ia, carregar); return; } if (e.target.closest('.btn-olx')) { let n = 0; const v = setInterval(() => { carregar(); if (++n >= 12) clearInterval(v); }, 5000); } });
// enquanto alguma análise roda, atualiza a cada 2 s (sem atrapalhar quem está digitando na gaveta)
setInterval(() => { if (Object.values(andamento).some(x => x && x.estado === 'gerando') && !$('#gaveta').contains(document.activeElement)) carregar(); }, 2000);
// IA completa rodando (fila ou Refazer de um lote): atualiza a barra do topo a cada 10 s
setInterval(() => { if ((window.__iaRodando || []).length && !/INPUT|TEXTAREA|SELECT/.test((document.activeElement || {}).tagName || '')) carregar(); }, 10000);
// o botão "Analisar" vira "na fila" na hora do clique, sem esperar o próximo carregamento
setInterval(() => { if (!document.hidden && !$('#gaveta').contains(document.activeElement)) carregar(); }, 15000);
carregar();
