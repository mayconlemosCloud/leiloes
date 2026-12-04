# Painel 2 — como o código está organizado

```
server.py / importar.py      entradas (rodam a montagem)
app/
  dominio/    regras puras, sem banco nem rede: contas da planilha (analise.py), "o vídeo manda" (cena.py),
              texto da tela do vídeo (tela.py), ficha/defeitos/nota (ficha.py), veículo e versão FIPE (veiculo.py), links (links.py)
  portas.py   interfaces que os casos de uso usam (repositórios, Leiloeiro, TabelaFipe, FonteVideo, LeitorTela, AnalistaIA)
  casos/      casos de uso: abrir_video (assistente), ler_tela (fila de OCR + card por aba), analisar_lote (etapas),
              analise_crud (CRUD preso ao leilão), importar_leilao, acompanhar (site e live só com alguém olhando)
  infra/      adaptadores: sqlite (leilao.db, WAL), freitas (≤15 consultas/min), vip (lista + tela do site, ≥2,5 s entre consultas), fipe (FIPE oficial), youtube (yt-dlp),
              quadro (ffmpeg + OCR do Windows), hls_proxy, ia_claude, planilha (Excel), transcricao (fala)
  http/       rotas.py (cada rota chama um caso de uso) e servidor.py (biblioteca padrão)
  montagem.py o único lugar que escolhe os adaptadores concretos
web/
  index.html  assistente (vídeo → leilão → painel) + painel
  analises.html
  css/ds.css  design system (tokens, botão, chip, cartão, tabela, gaveta); painel.css e analises.css só usam os tokens
  js/         util, decisao (regras do lance no navegador), prefs (localStorage), video (player), assistente, painel, avisos, analises
testes/       python -m pytest -q testes  (quadros reais da gravação SbFwu4NrExw; adaptadores falsos em conftest.py)
```

## Leiloeiros
- **Freitas**: link do vídeo no YouTube; lote/lance/fase lidos na imagem do vídeo (OCR); site só complementa o lance.
- **VIP**: link da página do leilão ao vivo (vipleiloes.com.br/eventoonline/index/<código>); a disputa vem do JSON que o
  próprio site usa (`ObterDadosTela`), gravada como leitura `site:<leilão>` — o card segue a mesma regra; a transmissão
  deles aparece no lugar do vídeo. Planilha: linhas `V<lote>` só valem se o carro bate com o título do site. Taxa: R$ 1.900 (edital).
- **Sodré**: o site bloqueia o Python (firewall anti-robô), então NÃO é consultado. Uma ponte no Chrome
  (`ponte/sodre-ponte.user.js`, Tampermonkey; guia em `ponte/COMO_INSTALAR.md`) repassa o XML que o telão já recebe para
  `POST /api/ponte/sodre` (CORS só para leilao.sodresantoro.com.br). `casos/ponte.py` grava a leitura, cria o lote com a ficha
  (média/grande monta = perfil sinistro) e o link da transmissão. Sem dados da ponte por 12 s: card cinza "DADOS PARADOS".
  Taxa = valores fixos do `nm_info_taxa` (o campo `taxa` do lance já inclui a comissão); logística % do lance aparece como aviso.
- Cada leilão guarda `leiloeiro` e `codigo` no banco (`casos/leiloeiros.py` escolhe o adaptador).

## Como estender
- **Outro leiloeiro**: crie `infra/<nome>.py` com os métodos da porta `Leiloeiro` (lista, lance_vivo, ficha, link_lote…) e passe-o em `App(leiloeiro=...)`.
- **Outra fonte de preço (ex.: OLX)**: um adaptador novo + uma etapa a mais em `casos/analisar_lote.py` (cada etapa grava ao terminar e nunca trava as outras).
- **IA local**: um objeto com `nome` e `opinar(info) -> dict` (porta `AnalistaIA`) em `App(ia=...)`.
- **Nova tela**: HTML em `web/`, CSS só com os tokens de `ds.css`, rotas novas em `http/rotas.py` chamando um caso de uso.

## Regras que não mudam
- O vídeo manda: lote/lance/fase vêm da leitura da tela, por aba; falhou → "lendo a tela…" com o último lote lido.
- Limite = (FIPE × (1 − desconto) − taxa) / 1,05; ótimo ≤ 70%, bom ≤ 85%, apertado ≤ 100%. Total pago = lance + 5% + taxa (nunca frete/transferência/reparo).
- Nenhuma análise dispara sozinha; IA desligada por padrão.
