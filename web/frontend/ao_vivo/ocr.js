// Recorta o quadro pelo molde do leiloeiro e lê cada região com OCR — tudo no navegador da pessoa.
// Fonte do quadro: <img>, <video> (aba compartilhada) ou <canvas>. O servidor nunca vê a imagem.

const ESCALA = 3;            // aumentar o recorte ajuda o OCR em texto pequeno de vídeo
const PSM_LINHA = '7';       // uma linha só
const PSM_BLOCO = '6';       // bloco com mais de uma linha
const MODO = { topo: PSM_BLOCO, caixa: PSM_BLOCO, fase: PSM_LINHA, titulo: PSM_LINHA };

export async function criarLeitor(Tesseract, idioma = 'por') {
  const worker = await Tesseract.createWorker(idioma);
  return {
    async ler(fonte, molde) {
      const textos = {};
      for (const [nome, regiao] of Object.entries(molde.regioes)) {
        const recorte = recortar(fonte, regiao);
        await worker.setParameters({ tessedit_pageseg_mode: MODO[nome] || PSM_BLOCO });
        const { data } = await worker.recognize(recorte);
        textos[nome] = data.text.trim();
      }
      return textos;
    },
    encerrar: () => worker.terminate(),
  };
}

function tamanho(fonte) {
  return [fonte.videoWidth || fonte.naturalWidth || fonte.width, fonte.videoHeight || fonte.naturalHeight || fonte.height];
}

// região em fração [x0, y0, x1, y1] -> canvas ampliado, em tons de cinza, texto escuro em fundo claro
export function recortar(fonte, [x0, y0, x1, y1]) {
  const [L, A] = tamanho(fonte);
  const sx = Math.round(x0 * L), sy = Math.round(y0 * A);
  const sw = Math.round((x1 - x0) * L), sh = Math.round((y1 - y0) * A);
  const c = document.createElement('canvas');
  c.width = sw * ESCALA;
  c.height = sh * ESCALA;
  const ctx = c.getContext('2d', { willReadFrequently: true });
  ctx.imageSmoothingQuality = 'high';
  ctx.drawImage(fonte, sx, sy, sw, sh, 0, 0, c.width, c.height);
  const img = ctx.getImageData(0, 0, c.width, c.height);
  const p = img.data;
  let soma = 0;
  for (let i = 0; i < p.length; i += 4) {
    const cinza = 0.299 * p[i] + 0.587 * p[i + 1] + 0.114 * p[i + 2];
    p[i] = p[i + 1] = p[i + 2] = cinza;
    soma += cinza;
  }
  const escuro = soma / (p.length / 4) < 128;      // caixa escura com letra clara (fase, lance): inverte
  if (escuro) for (let i = 0; i < p.length; i += 4) p[i] = p[i + 1] = p[i + 2] = 255 - p[i];
  ctx.putImageData(img, 0, 0);
  return c;
}
