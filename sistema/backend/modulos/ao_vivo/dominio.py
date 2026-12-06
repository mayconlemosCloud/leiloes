"""Regras do ao vivo. Puras: sem Django, sem banco, sem rede."""

LEITURAS_PARA_TROCAR = 2


def lance_aceito(atual, novo):
    """No mesmo lote o lance só sobe. Leitura menor que a de agora é erro de leitura do vídeo
    (ex.: pegou a logística R$ 350 no lugar do lance) e é ignorada."""
    return novo is not None and (atual is None or novo >= atual)


def lote_confirmado(atual: int | None, recentes: list[int | None]) -> int | None:
    """O vídeo manda, mas uma leitura só não troca o lote: as últimas precisam concordar.
    Assim um erro do OCR não pula o placar para outro carro. `recentes` vai da mais antiga para a mais nova."""
    ultimas = recentes[-LEITURAS_PARA_TROCAR:]
    if len(ultimas) == LEITURAS_PARA_TROCAR and ultimas[0] is not None and len(set(ultimas)) == 1:
        return ultimas[0]
    return atual
