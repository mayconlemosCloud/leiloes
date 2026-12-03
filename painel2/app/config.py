"""Caminhos e configurações (lidos do ambiente). Único lugar que mexe em sys.path."""
import os, sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))          # leiloes/painel2
DADOS = os.path.normpath(os.path.join(RAIZ, '..', 'dados'))                # regras e cache FIPE da planilha
FONTES = os.path.join(RAIZ, 'fontes')                                       # cópias offline (lista do site, planilha)
FOTOS = os.environ.get('LEILAO_FOTOS', os.path.join(RAIZ, 'fotos'))         # fotos que o usuário colou na ficha do lote
WEB = os.path.join(RAIZ, 'web')                                             # páginas, CSS e JS
BANCO = os.environ.get('LEILAO_DB', os.path.join(RAIZ, 'leilao.db'))
PORTA = int(os.environ.get('PORT', 8766))
IA_LIGADA = os.environ.get('PAINEL_IA', '0') == '1'                         # IA opcional (custo): desligada por padrão
MODELO_IA = 'claude-opus-5-5'

if DADOS not in sys.path: sys.path.insert(0, DADOS)                          # bt_fipe, chines, opiniao
