// App de tela única (SPA): o servidor entrega só arquivos estáticos e a tela fala com a API.
// Assim o front é servido por CDN/Caddy e não precisa de Node em produção.
export const ssr = false;
