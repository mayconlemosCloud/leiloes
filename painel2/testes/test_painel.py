"""Testes do painel 2. Rodar:  cd leiloes/painel2 && python -m pytest -q testes
Os quadros em testes/quadros são imagens reais da gravação SbFwu4NrExw (leilão 8204, 30/11/2026).
"""
import os, sys, time
import pytest

D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, D)
os.environ['OFFLINE'] = '1'          # FIPE só do cache: testes não usam internet
import db, quadro, cena, vod, fipe_est

Q = os.path.join(D, 'testes', 'quadros')
VIDEO = 'SbFwu4NrExw'

@pytest.fixture
def banco(tmp_path):
    antigo = db.ARQ
    db.usar(str(tmp_path / 'teste.db'))
    yield db
    db.usar(antigo)

@pytest.fixture
def lotes8204(banco):
    import importar
    importar.importar(8204, offline=True, log=lambda *a: None)
    return db.titulos(8204)

# ---------------- OCR em quadros reais ----------------
CASOS = [   # t do vídeo -> (lote, valor na tela, fase) — valor = lance atual ou, sem lance ainda, o lance inicial
    (10, 1, 131000, 'ABERTO'),            # antes de começar: a transmissão fica na tela do lote 1 (Rampage)
    (800, 1, 131000, 'EM PREGÃO'),
    (1214, 6, 43000, 'DOU-LHE DUAS'),
    (2860, 40, 39000, 'EM PREGÃO'),       # Virtus acabou de entrar: "Confirme o Lance Inicial R$ 39.000" = ainda sem lance
    (2872, 40, 39000, 'DOU-LHE DUAS'),    # ainda o lance inicial
    (2890, 40, 38000, 'EM PREGÃO'),
    (3600, 51, 24000, 'CONDICIONAL'),
    (4400, 60, 129000, 'DOU-LHE DUAS'),
    (5200, 71, 17500, 'DOU-LHE UMA'),
]

@pytest.mark.parametrize('t,lote,lance,fase', CASOS)
def test_ocr_quadro_real(t, lote, lance, fase, lotes8204):
    r = quadro.conferir(quadro.ler_png(open(os.path.join(Q, f't{t}.png'), 'rb').read()), lotes8204)
    assert (r['lote'], r['lance'] or r.get('inicial'), r['fase']) == (lote, lance, fase)

def test_lance_inicial_nao_vira_lance(lotes8204):
    for t in (2860, 2872):
        r = quadro.ler_png(open(os.path.join(Q, f't{t}.png'), 'rb').read())
        assert r['lance'] is None and r['inicial'] == 39000
        c = cena.montar(dict(r, t=t, quando=time.time(), ok=1))
        assert c['estado'] == 'ok' and c['lote'] == 40 and not c['tem_lance'] and c['inicial'] == 39000

def test_ao_vivo_pedaco_hls():
    """caminho da live: pedaço .ts de 5 s (como o HLS entrega) -> quadro -> OCR."""
    dados = open(os.path.join(Q, 'live_2870.ts'), 'rb').read()
    r = quadro.ler_png(quadro.png_de_ts(dados, 2.0))
    assert r['lote'] == 40 and r['fase'] in ('HOMOLOGANDO', 'DOU-LHE UMA', 'DOU-LHE DUAS', 'EM PREGÃO')

# ---------------- o vídeo manda ----------------
def _leit(t, lote, lance=None, fase='EM PREGÃO', quando=None, erro=None):
    return dict(video=VIDEO, t=t, quando=quando or time.time(), ok=0 if erro else 1, lote=lote, lance=lance, fase=fase, titulo='', erro=erro)

def test_troca_de_lote_segue_o_video(banco, lotes8204):
    import server
    banco.salvar_leitura(VIDEO, 2850, _leit(2850, 39, 10500))
    banco.salvar_leitura(VIDEO, 2862, _leit(2862, 40, None))
    banco.salvar_leitura(VIDEO, 2890, _leit(2890, 40, 39000, 'DOU-LHE DUAS'))
    # lances online do lote 1 (Rampage) e do 44 acontecendo "agora" no site NÃO mudam o lote do card
    banco.lance_site(8204, 1, 132000, time.time()); banco.lance_site(8204, 44, 19000, time.time())
    assert server.cena_reprise(8204, VIDEO, 2851)['lote'] == 39
    c = server.cena_reprise(8204, VIDEO, 2890.5)
    assert (c['lote'], c['lance'], c['fase']) == (40, 39000, 'DOU-LHE DUAS')
    c = server.cena_reprise(8204, VIDEO, 2863)          # Virtus entrou e ainda sem valor lido: nada de herdar o valor do lote 39
    assert c['lote'] == 40 and c['lance'] is None

