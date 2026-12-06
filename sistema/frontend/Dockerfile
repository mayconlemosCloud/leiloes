# syntax=docker/dockerfile:1
# Porta de entrada do servidor: monta a tela (só arquivos estáticos) e entrega pelo Caddy, que também
# faz o HTTPS e repassa /api e /connection. O Caddyfile vem de sistema/implantacao (o compose monta).
FROM node:24-slim AS montagem
WORKDIR /tela
COPY package.json package-lock.json ./
RUN --mount=type=cache,target=/root/.npm npm ci
COPY . .
RUN npm run build

FROM caddy:2-alpine
COPY --from=montagem /tela/build /srv/tela
