# Sistema de leilões (novo)

Produto para acompanhar leilão de carro **ao vivo** pelo celular: o placar mostra o lance, quanto
a pessoa pagaria de verdade (lance + comissão + taxa) e se ainda sobra dinheiro revendendo.
A análise completa do lote (fotos pela IA + preço de revenda) é paga com crédito.

Não mexe no painel atual (`painel/`), que segue sendo usado nos leilões.

## Peças

| Pasta | O que é |
| --- | --- |
| `backend/` | Django 6 + Django Ninja. API, trabalhador da fila e leitor da live (o mesmo código, comandos diferentes). |
| `frontend/` | SvelteKit (Svelte 5) em modo SPA: só arquivos estáticos, celular primeiro, claro e escuro. |
| `contrato/` | O contrato da API (`openapi.json`) e os casos de margem que servidor e tela testam iguais. |
| `implantacao/` | Configuração do Caddy (HTTPS e repasses) e do Centrifugo (tempo real). |
| `compose.yaml` | O servidor inteiro em Docker. |

Regras de organização (conferidas pela máquina, a CI fica vermelha se alguém atalhar):

- cada assunto é um módulo (`leiloes`, `ao_vivo`, `precos`, `creditos`, `relatorios`, `contas`);
- um módulo só usa outro pela fachada (`api.py` no servidor, `index.ts` na tela);
- regra pura não conhece Django, banco nem rede;
- dinheiro é calculado só no servidor; a tela só mostra.

## Rodar no PC (Windows)

Precisa de [uv](https://docs.astral.sh/uv/) e Node 24.

```powershell
.\dev.ps1 -Preparar
```

Nas outras vezes basta `.\dev.ps1`. Abre três janelas (API na 8000, fila, tela na 5173).
Entre em http://127.0.0.1:5173 com o usuário `demo`.

No PC não há Centrifugo: a tela percebe e consulta a API a cada 2 s ("Atualiza a cada 2 s" no placar).
A análise completa usa a IA escolhida em Minha conta > Configurações da IA: Claude Code ou Codex (ChatGPT) logados no PC, ou a API da OpenAI com chave. Tem custo de uso e só roda quando alguém clica.

## Testes

Na pasta `backend/` (com `UV_PROJECT_ENVIRONMENT` igual ao do `dev.ps1`):

```powershell
uv run pytest
```

```powershell
uv run lint-imports
```

Na pasta `frontend/`:

```powershell
npm run check; npm run lint; npx vitest run
```

```powershell
npm run test:e2e
```

O `test:e2e` sobe um sistema próprio (API 8010, tela 4180, banco `e2e.sqlite3`) e usa o Chrome instalado.

Mudou uma rota ou um esquema da API? Gere o contrato e os tipos da tela de novo (a CI confere):

```powershell
uv run python manage.py exportar_contrato; cd ..\frontend; npm run contrato
```

## Servidor

Um servidor Linux com Docker e um domínio apontando para ele. Na pasta `sistema/`:

```bash
cp .env.exemplo .env      # preencha os segredos
docker compose up -d --build
```

Sobe: PostgreSQL, migração, API (gunicorn), trabalhador da fila, Centrifugo e Caddy.
Só o Caddy abre portas (80 e 443) e tira o certificado HTTPS sozinho.
Criar o primeiro usuário do admin:

```bash
docker compose exec api python manage.py createsuperuser
```

## CI

`.github/workflows/sistema.yml` roda a cada mudança em `sistema/`:

- servidor: ruff, fronteiras, migrações em dia, testes no PostgreSQL, contrato em dia, `check --deploy`;
- tela: tipos gerados em dia, svelte-check, prettier + eslint, Vitest, build;
- ponta a ponta: Playwright no Chromium, tamanho de celular.
