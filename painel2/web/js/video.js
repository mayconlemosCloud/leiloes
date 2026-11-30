// O PLAYER — o painel só segue o vídeo, seja live ou gravação (quem olha não precisa escolher modo).
// Live: hls.js tocando o proxy /hls do servidor (sabe o horário real de cada quadro).
// Gravação: player do YouTube (sabe em que segundo do vídeo a pessoa está).
const HLS_JS = 'https://cdn.jsdelivr.net/npm/hls.js@1.5.17/dist/hls.min.js';

function carregarScript(src) {
  return new Promise((ok, erro) => { const s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = erro; document.head.appendChild(s); });
}

export class Player {
  constructor(caixa) {
    this.caixa = caixa; this.live = false; this.video = null; this.hls = null; this.yt = null; this.seguindo = true; this._pulando = false;
    this.aoMudarSeguir = () => {};
  }

  async abrirLive(video) {
    this.destruir(); this.live = true; this.video = video;
    this.caixa.innerHTML = '<video muted playsinline controls></video>';
    const el = this.caixa.querySelector('video'); this.el = el;
    el.addEventListener('seeking', () => { if (!this._pulando) { this.seguindo = false; this.aoMudarSeguir(false); } });
    if (!window.Hls) await carregarScript(HLS_JS);
    const conectar = () => {
      this.hls = new Hls({ lowLatencyMode: false, liveSyncDuration: 5, liveMaxLatencyDuration: Infinity, maxLiveSyncPlaybackRate: 1.3, backBufferLength: 90, maxBufferLength: 15 });
      this.hls.loadSource('/hls/master.m3u8'); this.hls.attachMedia(el);
      this.hls.on(Hls.Events.MANIFEST_PARSED, () => { el.play().catch(() => {}); if (this.seguindo) setTimeout(() => this.irAoVivo(), 1500); });
      this.hls.on(Hls.Events.ERROR, (e, d) => { if (d.fatal && this.live) { this.hls.destroy(); setTimeout(conectar, 3000); } });
    };
    conectar();
  }

  async abrirGravacao(video, inicio = 0) {
    this.destruir(); this.live = false; this.video = video; this.seguindo = false;
    this.caixa.innerHTML = '<div id="yt"></div>';
    const criar = () => { this.yt = new YT.Player('yt', { videoId: video, playerVars: { autoplay: 1, mute: 1, rel: 0, playsinline: 1, start: Math.floor(inicio || 0) } }); };
    if (window.YT && YT.Player) criar();
    else { window.onYouTubeIframeAPIReady = criar; await carregarScript('https://www.youtube.com/iframe_api'); }
  }

  // leiloeiro com player próprio (VIP): mostra a transmissão dele; a disputa vem do site, não da imagem
  abrirPagina(url, linkSite) {
    this.destruir(); this.live = true; this.video = null; this.seguindo = true;
    this.caixa.innerHTML = url
      ? `<iframe src="${url}" allow="autoplay; fullscreen" referrerpolicy="no-referrer"></iframe>`
      : `<div class="sem-player peq mut">A transmissão aparece aqui quando o site informar.${linkSite ? `<br><a href="${linkSite}" target="_blank" rel="noopener">Abrir o leilão no site ↗</a>` : ''}</div>`;
    this.url = url;
  }

  irAoVivo() {
    this.seguindo = true; this.aoMudarSeguir(true);
    if (this.hls && this.hls.liveSyncPosition) { this._pulando = true; this.el.currentTime = this.hls.liveSyncPosition; this.el.play().catch(() => {}); setTimeout(() => this._pulando = false, 800); }
  }

  // segundos da gravação (só gravação)
  tempo() { return !this.live && this.yt && this.yt.getCurrentTime ? this.yt.getCurrentTime() : null; }
  // horário real do quadro na tela (live; na gravação precisa do início do vídeo)
  hora(inicioGravacao) {
    if (this.url !== undefined && !this.hls && !this.yt) return null;
    if (this.live) { const pd = this.hls && this.hls.playingDate; return pd ? pd.getTime() / 1000 : null; }
    const t = this.tempo(); return t != null && inicioGravacao ? inicioGravacao + t : null;
  }
  irPara(t) { if (this.yt && this.yt.seekTo) { this.yt.seekTo(t, true); this.yt.playVideo(); } }

  destruir() {
    this.url = undefined;
    if (this.hls) { this.hls.destroy(); this.hls = null; }
    if (this.yt && this.yt.destroy) { try { this.yt.destroy(); } catch (e) {} this.yt = null; }
    this.caixa.innerHTML = '';
  }
}