def test_falha_de_leitura_mostra_lendo_e_ultimo_lote(banco, lotes8204):
    import server
    server.mostrado.clear()
    banco.salvar_leitura(VIDEO, 2872, _leit(2872, 40, 39000, 'DOU-LHE DUAS'))
    assert server.cena_reprise(8204, VIDEO, 2872.2)['lote'] == 40
    # o YouTube trocou o formato / o OCR falhou neste ponto
    banco.salvar_leitura(VIDEO, 2900, _leit(2900, None, erro='não consegui ler a imagem do vídeo agora'))
    banco.lance_site(8204, 1, 133000, time.time())      # site com lance novo em OUTRO lote
    c = server.cena_reprise(8204, VIDEO, 2900.1)
    assert c['estado'] == 'lendo' and c['lote'] is None
    assert c['ultimo_lote'] == 40 and c['ha'] is not None and c['ha'] <= 2
    assert 'não consegui' in c['motivo']

def test_ponto_ainda_nao_lido_nao_inventa_lote(banco, lotes8204):
    import server
    server.mostrado.clear()
    c = server.cena_reprise(8204, VIDEO, 4000)           # nada lido ainda neste ponto (e nenhum antes)
    assert c['estado'] == 'lendo' and c['lote'] is None and c['ultimo_lote'] is None

def test_varredura_de_fundo_nao_vira_ultimo_lote(banco, lotes8204):
    """bug da Rampage: leituras de fundo (outros pontos do vídeo) não podem aparecer como 'último lote lido'."""
    import server
    server.mostrado.clear()
    banco.salvar_leitura(VIDEO, 2872, _leit(2872, 40, 39000))
    server.cena_reprise(8204, VIDEO, 2872.3)
    banco.salvar_leitura(VIDEO, 15, _leit(15, 1, 131000))            # varredura leu o começo do vídeo depois
    c = server.cena_reprise(8204, VIDEO, 2950)
    assert c['estado'] == 'lendo' and c['ultimo_lote'] == 40

def test_duas_abas_nao_se_misturam(banco, lotes8204):
    import server
    server.mostrado.clear()
    banco.salvar_leitura(VIDEO, 1033, _leit(1033, 3, 95000))
    banco.salvar_leitura(VIDEO, 2890, _leit(2890, 40, 39000))
    assert server.cena_reprise(8204, VIDEO, 1033.2, 'A')['lote'] == 3
    assert server.cena_reprise(8204, VIDEO, 2890.2, 'B')['lote'] == 40
    c = server.cena_reprise(8204, VIDEO, 3333, 'B')        # aba B pulou para um ponto ainda não lido
    assert c['estado'] == 'lendo' and c['ultimo_lote'] == 40   # o 3 é da outra aba

def test_tela_sem_numero_de_lote():
    c = cena.montar(_leit(100, None), ultima_ok=dict(lote=40, quando=time.time() - 5, lance=39000))
    assert c['estado'] == 'lendo' and c['ultimo_lote'] == 40 and 4 <= c['ha'] <= 6

def test_numero_lido_errado_nao_vira_outro_lote(lotes8204):
    r = quadro.conferir(dict(lote=999, lance=1000, fase='', titulo='XYZ'), lotes8204)
    assert r['lote'] is None
    r = quadro.conferir(dict(lote=None, lance=1000, fase='', titulo='VW/VIRTUS CL AD, 18/19, PLACA'), lotes8204)
    assert r['lote'] == 40 and r['pelo_titulo']

