<div align="center">

# 🚗 Lemos AI · Leilões de Veículos

**Acompanhe um leilão de carro ao vivo e saiba, no segundo do lance, se ainda vale a pena.**

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django_6-092E20?style=for-the-badge&logo=django&logoColor=white)
![Svelte](https://img.shields.io/badge/SvelteKit-FF3E00?style=for-the-badge&logo=svelte&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)
![Claude](https://img.shields.io/badge/Claude_AI-D97757?style=for-the-badge&logo=anthropic&logoColor=white)
![OCR](https://img.shields.io/badge/OCR-ao_vivo-6E40C9?style=for-the-badge)

</div>

---

## 💡 O problema

Num leilão ao vivo o lance sobe a cada poucos segundos. Quem está assistindo precisa decidir na hora **quanto vai pagar de verdade** (lance + comissão + taxa) e **se ainda sobra margem** em relação à FIPE. Fazer essa conta de cabeça, lote por lote, é onde se perde dinheiro.

## ✨ O que o sistema faz

| | |
|---|---|
| 🎥 **Lê a live** | OCR na imagem do vídeo (YouTube) ou no próprio site do leiloeiro: lote, lance e fase em tempo real |
| 💰 **Faz a conta certa** | Mostra o "você pagaria" e o lance máximo que ainda vale, calculado a partir da FIPE oficial |
| 🤖 **Analisa com IA** | Ficha, defeitos, fotos e versão FIPE viram nota de 0 a 10 e perfil de desconto. A IA opina, **o banco calcula** o lance |
| 🔌 **Vários leiloeiros** | Freitas, VIP e Sodré, cada um com seu adaptador |
| 📱 **Celular primeiro** | Placar ao vivo, claro e escuro, pensado para usar durante o leilão |

## 🖼️ Telas

<p align="center"><img src="design/telas-v5.png" width="720" alt="Telas do sistema no celular e no computador"></p>

<sub>Protótipo de alta fidelidade do sistema novo (celular e computador, claro e escuro).</sub>

## 🏗️ Arquitetura

<p align="center"><img src="design/arquitetura.png" width="820" alt="Arquitetura do sistema novo"></p>

```mermaid
flowchart LR
    L[📺 Live do leiloeiro] -->|vídeo / site| R[Leitor da live<br/>OCR · 1 por leilão]
    R -->|leitura| A[API Django]
    A -->|grava| DB[(PostgreSQL)]
    A -->|publica| T[Tempo real<br/>Centrifugo]
    T --> APP[📱 App SvelteKit]
    W[Trabalhador da fila<br/>IA · FIPE · anúncios] <--> DB
```

**Decisões que importam**
- 🧩 **Monólito modular**: cada assunto é um módulo (`leiloes`, `ao_vivo`, `precos`, `creditos`, `relatorios`) e um só usa o outro pela fachada `api.py`. O `import-linter` barra atalhos.
- 🧮 **Dinheiro só no servidor**: a tela só mostra, nunca recalcula.
- 📜 **Contrato OpenAPI**: os tipos do front são gerados do Django, então mudou no servidor, o front não compila.
- ♻️ **Uma leitura por leilão, não por pessoa**: o custo cresce com o número de lives, não de usuários.
- 🔒 **Estado por transição** (`django-fsm`): relatório de IA não pula de "na fila" para "pronto" na mão, e clique duplo não cobra duas vezes.

## 📂 O que tem aqui

| Pasta | Conteúdo |
|---|---|
| [`sistema/`](sistema) | 🆕 Produto novo: Django 6 + Django Ninja, SvelteKit, PostgreSQL, Centrifugo, Docker |
| [`painel/`](painel) | Painel em uso hoje: Python, SQLite, OCR, arquitetura hexagonal (domínio, portas, casos de uso, adaptadores) |
| [`design/`](design) | Protótipos, estudos de tela e diagrama de arquitetura |

## 🚀 Rodar

```powershell
cd sistema
.\dev.ps1 -Preparar   # primeira vez
.\dev.ps1             # API :8000 · fila · tela :5173
```

Detalhes em [`sistema/README.md`](sistema/README.md) e [`painel/ARQUITETURA.md`](painel/ARQUITETURA.md).

---

<div align="center"><sub>Feito por <a href="https://github.com/mayconlemosCloud">Maycon Lemos</a></sub></div>
