"""Regras da ficha do lote (puras, sem IA): categoria do defeito -> perfil de desconto, nota e opinião.
Mesmas regras da planilha v8 (categorias do build_v10.py e nota/opinião do opiniao.py, em leiloes/dados).
A leitura do HTML da ficha é de cada leiloeiro (infra/freitas.py); aqui só entra o texto já separado."""
import re

GRAVE = r'MOTOR E C[AÂ]MBIO DANIFICAD|BLOCO DO MOTOR|BIELA|QUEIMANDO|CABECOTE|CABEÇOTE|AGUA NO CARTER|ÁGUA NO CÁRTER|MOTOR PARCIALMENTE DESMONTADO|PEÇAS DO MOTOR|ALAGAMENTO|MISTURANDO ÓLEO|MOTOR DANIFICADO|BATENDO VALVULAS|MOTOR FALTANDO|SEM MOTOR|MOTOR:\s*DANIFICADO|MOTOR:\s*DEPENADO|MOTOR:\s*PARCIAL|INC[ÊE]NDIO|ENCHENTE|MOTOR DESMONTADO'
ESTR = r'DANOS ESTRUTURAIS|DANOS E REPAROS ESTRUTURAIS|LONGARINA|AMASSADO'
MEC = r'C[AÂ]MBIO:?[^A-Z]*(AUTOM[AÁ]TICO[^A-Z]*)?DANIFICAD|ARREFECIMENTO|CORREIA|ARRANQUE|ELÉTRICA|HIDRAULICO|HIDRÁULICO|ESCAPAMENTO|AIR BAG|AIRBAG|ALAVANCA DO CÂMBIO|BLINDADO, SEM GARANTIA|MOTOR NÃO ORIGINAL|INJEÇÃO|GRANIZO|FERRUGEM|ENFERRUJADO'
LEVE = r'PARA.?BRISA|SEM CHAVE|ESTEPE|SELO|ETIQ|KIT G|CADASTRAMENTO|AR CONDICIONADO|ALTERAÇÃO NO DOCUMENTO|IPVA, DPVAT'
PERFIL = {'Grave (motor)': 'Desconto – Defeito grave ou estrutural', 'Estrutural': 'Desconto – Defeito grave ou estrutural',
          'Mecânico/elétrico': 'Desconto – Defeito mecânico/elétrico'}
GRAVIDADES = ['Bom', 'Leve', 'Mecânico/elétrico', 'Estrutural', 'Grave (motor)']

def categoria(obs):
    o = (obs or '').upper()
    if re.search(GRAVE, o): return 'Grave (motor)'
    if re.search(ESTR, o): return 'Estrutural'
    if re.search(MEC, o): return 'Mecânico/elétrico'
    if re.search(LEVE, o): return 'Leve'
    return 'Bom'

def perfil(obs, status='', titulo=''):
    """-> (categoria, perfil de desconto)."""
    cat = categoria(obs)
    u = f'{obs} {status} {titulo}'.upper()
    if cat in PERFIL and cat != 'Mecânico/elétrico': return cat, PERFIL[cat]
    if re.search(r'SINISTRO|BLIND|SUCATA|M[ÉE]DIA MONTA|GRANDE MONTA', u): return cat, 'Desconto – Sinistro recuperado ou blindado'
    return cat, PERFIL.get(cat, 'Desconto – Carro limpo')

def documento(obs):
    """problemas de documento escritos nas observações -> 'Normal' ou a lista."""
    import opiniao
    doc = opiniao.doc_prazo(obs)
    u = (obs or '').upper()
    probs = [x for x, rx in (('sinistro', r'SINISTRO'), ('remarcação de chassi', r'REMARCA'), ('débitos', r'D[ÉE]BITO'),
                             ('restrição', r'RESTRI[ÇC][ÃA]O'), ('alteração no documento', r'ALTERAÇÃO NO DOCUMENTO'),
                             ('roubo/furto recuperado', r'ROUBO|FURTO'), ('cor diferente do documento', r'COR DO VE[IÍ]CULO DIVER'),
                             ('motor diferente do documento', r'MOTOR INSTALADO N[ÃA]O PERTENCE|MOTOR N[ÃA]O ORIGINAL'),
                             ('kit GNV sem certificado', r'GNV SEM CERTIFICADO')) if re.search(rx, u)]
    return ', '.join(([] if doc == 'Normal' else [doc]) + probs) or 'Normal'

def nota_opiniao(ficha, carro, ano, fipe=None, olx=None, olx_n=0):
    """nota 0–10 e opinião em palavras simples (mesmo texto da planilha). -> (nota, opinião, revenda)."""
    import opiniao
    r = dict(obs=ficha.get('obs') or '', cat=categoria(ficha.get('obs')), ano=ano, km=ficha.get('km'), fipe=fipe, olx=olx, olxn=olx_n or 0)
    nota, txt, liq, _ = opiniao.avaliar(r, 'Freitas', carro or '')
    return nota, txt, liq

def chineses(carro, tipo, ano_mod):
    """exposição aos carros chineses (regra da planilha). -> (exposição, já caindo, texto)."""
    if tipo in ('Moto', 'Caminhão'): return 'Baixa', 'Não', 'não se aplica'
    import chines
    exp, caindo, txt, _ = chines.analisar(carro, {'Caminhonete': 'Caminhonete', 'SUV': 'SUV'}.get(tipo, 'Passeio'), ano_mod, None)
    txt = txt.replace('Modelo/versão não é mais vendido 0 km (fora de linha): a revenda depende só do mercado de usados.',
                      'Sem histórico de 6 meses da FIPE/0 km deste modelo aqui.')
    return exp, caindo, txt