def test_ao_vivo_valor_do_site_complementa():
    c = cena.montar(_leit(1, 40, 39000), site={'valor': 40000, 'ts': time.time()})
    assert c['lote'] == 40 and c['lance'] == 40000 and c['fonte'] == 'site'
    c = cena.montar(_leit(1, 40, 39000), site={'valor': 30000, 'ts': time.time()})   # valor velho do site não derruba a tela
    assert c['lance'] == 39000 and c['fonte'] == 'tela'

# ---------------- formato da gravação ----------------
def test_formato_pedacos_e_arquivo():
    frag = dict(format_id='135', fragments=[{'url': 'http://x/1'}, {'url': 'http://x/2'}], protocol='http_dash_segments')
    inteiro = dict(format_id='135', url='https://x/v.mp4', protocol='https')
    a = vod.montar('V', dict(duration=10, formats=[frag]))
    b = vod.montar('V', dict(duration=10, formats=[inteiro]))
    c = vod.montar('V', dict(duration=10, formats=[]))
    assert (a['formato'], len(a['vfrags']), a['vurl']) == ('pedaços', 2, None)
    assert (b['formato'], b['vfrags'], b['vurl']) == ('arquivo inteiro', [], 'https://x/v.mp4')
    assert c['formato'] == 'sem vídeo'

def test_formato_mudou_renova_e_le(monkeypatch, lotes8204):
    """1ª tentativa não devolve imagem (link do formato antigo morreu) -> renova a info do vídeo e lê."""
    png = open(os.path.join(Q, 't2872.png'), 'rb').read()
    chamadas = []
    def info(video, renovar=False):
        chamadas.append(renovar)
        return {'video': video, 'vurl': 'https://novo' if renovar else 'https://velho', 'vfrags': []}
    monkeypatch.setattr(quadro, 'png_vod', lambda c, t: png if c['vurl'] == 'https://novo' else b'')
    r = quadro.ler_vod(VIDEO, 2872, info=info, titulos=lotes8204)
    assert chamadas == [False, True] and r['lote'] == 40

def test_sem_video_devolve_erro_sem_quebrar():
    r = quadro.ler_vod(VIDEO, 10, info=lambda v, renovar=False: {'video': v, 'vfrags': [], 'vurl': None})
    assert 'erro' in r and 'lote' not in r

# ---------------- análise antes do leilão ----------------
def test_todos_os_lotes_tem_analise_ou_motivo(lotes8204):
    ls = db.lotes(8204)
    assert len(ls) == 85
    for l in ls:
        assert l['faixa'] or l['aviso'], l['lote']
    l34 = next(l for l in ls if l['lote'] == 34)              # VW Fox 2011 ficava "sem análise" no painel antigo
    assert l34['origem'] == 'fipe' and l34['faixa']['maximo'] > 0 and 'Fox' in l34['faixa']['nome']
    assert next(l for l in ls if l['lote'] == 17)['veiculo'] == 'moto'
    assert next(l for l in ls if l['lote'] == 60)['veiculo'] == 'caminhao'

def test_regra_do_limite():
    f = fipe_est.faixa(100000)            # limite = (FIPE × (1 − 20%) − taxa) / 1,05
    assert f['maximo'] == round((80000 - 2350) / 1.05)
    mx = (80000 - 2350) / 1.05
    assert f['bom'] == round(mx * 0.70) and f['medio'] == round(mx * 0.85)

@pytest.mark.parametrize('tit,fipe,ok', [
    ('VW/NOVO FOX TL MA', 'Gol (novo) 1.0 Mi Total Flex 8V 4p', False),
    ('HONDA/ADV 160', 'HR-V EXL 1.8', False),
    ('I/AUDI Q3 2.0TFSI', 'RS Q3 2.5 TFSI Quattro S-tronic 5p', False),
    ('I/FORD FUSION TITGTDIFWD', 'Fusion Titanium 2.0 GTDI Eco. Fwd Aut.', True),
    ('VW/FOX 1.6 PRIME GII', 'Fox PRIME/Hghi. IMOTION 1.6 T.Flex 8V 5p', True),
])
def test_versao_fipe_confere_com_titulo(tit, fipe, ok):
    assert fipe_est.modelo_confere(tit, fipe) is ok

