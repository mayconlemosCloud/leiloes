"""Planilha de análise ANTES do leilão (Excel com colunas fixas que o painel entende).
Fluxo: baixar o modelo já preenchido com os lotes do leilão (FIPE/estimativas) -> ajustar no Excel -> carregar de volta (arquivo + aba).
Só "Lote" é obrigatório. Se "Máximo" ficar vazio, o painel calcula pela regra fixa:
máximo = (FIPE × (1 − desconto) − taxa) / 1,05 · ótimo = 70% · bom = 85% (nunca frete/transferência/reparo).
"""
import io, re, unicodedata
from ..dominio import analise as regra
from ..dominio.veiculo import modelo_confere, tipo_veiculo

# (chave no painel, título da coluna no Excel, explicação)
COLUNAS = [
    ('lote', 'Lote', 'Nº do lote (obrigatório)'),
    ('nome', 'Carro', 'Nome curto que aparece no painel'),
    ('tipo', 'Tipo', 'Passeio, SUV, Picape, Moto, Caminhão...'),
    ('ano', 'Ano', 'Ex.: 2021/2022 (só informativo; o painel usa o ano do site)'),
    ('nota', 'Nota', '0 a 10'),
    ('fipe', 'FIPE', 'Valor FIPE em R$'),
    ('modelo_fipe', 'Versão FIPE', 'Versão exata na tabela FIPE (o painel confere com o título do lote)'),
    ('taxa', 'Taxa', 'Taxa/despesas do lote em R$ (padrão 2.350)'),
    ('desconto', 'Desconto', 'Desconto de leilão sobre a FIPE: 20% ou 0,20'),
    ('bom', 'Ótimo até', 'Lance ótimo (vazio = 70% do máximo)'),
    ('medio', 'Bom até', 'Lance bom (vazio = 85% do máximo)'),
    ('maximo', 'Máximo', 'Lance máximo já descontando comissão e taxa (vazio = calcula pela regra)'),
    ('defeitos', 'Defeitos', 'Defeitos declarados / observações'),
    ('documento', 'Documento', 'Normal, Sinistro, Remarcado...'),
    ('km', 'Km', 'Quilometragem'),
    ('olx', 'OLX', 'Preço médio em anúncios (R$)'),
    ('olx_link', 'Link OLX', 'Link de um anúncio parecido'),
    ('revenda', 'Revenda', 'Alta, Média, Baixa'),
    ('patio', 'Pátio', 'Cidade/UF do pátio'),
    ('opiniao', 'Opinião', 'Sua opinião em poucas palavras'),
]
NUM = {'lote', 'nota', 'fipe', 'taxa', 'desconto', 'bom', 'medio', 'maximo', 'km', 'olx'}

def _norm(s):
    s = unicodedata.normalize('NFKD', str(s or '')).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]', '', s)

# nomes aceitos para cada coluna (para planilhas um pouco diferentes do modelo)
APELIDOS = {k: {_norm(t), _norm(k)} for k, t, _ in COLUNAS}
APELIDOS['nome'] |= {'veiculo', 'modelo', 'carro', 'descricao'}
APELIDOS['bom'] |= {'otimo', 'lancebom', 'otimoate'}
APELIDOS['medio'] |= {'bom', 'lancemedio', 'medio', 'bomate'}
APELIDOS['maximo'] |= {'max', 'lancemaximo', 'limite', 'maximo'}
APELIDOS['defeitos'] |= {'defeito', 'obs', 'observacoes'}
APELIDOS['fipe'] |= {'tabelafipe', 'valorfipe'}
APELIDOS['modelo_fipe'] |= {'versaofipe', 'modelofipe'}
APELIDOS['lote'] |= {'n', 'no', 'numero', 'nlote'}
APELIDOS['bom'] -= {'bom'}   # "Bom" sozinho é o "Bom até" (medio); "Ótimo" é o bom (nomes herdados da planilha antiga)

