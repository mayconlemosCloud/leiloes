"""Painel 2 dos leilões — arquitetura em camadas.

    dominio/  regras puras (sem I/O): contas da planilha, "o vídeo manda", leitura da tela, ficha do lote
    portas.py interfaces que os casos de uso esperam (repositórios, leiloeiro, FIPE, vídeo, OCR, IA)
    casos/    casos de uso: abrir vídeo, ler a tela, analisar lote em etapas, importar leilão, acompanhar o site
    infra/    adaptadores: SQLite, site da Freitas, FIPE oficial, YouTube/yt-dlp, OCR do Windows, Claude
    http/     camada HTTP fina: cada rota só chama um caso de uso
    montagem  liga tudo (único lugar que conhece as classes concretas)

Para trocar ou somar uma fonte (outro leiloeiro, OLX, IA local), escreva um adaptador em infra/ que siga a porta
e troque só a montagem.
"""

from . import config as _config      # deixa as regras da planilha (leiloes/dados) importáveis
