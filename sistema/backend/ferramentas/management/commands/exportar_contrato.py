"""Grava o contrato da API (OpenAPI). O front gera os tipos dele com `npm run contrato`.
A CI roda os dois e falha se o arquivo mudar: front e back nunca ficam fora de sintonia."""

import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from config.api import api

PADRAO = Path(settings.BASE_DIR).parent / 'contrato' / 'openapi.json'


class Command(BaseCommand):
    help = 'Grava o contrato OpenAPI da API em sistema/contrato/openapi.json'

    def add_arguments(self, parser):
        parser.add_argument('--saida', default=str(PADRAO))

    def handle(self, *args, saida: str, **opcoes):
        caminho = Path(saida)
        caminho.parent.mkdir(parents=True, exist_ok=True)
        contrato = api.get_openapi_schema(path_prefix='/api/')
        texto = json.dumps(contrato, ensure_ascii=False, indent=2, sort_keys=True) + '\n'
        # newline='\n': o mesmo arquivo no Windows e no Linux da CI (senão o Windows grava CRLF).
        caminho.write_text(texto, encoding='utf-8', newline='\n')
        self.stdout.write(f'Contrato gravado em {caminho}')