# ---------------- desempenho do SQLite ----------------
def test_desempenho_sqlite(banco):
    n = 2000
    t0 = time.perf_counter()
    for i in range(n): banco.salvar_leitura(VIDEO, float(i), _leit(float(i), 40, 39000))
    escrita = (time.perf_counter() - t0) / n * 1000
    t0 = time.perf_counter()
    for i in range(n): banco.leitura_perto(VIDEO, i + 0.3)
    leitura = (time.perf_counter() - t0) / n * 1000
    print(f'\nSQLite: escrita {escrita:.3f} ms/leitura de tela · busca {leitura:.3f} ms')
    assert escrita < 20 and leitura < 5          # 1 escrita por segundo: folga enorme

# ---------------- outro leilão pelo link / análise de IA ----------------
def test_link_de_outro_leilao():
    import server
    assert server.ler_link('https://www.freitasleiloeiro.com.br/Leiloes/ListarLotes?LeilaoId=8208&Nome=') == (8208, None)
    assert server.ler_link('https://www.freitasleiloeiro.com.br/Leiloes/LoteDetalhes?leilaoId=8209&loteNumero=3')[0] == 8209
    assert server.ler_link('https://www.youtube.com/live/SbFwu4NrExw?si=x') == (None, 'SbFwu4NrExw')
    assert server.ler_link('https://youtu.be/SbFwu4NrExw')[1] == 'SbFwu4NrExw'

def test_ia_linha_e_crud_seguem_a_planilha(lotes8204):
    """a IA só escreve as colunas; os lances saem da regra da planilha e o lote precisa ser DESTE leilão."""
    import ia, analise
    info = {'lote': dict(leilao=8204, lote=34, titulo='VW/FOX 1.6 PRIME GII', ano='2011/2012', status='VENDIDO', valor=21500),
            'fipe': {'modelo': 'Fox PRIME 1.6', 'valor': 30000.0, 'confere_titulo': True}, 'leilao_nome': 'Freitas 30/11'}
    r = dict(carro='VW Fox Prime 1.6', tipo='Passeio', km=150000, nota=6, opiniao='ok', revenda='Alta', defeitos='Correia dentada com ruído',
             gravidade='Mecânico/elétrico', documento='Normal', patio='Itu/SP', taxa=2500, perfil_desconto='Desconto – Defeito mecânico/elétrico', fipe_confere=True)
    d, aviso = ia.linha(info, r)
    salvo = analise.gravar(8204, 34, dict(d, lance_maximo=999999), origem='ia')          # lance enviado pela IA é ignorado
    assert aviso is None and salvo['desconto_aplicado'] == 0.30 and salvo['exposicao_chineses'] == 'Baixa'
    assert salvo['lance_maximo'] == round((30000 * 0.70 - 2500) / 1.05)
    assert salvo['lance_bom'] == round(salvo['lance_maximo'] * 0.70) and salvo['lance_medio'] == round(salvo['lance_maximo'] * 0.85)
    with pytest.raises(analise.Invalido): analise.gravar(8204, 999, {'carro': 'x'})        # lote que não existe neste leilão
    with pytest.raises(analise.Invalido): analise.gravar(8208, 34, {'carro': 'x'})        # mesmo nº, outro leilão (não importado)
    with pytest.raises(analise.Invalido): analise.gravar(8204, 34, {'nota': 11}, origem='manual')
    d2, aviso2 = ia.linha(info, dict(r, fipe_confere=False))                              # FIPE não confere: sem lance
    assert aviso2 and 'fipe' not in d2

def test_crud_planilha_suv_chines(lotes8204):
    import analise
    # Compass da planilha: perfil limpo 20% + chineses alta 5% + já caindo 3% = 28%
    a = analise.gravar(8204, 3, {'perfil_desconto': 'Desconto – Carro limpo', 'exposicao_chineses': 'Alta', 'ja_caindo': 'Sim', 'desconto_total': None,
                                 'fipe': 138930, 'taxa': 2350}, origem='ia')
    assert round(a['desconto_aplicado'], 2) == 0.28 and a['lance_maximo'] == 93028          # mesmo valor da planilha v8