def _num(v):
    if v is None or v == '': return None
    if isinstance(v, (int, float)): return float(v)
    s = str(v).replace('R$', '').replace('%', '').strip()
    if re.fullmatch(r'-?[\d.]+,\d+', s): s = s.replace('.', '').replace(',', '.')
    elif re.fullmatch(r'-?\d{1,3}(\.\d{3})+', s): s = s.replace('.', '')
    try: return float(s)
    except ValueError: return None

def abas(conteudo):
    """nomes das abas que têm a coluna 'Lote'."""
    import openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(conteudo), read_only=True, data_only=True)
    return [ws.title for ws in wb.worksheets if _cabecalho(ws)[0] is not None]

def _cabecalho(ws):
    """acha a linha de títulos (até a linha 15) -> (nº da linha, {coluna: chave})."""
    for i, row in enumerate(ws.iter_rows(min_row=1, max_row=15, values_only=True), start=1):
        mapa = {}
        for j, v in enumerate(row):
            n = _norm(v)
            if not n: continue
            for k, ap in APELIDOS.items():
                if n in ap and k not in mapa.values(): mapa[j] = k; break
        if 'lote' in mapa.values() and len(mapa) >= 2: return i, mapa
    return None, {}

def ler(conteudo, aba=None):
    """-> (aba usada, [ {chave: valor} ]) só das linhas com nº de lote."""
    import openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(conteudo), read_only=True, data_only=True)
    nomes = [ws.title for ws in wb.worksheets]
    if aba and aba not in nomes: raise ValueError(f'a planilha não tem a aba "{aba}" (tem: {", ".join(nomes)})')
    cands = [wb[aba]] if aba else wb.worksheets
    for ws in cands:
        lin, mapa = _cabecalho(ws)
        if lin is None: continue
        out = []
        for row in ws.iter_rows(min_row=lin + 1, values_only=True):
            d = {}
            for j, k in mapa.items():
                v = row[j] if j < len(row) else None
                if k in NUM: v = _num(v)
                elif v is not None: v = str(v).strip()
                if v not in (None, ''): d[k] = v
            if d.get('lote'):
                d['lote'] = int(d['lote'])
                if d.get('desconto') and d['desconto'] > 1: d['desconto'] /= 100      # "20" ou "20%" -> 0,20
                out.append(d)
        return ws.title, out
    raise ValueError('não achei nenhuma aba com a coluna "Lote"')

def completar(d, status=''):
    """preenche máximo/ótimo/bom pela regra fixa quando a planilha só trouxe FIPE/desconto/taxa."""
    d = dict(d)
    if d.get('fipe') and not d.get('maximo'):
        fx = regra.faixa_fipe(d['fipe'], status, taxa=d.get('taxa') or regra.TAXA_PADRAO, desconto=d.get('desconto'))
        fx.pop('sinistro', None)
        for k, v in fx.items(): d.setdefault(k, v)
    if d.get('maximo'):
        d.setdefault('bom', round(d['maximo'] * 0.70)); d.setdefault('medio', round(d['maximo'] * 0.85))
    d.setdefault('taxa', regra.TAXA_PADRAO)
    if d.get('defeitos') and not d.get('defeito'): d['defeito'] = d['defeitos']
    return d

class PlanilhaExcel:
    """planilha de análise ANTES do leilão: baixar o modelo já preenchido e carregar de volta (grava pelo serviço de análise)."""
    def __init__(self, servico, lotes, planilhas):
        self.servico, self.lotes, self.planilhas = servico, lotes, planilhas

    abas = staticmethod(abas)

    def importar(self, lid, conteudo, aba=None, nome=None):
        """grava as linhas da planilha como análise do leilão (substitui a estimativa daquele lote)."""
        usada, linhas = ler(conteudo, aba)
        lotes = {l['lote']: l for l in self.lotes.lotes(lid)}
        feitos, fora, avisos = 0, [], []
        for d in linhas:
            n = d.pop('lote')
            if lotes and n not in lotes: fora.append(n); continue
            l = lotes.get(n, {})
            d = completar(d, l.get('status', ''))
            conf, av = None, None
            if d.get('modelo_fipe') and l.get('titulo'):
                conf = modelo_confere(l['titulo'], d['modelo_fipe'])
                if not conf: av = 'versão FIPE da planilha ("%s") não confere com o título do site' % d['modelo_fipe']; avisos.append(n)
            veic = tipo_veiculo(l.get('titulo', '')) if l else 'carro'
            self.servico.gravar_importacao(lid, n, 'planilha', veic, d, conf, av)
            feitos += 1
        self.planilhas.salvar(lid, nome, usada, conteudo)
        return dict(aba=usada, importados=feitos, fora_do_leilao=fora, fipe_nao_confere=avisos)

    def modelo(self, lid=None):
        return modelo(self.servico.lotes_painel(lid) if lid else [], lid)


