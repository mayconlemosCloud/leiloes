# Análise dos lotes pela IA — como funciona

A análise de cada lote fica **no banco** (`leilao.db`, tabela `analise_lote`) com **as mesmas colunas da planilha**
`leiloes_por_leiloeiro_v8.xlsx` (aba Freitas + Premissas). Toda linha é **presa ao leilão**: só dá para gravar um lote que
existe naquele leilão (lista oficial do site). Assim a IA nunca mistura carros de outros leilões.

## No painel
- **🤖 Analisar leilão (IA)**: analisa, um por vez, todos os lotes do leilão sem análise (ou só com estimativa FIPE).
- **🤖 Gerar análise (IA)** no card de um lote: analisa só aquele.

## O que a IA faz (mesmo método da planilha)
1. Lê a ficha do lote na Freitas: km, defeitos, documento, pátio e taxa do lote.
2. Busca a FIPE oficial e confere se a versão bate com o título do lote.
3. Escolhe o perfil de desconto: limpo 20% · mecânico/elétrico 30% · sinistro/blindado 35% · grave/estrutural 40%.
4. Classifica a exposição aos carros chineses (Alta +5%, Média +2%, Baixa 0; +3% se o modelo já está caindo).
5. Dá a nota de 0 a 10 e uma opinião curta para uso próprio.
6. **Não escreve lance.** O banco calcula:
   - valor de leilão = FIPE × (1 − desconto);
   - lance máximo = (valor de leilão − taxa) / 1,05;
   - lance bom = 70% do máximo; lance médio = 85% do máximo.

Frete, transferência e reparo nunca entram na conta.

## CRUD (para a IA ou outro programa) — http://localhost:8766
| Ação | Chamada |
|---|---|
| Colunas, premissas e regra | `GET /api/analise/campos` |
| Dados de um lote (ficha + FIPE) | `GET /api/lote_info?leilao=8204&lote=34` |
| Ler todas | `GET /api/analise?leilao=8204` |
| Ler uma | `GET /api/analise?leilao=8204&lote=34` |
| Criar/atualizar campos | `POST /api/analise?leilao=8204&lote=34&autor=ia` com JSON `{"carro": "...", "perfil_desconto": "...", ...}` |
| Substituir a linha toda | `PUT /api/analise?leilao=8204&lote=34` com JSON |
| Apagar | `DELETE /api/analise?leilao=8204&lote=34` |

Campos de lance enviados (`lance_*`, `valor_leilao`...) são ignorados: o banco recalcula sempre.

## Credencial da IA
`ANTHROPIC_API_KEY` no ambiente ou o Claude Code logado no PC (`claude` → `/login`).
