// AVISOS: poucos e só os que ajudam a agir (evita cansaço de alerta).
// - seu carro (★) está a 2 lotes · entrou um carro que vale com nota ≥ 7 · o lance passou para "no limite"/"não entre"
// - "dou-lhe duas" ainda dentro do limite · enquanto você esteve fora (resumo ao voltar para a aba)
import { $, K, R, esc, toast } from './util.js';
import { decidir, fechado, nomeCurto } from './decisao.js';
import { som } from './prefs.js';

const est = { lote: null, valor: null, k: null, fase: null, apitou: new Set(), favAvisado: new Set(), saiu: null };

export function bip(freq = 880, n = 1) {
  if (!som.ligado()) return;
  try {
    const c = new AudioContext();
    for (let i = 0; i < n; i++) { const o = c.createOscillator(), g = c.createGain(); o.frequency.value = freq; o.connect(g); g.connect(c.destination);
      g.gain.value = .15; o.start(c.currentTime + i * .3); o.stop(c.currentTime + i * .3 + .18); }
    setTimeout(() => c.close(), 400 + n * 300);
  } catch (e) {}
}

function notificar(txt) {
  toast(esc(txt));
  if (som.ligado() && document.hidden && window.Notification && Notification.permission === 'granted') try { new Notification('Leilão', { body: txt }); } catch (e) {}
}

export function avisar(pg, lotes, prefs, aoVivo) {
  if (!pg) return;
  const d = decidir(pg, prefs), f = pg.faixa || {}, fv = prefs.favs();
  for (const n of fv) if (!est.favAvisado.has(n) && n > pg.lote && n - pg.lote <= 2) {
    const l = lotes.find(x => x.lote === n);
    if (l && !fechado(l.status)) { est.favAvisado.add(n); bip(880, 2); notificar(`★ Seu carro está chegando: lote ${n} ${nomeCurto(l)} (faltam ${n - pg.lote})`); }
  }
  if (pg.lote !== est.lote) {
    if (est.lote != null && (aoVivo || (pg.lote > est.lote && pg.lote - est.lote <= 2))) {
      const a = lotes.find(l => l.lote === est.lote);
      if (a && a.faixa && a.faixa.maximo && fechado(a.status)) toast(`Lote ${a.lote} ${esc(nomeCurto(a))}: ${esc(a.status.toLowerCase())} ${a.tem_lance ? K(a.valor) : ''}`);
    }
    if (!est.apitou.has(pg.lote) && !fechado(pg.status) && (fv.has(pg.lote) || (d.k === 'vale' && (f.nota || 0) >= 7))) {
      est.apitou.add(pg.lote); bip(880, 2); notificar(`Entrou agora: lote ${pg.lote} ${nomeCurto(pg)} — ${d.t}`);
    }
    Object.assign(est, { lote: pg.lote, valor: pg.valor, k: d.k, fase: pg.fase }); return;
  }
  if (est.valor != null && pg.valor > est.valor) {
    const b = $('#lanceBox'); if (b) { b.classList.remove('subiu'); void b.offsetWidth; b.classList.add('subiu'); }
    const dl = $('#delta'); if (dl && pg.valor - est.valor >= 100) dl.textContent = `▲ +${R(pg.valor - est.valor).replace('R$ ', '')}`;
  }
  if (d.k !== est.k && (d.k === 'limite' || d.k === 'nao') && ['vale', 'limite'].includes(est.k)) { bip(d.k === 'nao' ? 330 : 550); toast(`Lote ${pg.lote}: lance ${R(pg.valor)} → <b>${esc(d.t)}</b>`, 6000); }
  if (/DOU-LHE DUAS/.test(pg.fase || '') && !/DOU-LHE DUAS/.test(est.fase || '') && ['vale', 'limite'].includes(d.k)) { bip(990, 3); notificar(`Última chance no lote ${pg.lote}: dou-lhe duas, ainda dentro do limite`); }
  Object.assign(est, { valor: pg.valor, k: d.k, fase: pg.fase });
}

export function enquantoFora(cena, prefs) {
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) { est.saiu = { quando: Date.now(), lote: est.lote }; return; }
    const c = cena();
    if (!est.saiu || Date.now() - est.saiu.quando < 60000 || !c) return;
    const passaram = c.lotes.filter(l => fechado(l.status) && l.lote >= (est.saiu.lote || 0) && l.lote < (est.lote || 0) && l.faixa && l.faixa.maximo);
    toast(`Enquanto você esteve fora: ${passaram.length ? passaram.map(l => `${l.lote} ${esc(nomeCurto(l))} ${esc(l.status.toLowerCase())} ${K(l.valor)}`).join(' · ') : 'nenhum carro analisado foi vendido'}.`, 15000);
    est.saiu = null;
  });
}
