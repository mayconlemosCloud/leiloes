"""Importa para o SQLite tudo o que o painel precisa ANTES do leilão:
- lista de lotes do site (1 consulta por leilão; guarda cópia em fontes/lista_<id>.html para rodar sem internet)
- análise da planilha (fontes/faixas.json + fontes/estudo.json, exportados de leiloes_por_leiloeiro_v8.xlsx)
- estimativa pela FIPE oficial para TODOS os lotes fora da planilha (motos/caminhões marcados como tal)
- histórico de lances já salvo (fontes/reprise_<id>.json)
Uso: python importar.py 8204 [8208 8209] [--offline]
"""
import json, os, sys, time
import db, freitas as fsite, fipe_est

D = os.path.dirname(os.path.abspath(__file__))
F = os.path.join(D, 'fontes')
NOMES = {8204: ('Freitas 30/11 – Bradesco', '2026-11-30'), 8208: ('Freitas 01/12 – Financeiras', '2026-12-01'),
         8209: ('Freitas 02/12 – Financeiras', '2026-12-02')}
VIDEOS = {8204: 'SbFwu4NrExw'}   # gravação conhecida de cada leilão

def carregar_json(nome, padrao):
    p = os.path.join(F, nome)
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else padrao

def lista_site(lid, offline=False):
    cache = os.path.join(F, f'lista_{lid}.html')
    if not offline:
        try:
            h = fsite.pegar(fsite.URL_LISTA.format(id=lid))
            open(cache, 'w', encoding='utf-8').write(h)
        except Exception as e:
            print(f'  site indisponível ({e}); usando cópia salva', flush=True)
    if not os.path.exists(cache): return {}, 'sem lista salva'
    return fsite.ler_lista(open(cache, encoding='utf-8').read())

def importar(lid, offline=False, log=print):
    t0 = time.time()
    faixas = carregar_json('faixas.json', {'lotes': {}})['lotes']
    estudo = carregar_json('estudo.json', {})
    lotes, aviso = lista_site(lid, offline)
    if aviso: log(f'  aviso: {aviso}')
    nome, data = NOMES.get(lid, (f'Leilão {lid}', None))
    db.salvar_leilao(lid, nome if lid in NOMES or not (db.leilao(lid) or {}).get('nome') else None, data, VIDEOS.get(lid))
    db.salvar_lotes(lid, lotes.values())
    cont = {'planilha': 0, 'fipe': 0, 'sem': 0, 'moto': 0, 'caminhao': 0, 'nao_confere': 0}
    for n, l in sorted(lotes.items()):
        k = f'F{lid}-{n}'
        veic = fipe_est.tipo_veiculo(l['titulo'])
        if k in faixas:
            dados = dict(faixas[k], **estudo.get(k, {}))
            mf = dados.get('modelo_fipe')
            conf = fipe_est.modelo_confere(l['titulo'], mf) if mf else None
            av = None if conf is not False else f'versão FIPE da planilha ("{mf}") não confere com o título do site'
            if conf is False: cont['nao_confere'] += 1
            db.salvar_analise(lid, n, 'planilha', veic, dados, conf, av); cont['planilha'] += 1
            continue
        if veic != 'carro':
            db.salvar_analise(lid, n, 'sem', veic, None, None, ('moto' if veic == 'moto' else 'caminhão') + ' — fora da análise de carros')
            cont[veic] += 1; continue
        try:
            dados, conf, av = fipe_est.estimar(l['titulo'], l['ano'], l['status'])
        except Exception as e:
            dados, conf, av = None, None, f'FIPE indisponível agora ({str(e)[:80]})'
        if dados: dados.update(estudo.get(k, {})); cont['fipe'] += 1
        else: cont['sem'] += 1
        if conf is False: cont['nao_confere'] += 1
        db.salvar_analise(lid, n, 'fipe' if dados else 'sem', veic, dados, conf, av)
    # histórico de lances já baixado antes (reprise)
    rp = carregar_json(f'reprise_{lid}.json', {})
    c = db.con(); c.execute('BEGIN')
    for n, ls in rp.items():
        for ts, v in ls: c.execute('INSERT OR IGNORE INTO lances VALUES (?,?,?,?,?)', (lid, int(n), ts, v, 'site'))
    c.execute('COMMIT')
    log(f'Leilão {lid}: {len(lotes)} lotes · planilha {cont["planilha"]} · estimados pela FIPE {cont["fipe"]} · sem estimativa {cont["sem"]}'
        f' · motos {cont["moto"]} · caminhões {cont["caminhao"]} · versão FIPE não confere {cont["nao_confere"]} · {time.time() - t0:.1f} s')
    return cont

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    for lid in (args or ['8204']):
        importar(int(lid), offline='--offline' in sys.argv)
