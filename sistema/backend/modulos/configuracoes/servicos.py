"""Escolha da IA (provedor, modelo, chave). Quem sabe falar com cada IA são os adaptadores em
settings.IA_PROVEDORES; aqui só se guarda a escolha e se monta o adaptador escolhido."""

from decimal import Decimal

from django.conf import settings
from django.utils.module_loading import import_string

from nucleo.erros import ErroDeNegocio

from .models import ConfigIA, PremissasRevenda


def _config() -> ConfigIA:
    c, _ = ConfigIA.objects.get_or_create(pk=1)
    if c.provedor not in settings.IA_PROVEDORES:
        c.provedor = next(iter(settings.IA_PROVEDORES))
    return c


def _classe(provedor: str, papel: str):
    return import_string(settings.IA_PROVEDORES[provedor][papel])


def _so_equipe(pessoa) -> None:
    if not getattr(pessoa, 'is_staff', False):
        raise ErroDeNegocio('so_equipe', 'Só a equipe mexe nas configurações.', 403)


def mascarar(chave: str) -> str:
    return f'…{chave[-4:]}' if chave else ''


def ia_ver(pessoa) -> dict:
    _so_equipe(pessoa)
    c = _config()
    provedores = []
    for chave, p in settings.IA_PROVEDORES.items():
        cls = _classe(chave, 'analista')
        provedores.append(
            {
                'id': chave,
                'nome': p['nome'],
                'explicacao': p['explicacao'],
                'precisa_chave': bool(p.get('precisa_chave')),
                'situacao': cls.situacao(c.chave_openai if p.get('precisa_chave') else ''),
            }
        )
    return {
        'provedor': c.provedor,
        'modelo': c.modelo,
        'chave': mascarar(c.chave_openai),
        'provedores': provedores,
    }


def ia_modelos(pessoa, provedor: str, chave: str = '') -> list[dict]:
    """os modelos que a IA escolhida oferece AGORA (o Codex lê da conta; a API lê com a chave)."""
    _so_equipe(pessoa)
    if provedor not in settings.IA_PROVEDORES:
        raise ErroDeNegocio('provedor_inexistente', 'IA desconhecida.', 404)
    chave = chave or _config().chave_openai
    try:
        return _classe(provedor, 'analista').modelos(chave)
    except RuntimeError as erro:
        raise ErroDeNegocio('sem_modelos', str(erro), 400) from None


def ia_salvar(pessoa, *, provedor: str, modelo: str, chave: str | None) -> dict:
    _so_equipe(pessoa)
    if provedor not in settings.IA_PROVEDORES:
        raise ErroDeNegocio('provedor_inexistente', 'IA desconhecida.', 404)
    c = _config()
    if chave is not None:  # None = manter a chave guardada; '' = apagar
        c.chave_openai = chave.strip()
    if settings.IA_PROVEDORES[provedor].get('precisa_chave') and not c.chave_openai:
        raise ErroDeNegocio('sem_chave', 'Cole a chave da OpenAI para usar esta opção.', 400)
    c.provedor, c.modelo = provedor, modelo.strip()
    c.save()
    return ia_ver(pessoa)


def _montar(papel: str):
    c = _config()
    p = settings.IA_PROVEDORES[c.provedor]
    return _classe(c.provedor, papel)(modelo=c.modelo, chave=c.chave_openai if p.get('precisa_chave') else '')


def analista():
    """o analista da análise completa. Nos testes, settings.IA_ANALISTA fixa um (o analista de teste)."""
    if settings.IA_ANALISTA:
        return import_string(settings.IA_ANALISTA)()
    return _montar('analista')


def nome_da_ia(analista_montado) -> str:
    """'ChatGPT / Codex · gpt-6.2-sol': o que a tela mostra como "quem está fazendo" a análise."""
    if settings.IA_ANALISTA or settings.IA_CONVERSA:
        return 'IA de teste'
    c = _config()
    nome = settings.IA_PROVEDORES[c.provedor]['nome'].split(' (')[0]
    modelo = getattr(analista_montado, 'modelo', '') or c.modelo
    return f'{nome} · {modelo}' if modelo else nome


def conversa():
    """a IA que responde as perguntas sobre a análise (a mesma escolhida em Configurações)."""
    if settings.IA_CONVERSA:
        return import_string(settings.IA_CONVERSA)()
    return _montar('conversa')


def navegador():
    """o Chrome do comprador (ponte do Tampermonkey) ou None quando não há (testes, servidor)."""
    return import_string(settings.NAVEGADOR_PONTE)() if settings.NAVEGADOR_PONTE else None


def pesquisa_precos():
    if settings.PESQUISA_PRECOS:
        return import_string(settings.PESQUISA_PRECOS)()
    return _montar('precos')


# ── premissas de revenda (os números das faixas; protótipo aprovado em 06/12) ──

CAMPOS_PREMISSAS = (
    'desconto_limpo',
    'desconto_mecanico',
    'desconto_sinistro',
    'desconto_grave',
    'chineses_alta',
    'chineses_media',
    'preco_caindo',
    'min_anuncios_leilao',
    'neg_otima',
    'neg_boa',
    'neg_apertada',
    'neg_limite',
    'lucro_minimo',
    'cidade',
    'min_anuncios',
)
_INTEIROS = ('min_anuncios_leilao', 'min_anuncios')


def _premissas() -> PremissasRevenda:
    p, _ = PremissasRevenda.objects.get_or_create(pk=1)
    return p


def _como_dict(p: PremissasRevenda) -> dict:
    d = {}
    for campo in CAMPOS_PREMISSAS:
        v = getattr(p, campo)
        d[campo] = v if isinstance(v, (str, int)) else float(v)
    return d


def premissas() -> dict:
    """os números que a conta das faixas usa (sem checar quem pede: é leitura interna)."""
    return _como_dict(_premissas())


def premissas_ver(pessoa) -> dict:
    _so_equipe(pessoa)
    return premissas()


def premissas_salvar(pessoa, dados: dict) -> dict:
    _so_equipe(pessoa)
    p = _premissas()
    for campo in CAMPOS_PREMISSAS:
        if campo not in dados or dados[campo] is None:
            continue
        v = dados[campo]
        if campo == 'cidade':
            v = str(v).strip()
            if not v:
                raise ErroDeNegocio('premissa_invalida', 'Diga a cidade do comprador.', 400)
        elif campo in _INTEIROS:
            v = int(v)
            if not 1 <= v <= 50:
                raise ErroDeNegocio('premissa_invalida', 'Quantidade de anúncios entre 1 e 50.', 400)
        else:
            v = Decimal(str(v))
            if not Decimal(0) <= v <= Decimal(90):
                raise ErroDeNegocio('premissa_invalida', 'Percentual entre 0 e 90.', 400)
        setattr(p, campo, v)
    p.save()
    return premissas()
