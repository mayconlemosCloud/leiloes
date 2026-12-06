"""O banco do painel atual (painel/leilao.db), só leitura. Traz os leilões que já foram cadastrados lá,
inclusive os que já passaram e não têm mais link: lotes, FIPE, taxa e defeitos da ficha."""

import json
import os
import sqlite3
from contextlib import closing
from decimal import Decimal
from pathlib import Path

from django.conf import settings

from modulos.leiloes.portas import LeilaoGuardado, LoteNoSite

FREITAS_LOTE = 'https://www.freitasleiloeiro.com.br/Leiloes/LoteDetalhes?leilaoId={id}&loteNumero={n}'


def _arquivo() -> Path | None:
    escolhido = os.environ.get('PAINEL_BANCO')
    if escolhido:
        return Path(escolhido) if Path(escolhido).is_file() else None
    return next(
        (
            p / 'painel' / 'leilao.db'
            for p in Path(settings.BASE_DIR).parents
            if (p / 'painel' / 'leilao.db').is_file()
        ),
        None,
    )


def _json(txt) -> dict | None:
    try:
        d = json.loads(txt) if txt else None
    except ValueError:
        return None
    return d if isinstance(d, dict) else None


def _dec(v) -> Decimal | None:
    return Decimal(str(v)) if v not in (None, '') else None


class BancoDoPainel:
    def _abrir(self):
        arq = _arquivo()
        if not arq:
            raise FileNotFoundError('banco do painel não encontrado')
        c = sqlite3.connect(arq.as_uri() + '?mode=ro', uri=True)
        c.row_factory = sqlite3.Row
        return closing(c)

    def disponivel(self) -> bool:
        return _arquivo() is not None

    def _guardado(self, r, n) -> LeilaoGuardado:
        leiloeiro = r['leiloeiro'] or 'freitas'
        return LeilaoGuardado(
            id=r['id'],
            nome=r['nome'] or f'Leilão {r["id"]}',
            data=r['data'],
            leiloeiro=leiloeiro,
            codigo=r['codigo'] or str(r['id']),
            video=r['video'] or '',
            lotes=n,
        )

    def listar(self) -> list[LeilaoGuardado]:
        if not self.disponivel():
            return []
        with self._abrir() as c:
            linhas = c.execute(
                'SELECT l.*, (SELECT count(*) FROM lotes WHERE leilao=l.id) n FROM leiloes l '
                'ORDER BY coalesce(l.data, "") DESC, l.id DESC'
            ).fetchall()
        return [self._guardado(r, r['n']) for r in linhas if r['n']]

    def buscar(self, id: int) -> LeilaoGuardado | None:
        return next((g for g in self.listar() if g.id == id), None)

    def achar(self, leiloeiro: str, codigo: str) -> LeilaoGuardado | None:
        return next((g for g in self.listar() if g.leiloeiro == leiloeiro and g.codigo == str(codigo)), None)

    def fotos_do_lote(self, id: int, numero: int) -> list[str]:
        banco = _arquivo()
        if not banco:
            return []
        pasta = banco.parent / 'fotos' / str(id) / str(numero)
        if not pasta.is_dir():
            return []
        return [
            str(p)
            for p in sorted(pasta.iterdir())
            if p.suffix.lower() in {'.jpg', '.jpeg', '.png', '.webp'} and p.is_file()
        ]

    def lotes(self, id: int) -> list[LoteNoSite]:
        g = self.buscar(id)
        if not g:
            return []
        with self._abrir() as c:
            linhas = c.execute(
                'SELECT l.lote, l.titulo, l.ano, l.valor, l.tem_lance, l.ref, a.fipe, a.taxa, a.defeitos, a.documento, a.patio, '
                'a.lance_bom, a.lance_medio, a.lance_maximo, a.modelo_fipe, f.lote AS fav, p.json AS parecer '
                'FROM lotes l LEFT JOIN analise_lote a ON a.leilao=l.leilao AND a.lote=l.lote '
                'LEFT JOIN favoritos f ON f.leilao=l.leilao AND f.lote=l.lote '
                'LEFT JOIN parecer_ia p ON p.leilao=l.leilao AND p.lote=l.lote '
                'WHERE l.leilao=? ORDER BY l.lote',
                (id,),
            ).fetchall()
            mercado: dict[int, list[dict]] = {}
            for m in c.execute(
                'SELECT lote, tipo, mediana, n, exemplo, link, busca FROM mercado WHERE leilao=?', (id,)
            ):
                mercado.setdefault(m['lote'], []).append(dict(m))
        out = []
        for r in linhas:
            ano = str(r['ano'] or '')[-4:]
            link = ''
            if g.leiloeiro == 'freitas':
                link = FREITAS_LOTE.format(id=g.codigo, n=r['lote'])
            elif g.leiloeiro == 'vip' and r['ref']:
                link = f'https://www.vipleiloes.com.br/evento/anuncio/{r["ref"]}'
            partes = [r['defeitos'] or '']
            if r['documento'] and r['documento'] != 'Normal':
                partes.append(f'Documento: {r["documento"]}')
            if r['patio']:
                partes.append(f'Pátio: {r["patio"]}')
            out.append(
                LoteNoSite(
                    numero=r['lote'],
                    titulo=r['titulo'] or f'Lote {r["lote"]}',
                    ano=int(ano) if ano.isdigit() else None,
                    lance_inicial=_dec(r['valor']),
                    ja_tem_lance=bool(r['tem_lance']),
                    link=link,
                    ref=r['ref'] or '',
                    fipe=_dec(r['fipe']),
                    taxa=_dec(r['taxa']),
                    descricao=' / '.join(p for p in partes if p),
                    # no painel: lance_bom = "ótimo até", lance_medio = "bom até", lance_maximo = "máximo"
                    lance_otimo=_dec(r['lance_bom']),
                    lance_bom=_dec(r['lance_medio']),
                    lance_maximo=_dec(r['lance_maximo']),
                    modelo_fipe=r['modelo_fipe'] or '',
                    favorito=r['fav'] is not None,
                    parecer=_json(r['parecer']),
                    mercado=tuple(mercado.get(r['lote'], ())),
                )
            )
        return out
