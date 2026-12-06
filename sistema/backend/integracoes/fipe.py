"""Tabela FIPE oficial (veiculos.fipe.org.br, a mesma API que o próprio site usa). Guarda as respostas num
arquivo de cache (a tabela só muda uma vez por mês). Devolve também o CÓDIGO FIPE e o mês, para a pessoa
conferir no site oficial ("Pesquisa por código Fipe")."""

import json
import os
import re
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

from django.conf import settings

from modulos.leiloes.dominio import norm, tokens

URL = 'https://veiculos.fipe.org.br/api/veiculos/'
TIPO = {'carro': 1, 'moto': 2, 'caminhao': 3}
BR = {
    'CHEV': 'GM - CHEVROLET',
    'CHEVROLET': 'GM - CHEVROLET',
    'GM': 'GM - CHEVROLET',
    'VW': 'VW - VOLKSWAGEN',
    'FIAT': 'FIAT',
    'FORD': 'FORD',
    'RENAULT': 'RENAULT',
    'HYUNDAI': 'HYUNDAI',
    'NISSAN': 'NISSAN',
    'TOYOTA': 'TOYOTA',
    'JEEP': 'JEEP',
    'CITROEN': 'CITROEN',
    'PEUGEOT': 'PEUGEOT',
    'HONDA': 'HONDA',
    'CHERY': 'CAOA CHERY/CHERY',
    'CAOACHERY': 'CAOA CHERY',
    'MMC': 'MITSUBISHI',
    'KIA': 'KIA MOTORS',
    'BMW': 'BMW',
    'AUDI': 'AUDI',
    'VOLVO': 'VOLVO',
    'LR': 'LAND ROVER',
    'RAM': 'RAM',
    'BYD': 'BYD',
    'GWM': 'GWM',
    'JAC': 'JAC',
    'SUZUKI': 'SUZUKI',
    'MERCEDES': 'MERCEDES-BENZ',
    'M.BENZ': 'MERCEDES-BENZ',
    'LIFAN': 'LIFAN',
    'DODGE': 'DODGE',
    'LEXUS': 'LEXUS',
    'MINI': 'MINI',
    'SSANGYONG': 'SSANGYONG',
    'PORSCHE': 'PORSCHE',
    'SUBARU': 'SUBARU',
    'CHRYSLER': 'CHRYSLER',
    'JAGUAR': 'JAGUAR',
    'YAMAHA': 'YAMAHA',
    'SHINERAY': 'SHINERAY',
    'KAWASAKI': 'KAWASAKI',
    'TRIUMPH': 'TRIUMPH',
    'DAFRA': 'DAFRA',
}

_trava = threading.Lock()
_cache: dict | None = None


def _arquivo() -> Path:
    return Path(os.environ.get('FIPE_CACHE', Path(settings.BASE_DIR) / 'fipe_cache.json'))


def _carregar() -> dict:
    global _cache
    if _cache is None:
        arq = _arquivo()
        _cache = json.loads(arq.read_text(encoding='utf-8')) if arq.exists() else {}
    return _cache


def _salvar() -> None:
    arq = _arquivo()
    tmp = arq.with_suffix('.tmp')
    tmp.write_text(json.dumps(_carregar(), ensure_ascii=False), encoding='utf-8')
    os.replace(tmp, arq)


def _post(caminho: str, dados: dict):
    chave = caminho + '|' + json.dumps(dados, sort_keys=True)
    with _trava:
        c = _carregar()
        if chave in c:
            return c[chave]
    erro = None
    for k in range(4):
        try:
            req = urllib.request.Request(
                URL + caminho,
                data=urllib.parse.urlencode(dados).encode(),
                headers={'User-Agent': 'Mozilla/5.0', 'Referer': 'https://veiculos.fipe.org.br/'},
            )
            with urllib.request.urlopen(req, timeout=30) as r:
                res = json.load(r)
            with _trava:
                _carregar()[chave] = res
            time.sleep(0.12)
            return res
        except Exception as e:  # rede ou limite da FIPE: espera e tenta de novo
            erro = e
            time.sleep(2 + 3 * k)
    raise ConnectionError(f'FIPE não respondeu: {erro}')


