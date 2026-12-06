"""Um jeito só de virar JSON: a API (config.api) e o tempo real usam este mesmo codificador.
Assim a tela recebe o mesmo formato pelos dois caminhos (dinheiro como número, data igual)."""

import json
from decimal import Decimal
from typing import Any

from ninja.responses import NinjaJSONEncoder
from pydantic import BaseModel


class Codificador(NinjaJSONEncoder):
    def default(self, o):
        # Dinheiro é Decimal por dentro (conta exata) e número no JSON (a tela só formata).
        return float(o) if isinstance(o, Decimal) else super().default(o)


def para_json(esquema: BaseModel) -> dict[str, Any]:
    """O que vai pelo tempo real: o esquema passado pelo mesmo codificador da API."""
    return json.loads(json.dumps(esquema.model_dump(), cls=Codificador))
