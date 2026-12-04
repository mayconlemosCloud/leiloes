// Link do YouTube -> id do vídeo (watch, youtu.be, live, embed, shorts). Sem id válido: null.
export function idDoYoutube(link) {
  const s = (link || '').trim();
  if (/^[\w-]{11}$/.test(s)) return s;
  let u;
  try { u = new URL(s); } catch { return null; }
  if (!/(^|\.)youtube\.com$|(^|\.)youtu\.be$/.test(u.hostname)) return null;
  const id = u.hostname.endsWith('youtu.be') ? u.pathname.slice(1) : (u.searchParams.get('v') || u.pathname.split('/')[2]);
  return /^[\w-]{11}$/.test(id || '') ? id : null;
}

// player oficial embutido; "t" (segundos) vem do link quando houver
export function linkDoPlayer(link) {
  const id = idDoYoutube(link);
  if (!id) return null;
  let inicio = 0;
  try { inicio = parseInt(new URL(link).searchParams.get('t'), 10) || 0; } catch { /* só o id */ }
  return `https://www.youtube.com/embed/${id}?autoplay=1&mute=1&playsinline=1&rel=0${inicio ? `&start=${inicio}` : ''}`;
}
