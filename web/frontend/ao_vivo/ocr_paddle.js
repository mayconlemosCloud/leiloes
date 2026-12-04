// Leitor com PaddleOCR (PP-OCR: detector acha onde há texto + rede neural lê), tudo no navegador.
// Não precisa de molde: devolve todos os textos do quadro com a posição de cada um (em fração 0..1).

const SDK = 'https://esm.sh/@paddleocr/paddleocr-js@0.4.2';

// modelos servidos pelo nosso servidor (manage.py baixar_modelos_ocr); o servidor oficial não libera CORS
const MODELOS = '/static/modelos/';

export async function criarLeitorPaddle({ det = 'PP-OCRv6_small_det', rec = 'PP-OCRv6_small_rec' } = {}) {
  const { PaddleOCR } = await import(SDK);
  const opcoes = (backend) => ({
    textDetectionModelName: det, textDetectionModelAsset: { url: `${MODELOS}${det}.tar` },
    textRecognitionModelName: rec, textRecognitionModelAsset: { url: `${MODELOS}${rec}.tar` },
    ortOptions: { backend },
  });
  // placa de vídeo (WebGPU) é ~4x mais rápida que a CPU (wasm); o "auto" do SDK às vezes escolhe a CPU
  let ocr, motor = navigator.gpu ? 'webgpu' : 'wasm';
  try { ocr = await PaddleOCR.create(opcoes(motor)); } catch { motor = 'wasm'; ocr = await PaddleOCR.create(opcoes(motor)); }
  return {
    async itens(fonte) {
      const quadro = paraCanvas(fonte);
      const [r] = await ocr.predict(quadro, { textDetLimitSideLen: 640 });   // 640 lê igual e é mais rápido que 960
      const L = quadro.width, A = quadro.height;
      return r.items.map((i) => {
        const xs = i.poly.map((p) => p[0]), ys = i.poly.map((p) => p[1]);
        return { texto: i.text, conf: i.score, x0: Math.min(...xs) / L, y0: Math.min(...ys) / A, x1: Math.max(...xs) / L, y1: Math.max(...ys) / A };
      });
    },
    motor,
    encerrar: () => ocr.dispose(),
  };
}

// <video>/<img> -> canvas do tamanho real (o SDK aceita canvas)
function paraCanvas(fonte) {
  if (fonte instanceof HTMLCanvasElement) return fonte;
  const L = fonte.videoWidth || fonte.naturalWidth || fonte.width, A = fonte.videoHeight || fonte.naturalHeight || fonte.height;
  const c = document.createElement('canvas');
  c.width = L; c.height = A;
  c.getContext('2d').drawImage(fonte, 0, 0, L, A);
  return c;
}
