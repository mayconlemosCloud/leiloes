// Ditado por voz com o reconhecimento do próprio Chrome (pt-BR). Grava até você parar, mesmo mexendo em outras janelas.
const Rec = window.SpeechRecognition || window.webkitSpeechRecognition;
export const temDitado = !!Rec;
let atual = null;                                  // { chave, rec, parar }

export const gravando = chave => !!atual && atual.chave === chave;

export function pararDitado() {
  if (!atual) return;
  atual.parar = true; atual.rec.stop(); atual = null;
}

// aoFalar(trecho) a cada frase pronta · aoParar(erro?) quando a gravação termina
export function ditar(chave, aoFalar, aoParar) {
  pararDitado();
  const rec = new Rec(), eu = { chave, rec, parar: false };
  rec.lang = 'pt-BR'; rec.continuous = true; rec.interimResults = false;
  rec.onresult = e => { for (let i = e.resultIndex; i < e.results.length; i++) if (e.results[i].isFinal) aoFalar(e.results[i][0].transcript.trim()); };
  let erro = '';
  rec.onerror = e => { if (e.error !== 'no-speech') { erro = e.error; eu.parar = true; } };
  rec.onend = () => {                              // o Chrome encerra sozinho no silêncio: religa até você parar
    if (!eu.parar) { try { rec.start(); return; } catch (x) {} }
    if (atual === eu) atual = null;
    aoParar(erro);
  };
  atual = eu; rec.start();
}