def test_ia_nunca_trava_por_campo_mal_escrito(lotes8204):
    """a IA escreveu 'não informado' no km: grava assim mesmo (km vazio), nunca trava a análise."""
    import analise
    r = analise.gravar(8204, 2, {'carro': 'Audi Q3 2.0 TFSI', 'km': 'não informado', 'taxa': 'R$ 2.350,00', 'nota': '11', 'fipe': '85 mil'}, origem='ia')
    assert r['km'] is None and r['taxa'] == 2350 and r['nota'] == 10 and r['fipe'] == 85000 and r['lance_maximo']
    r = analise.gravar(8204, 2, {'km': 'cerca de 85.000 km', 'olx_n': 'muitos'}, origem='ia')
    assert r['km'] == 85000 and r['olx_n'] is None and 'não é número' in r['aviso']
    with pytest.raises(analise.Invalido): analise.gravar(8204, 2, {'km': 'abc'}, origem='manual')   # na correção à mão avisa na hora

@pytest.mark.parametrize('txt,num', [('85.000 km', 85000), ('R$ 2.350,00', 2350), ('20%', 20), ('0,20', 0.2), ('0.28', 0.28),
                                     ('85 mil', 85000), ('não informado', None), (120000, 120000), ('2350.5', 2350.5)])
def test_numero_como_as_pessoas_escrevem(txt, num):
    import analise
    assert analise.numero(txt) == num

# ---------------- análise automática em etapas (grátis, nunca trava) ----------------
def test_ficha_real_lida_pelas_regras():
    import regras
    f = regras.ler_ficha(open(os.path.join(D, 'testes', 'ficha_8204_40.txt'), encoding='utf-8').read())
    assert f['taxa'] == 2350 and f['patio'].endswith('/SP') and 'DANOS ESTRUTURAIS' in f['defeitos'] and '40 dias' in f['documento']
    assert regras.perfil(f['obs'])[1] == 'Desconto – Defeito grave ou estrutural'
    nota, txt, _ = regras.nota_opiniao(f, 'VW Virtus Comfortline TSI', '2018/2019', 73842)
    assert nota <= 5 and 'ESTRUTURAL' in txt

def test_etapas_gravam_aos_poucos_e_nao_travam(lotes8204, monkeypatch):
    """a ficha do site falha: FIPE, chineses e nota continuam e ficam gravados; o passo a passo mostra o que faltou."""
    import ia, freitas, analise
    def sem_site(*a): raise RuntimeError('site fora do ar')
    monkeypatch.setattr(freitas, 'detalhes', sem_site)
    monkeypatch.setitem(ia.usar_ia, 'ligada', False)
    st = {'estado': 'gerando', 'passos': [], 'msg': ''}
    r = ia.analisar(8204, 34, st)
    estados = {p['nome']: p['estado'] for p in st['passos']}
    assert estados['FIPE oficial'] == 'ok' and estados['ficha do lote (defeitos, taxa, km, documento)'] == 'erro'
    assert estados['nota e opinião (regras da planilha)'] == 'ok' and st['estado'] == 'pronto' and 'faltou' in st['msg']
    assert r['origem'] == 'auto' and r['fipe'] and r['lance_maximo'] and r['nota'] is not None

def test_fipe_que_nao_confere_procura_a_versao_certa(lotes8204, monkeypatch):
    """Audi Q3 2.0 TFSI: a 1ª busca trazia RS Q3 2.5; agora escolhe uma versão 2.0 que confere e avisa para conferir."""
    import ia, freitas, fipe_est
    monkeypatch.setattr(freitas, 'detalhes', lambda *a: open(os.path.join(D, 'testes', 'ficha_8204_40.txt'), encoding='utf-8').read())
    monkeypatch.setitem(ia.usar_ia, 'ligada', False)
    ops = fipe_est.opcoes('I/AUDI Q3 2.0TFSI', '2014/2014')
    assert ops[0]['confere'] and '2.0' in ops[0]['modelo'] and not any(o['confere'] and 'RS' in o['modelo'] for o in ops)
    st = {'estado': 'gerando', 'passos': [], 'msg': ''}
    r = ia.analisar(8204, 2, st)
    assert r['fipe'] and '2.0' in r['modelo_fipe'] and r['lance_maximo'] and 'confira' in (r['aviso'] or '')
    assert st['msg'] == 'análise completa'
