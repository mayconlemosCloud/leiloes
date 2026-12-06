"""Tipos do contrato da API usados por vários módulos."""

from decimal import Decimal
from typing import Annotated

from pydantic import WithJsonSchema

# Dinheiro: Decimal por dentro (conta exata); no contrato e no JSON é número.
# Quem converte é o nucleo.saida.Codificador, o mesmo para a API e para o tempo real.
Reais = Annotated[Decimal, WithJsonSchema({'type': 'number'})]