def _valor(txt: str) -> float:
    return float(txt.replace('R$', '').replace('.', '').replace(',', '.').strip())


class FipeOficial:
    def __init__(self) -> None:
        self._ref: int | None = None

    @property
    def ref(self) -> int:
        """código da tabela mais nova (muda todo mês)."""
        if self._ref is None:
            t = _post('ConsultarTabelaDeReferencia', {'_mes': time.strftime('%Y-%m')})
            self._ref = max(int(x['Codigo']) for x in t)
        return self._ref

    def _marca(self, titulo: str, tipo: int) -> tuple[int | None, str]:
        t = re.sub(r'^(I|IMP)/', '', norm(titulo)).replace('M. BENZ', 'M.BENZ')
        cab = re.split(r'[/ ]', t)[0]
        resto = t.split('/', 1)[1].strip() if '/' in t.split(' ')[0] else t[len(cab) :].strip(' /')
        nome = BR.get(cab, cab)
        marcas = _post('ConsultarMarcas', {'codigoTabelaReferencia': self.ref, 'codigoTipoVeiculo': tipo})
        for m in marcas if isinstance(marcas, list) else []:
            if norm(m['Label']) == nome or norm(m['Label']).startswith(nome):
                return int(m['Value']), resto
        return None, resto

    def opcoes(self, titulo: str, ano: int, veiculo: str = 'carro', maximo: int = 40) -> list[dict]:
        """versões FIPE da marca/ano parecidas com o título -> [{'modelo','valor','codigo','mes'}]."""
        tipo = TIPO.get(veiculo, 1)
        bc, resto = self._marca(titulo, tipo)
        tk = tokens(resto)
        if not bc or not tk:
            return []
        mods = _post(
            'ConsultarModelos',
            {'codigoTipoVeiculo': tipo, 'codigoTabelaReferencia': self.ref, 'codigoMarca': bc},
        )
        mods = mods.get('Modelos', []) if isinstance(mods, dict) else []
        primeiro = tk[0]
        cands = []
        for m in mods:
            lt = [t.strip('!.') for t in tokens(m['Label'])]  # 'up!' = 'UP'
            junto = re.sub(r'[^A-Z0-9]', '', norm(m['Label']))  # 'CB 300F' = 'CB300F'
            if (
                primeiro in lt
                or any(t.startswith(primeiro + '-') for t in lt)
                or (len(primeiro) >= 4 and primeiro[:4] in junto)
            ):
                cands.append((sum(1 for t in tk if t in lt), m))
        out = []
        try:
            for _, m in sorted(cands, key=lambda x: -x[0])[:150]:
                anos = _post(
                    'ConsultarAnoModelo',
                    {
                        'codigoTipoVeiculo': tipo,
                        'codigoTabelaReferencia': self.ref,
                        'codigoMarca': bc,
                        'codigoModelo': int(m['Value']),
                    },
                )
                av = (
                    [y['Value'] for y in anos if y['Value'].startswith(f'{ano}-')]
                    if isinstance(anos, list)
                    else []
                )
                if not av:
                    continue
                r = _post(
                    'ConsultarValorComTodosParametros',
                    {
                        'codigoTabelaReferencia': self.ref,
                        'codigoTipoVeiculo': tipo,
                        'codigoMarca': bc,
                        'codigoModelo': int(m['Value']),
                        'anoModelo': ano,
                        'codigoTipoCombustivel': int(av[0].split('-')[1]),
                        'tipoVeiculo': {1: 'carro', 2: 'moto', 3: 'caminhao'}[tipo],
                        'tipoConsulta': 'tradicional',
                    },
                )
                if isinstance(r, dict) and r.get('Valor'):
                    out.append(
                        {
                            'modelo': m['Label'],
                            'valor': _valor(r['Valor']),
                            'codigo': r.get('CodigoFipe', ''),
                            'mes': (r.get('MesReferencia') or '').strip(),
                        }
                    )
                if len(out) >= maximo:
                    break
        finally:
            with _trava:
                _salvar()
        return out
