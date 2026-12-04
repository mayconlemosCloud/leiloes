# web — versão Django (produção)

O servidor só cuida da lógica e de dados públicos: catálogo dos leilões, FIPE, limite,
login e créditos. A leitura da live (vídeo + OCR) roda no navegador da pessoa.

## Rodar no PC (sem Docker)

```powershell
cd web
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements\local.txt
.venv\Scripts\python manage.py migrate
.venv\Scripts\python manage.py createsuperuser
.venv\Scripts\python manage.py runserver 8800
```

Admin: http://127.0.0.1:8800/admin/

Testes: `.venv\Scripts\python manage.py test apps`

## Pastas

- `config/settings/` — `base.py` (comum), `local.py` (PC), `production.py` (servidor, segredos por variável de ambiente)
- `apps/limite/` — a conta pura: limite = (FIPE − taxa) ÷ 1,05; total = lance + 5% + taxa; faixas 70/85/100%
- `apps/fipe/` — cliente da API da FIPE + cache por mês no banco
- `apps/leiloes/` — leiloeiro, leilão, lote; `selectors.catalogo()` entrega o que o navegador baixa

Avisos do lote (sinistro, documento, estado) só aparecem para a pessoa: não mexem no limite.
