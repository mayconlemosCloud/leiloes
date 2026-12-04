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

- `apps/moldes/` — molde de tela por leiloeiro (regiões em fração); `GET /api/moldes/<leiloeiro>/`
- `frontend/` — o que roda no navegador: `comum/leitura.js` (regras da tela) e `ao_vivo/ocr.js` (recorte + Tesseract.js).
  Testes: `cd frontend; node --test`

Teste do OCR com quadros reais da Freitas (só no PC): http://127.0.0.1:8800/teste/ocr/
Resultado em 04/12/2026: 9 de 9 quadros certos (lote, valor e fase), ~0,6 s por quadro.

Avisos do lote (sinistro, documento, estado) só aparecem para a pessoa: não mexem no limite.