def modelo(ls, lid=None):
    """Excel modelo. Com lotes: uma linha por lote, já com o que o painel sabe (planilha/FIPE)."""
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.worksheet.datavalidation import DataValidation
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = f'Leilão {lid}' if lid else 'Leilão'
    ws.append([t for _, t, _ in COLUNAS])
    for c in ws[1]:
        c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='1F4E79'); c.alignment = Alignment(wrap_text=True, vertical='center')
    for i, (_, _, ajuda) in enumerate(COLUNAS, start=1):
        from openpyxl.comments import Comment
        ws.cell(1, i).comment = Comment(ajuda, 'painel')
    for l in ls:
        f = l['faixa'] or {}
        linha = []
        for k, _, _ in COLUNAS:
            if k == 'lote': v = l['lote']
            elif k == 'nome': v = f.get('nome') or l['titulo']
            elif k == 'ano': v = l['ano']
            elif k == 'tipo': v = f.get('tipo') or {'moto': 'Moto', 'caminhao': 'Caminhão'}.get(l['veiculo'], '')
            elif k == 'defeitos': v = f.get('defeitos') or l.get('aviso')
            else: v = f.get(k)
            linha.append(v)
        ws.append(linha)
    if not ls:
        ws.append([1, 'Fiat Argo Drive 1.0', 'Passeio', '2021/2022', 8, 62000, 'ARGO DRIVE 1.0 6V Flex', 2350, 0.20, None, None, None,
                   'Nada declarado', 'Normal', 45000, 65000, None, 'Alta', 'São Paulo/SP', 'Bom para uso; máximo calculado pela regra'])
    larg = {'Lote': 6, 'Carro': 34, 'Defeitos': 40, 'Opinião': 50, 'Versão FIPE': 34, 'Link OLX': 20}
    for i, (_, t, _) in enumerate(COLUNAS, start=1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = larg.get(t, 12)
    for i, (k, _, _) in enumerate(COLUNAS, start=1):
        col = openpyxl.utils.get_column_letter(i)
        if k in ('fipe', 'taxa', 'bom', 'medio', 'maximo', 'olx'):
            for c in ws[col][1:]: c.number_format = '"R$" #,##0'
        if k == 'desconto':
            for c in ws[col][1:]: c.number_format = '0%'
    dv = DataValidation(type='decimal', operator='between', formula1='0', formula2='10', allow_blank=True); ws.add_data_validation(dv)
    dv.add(f'{openpyxl.utils.get_column_letter(5)}2:{openpyxl.utils.get_column_letter(5)}1000')
    ws.freeze_panes = 'C2'
    aj = wb.create_sheet('Como preencher')
    aj.append(['Coluna', 'O que colocar'])
    for _, t, ajuda in COLUNAS: aj.append([t, ajuda])
    aj.append([]); aj.append(['Regra', 'Se "Máximo" ficar vazio: (FIPE × (1 − Desconto) − Taxa) / 1,05; Ótimo = 70% e Bom = 85% do máximo. Nunca frete/transferência/reparo.'])
    aj.append(['Carregar', 'No painel: "+ leilão / link" → cole o link do leilão → escolha este arquivo e a aba → Carregar planilha.'])
    aj.column_dimensions['A'].width = 14; aj.column_dimensions['B'].width = 110
    for c in aj[1]: c.font = Font(bold=True)
    b = io.BytesIO(); wb.save(b); return b.getvalue()
