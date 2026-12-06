"""Análise completa e pesquisa de preço com a OpenAI. Duas formas:
- Codex: o app Codex do PC, logado com a conta do ChatGPT (Plus). Não precisa de chave; gasta o limite do plano.
- OpenAIChave: a API da OpenAI com chave (platform.openai.com), cobrada por uso, à parte do ChatGPT Plus.
O pedido é o MESMO do Claude (ia_claude.PROMPT): a IA vê as fotos, pesquisa na internet e devolve o parecer em JSON.
O andamento na tela é o que a IA está fazendo de verdade (pesquisas e páginas que ela abre)."""

import base64
import json
import os
import re
import shutil
import subprocess
import tomllib
import urllib.error
import urllib.request
from collections.abc import Iterator
from pathlib import Path
from urllib.parse import urlsplit

from modulos.relatorios.dominio import achados_do_parecer
from modulos.relatorios.portas import Achado, Andamento, LoteParaAnalise, PerguntaParaIA, Resposta, Resultado

from .ia_claude import (
    PROMPT_PRECO,
    baixar_fotos,
    midias_da_conversa,
    pedido,
    pedido_conversa,
    resposta_do_texto,
)

PASTA_CODEX = Path(os.environ.get('CODEX_HOME') or Path.home() / '.codex')
API = 'https://api.openai.com/v1'


def _json_do_texto(texto: str, quem: str) -> dict:
    m = re.search(r'\{.*\}', texto or '', re.S)
    if not m:
        raise RuntimeError(f'{quem} não devolveu o JSON pedido')
    return json.loads(m.group(0))


def _txt_fotos(n: int) -> str:
    if not n:
        return 'NÃO há fotos deste lote (o site não mostrou). Diga isso em "nao_deu_para_ver" e não fale do estado visual do carro.'
    return (
        f'As {n} fotos do lote estão anexadas, na ordem (foto 1 é a primeira anexada). Olhe CADA uma antes de '
        'escrever e descreva em "fotos_vistas" o que vê em cada uma.'
    )


def _resultado(parecer: dict, fonte: str) -> Resultado:
    if not parecer.get('resumo'):
        raise RuntimeError('a IA devolveu um parecer vazio')
    return Resultado(
        achados=tuple(Achado(a['tipo'], a['titulo'], a['detalhe']) for a in achados_do_parecer(parecer)),
        venda_rapida=None,
        sem_pressa=None,
        anuncios=0,
        fonte=fonte,
        parecer=parecer,
    )


def _pedido(lote: LoteParaAnalise, n_fotos: int) -> str:
    return pedido(lote, _txt_fotos(n_fotos))


def _passo_busca(acao: dict) -> str:
    """um passo de pesquisa na internet, em português simples."""
    tipo = acao.get('type')
    if tipo == 'search':
        q = acao.get('query') or ', '.join(acao.get('queries') or [])
        return f'Pesquisando na internet: {q[:120]}' if q else 'Pesquisando na internet'
    if tipo == 'open_page':
        return f'Lendo {urlsplit(str(acao.get("url") or "")).hostname or "uma página"}'
    if tipo == 'find_in_page':
        trecho = str(acao.get('pattern') or '')
        if (
            len(re.findall(r'[A-Za-zÀ-ú]', trecho)) < 4
        ):  # padrão técnico (ex.: "D__-___1"): não diz nada à pessoa
            return 'Conferindo um trecho da página'
        return f'Procurando na página: {trecho[:80]}'
    return 'Pesquisando na internet'


# ---------------- Codex (conta do ChatGPT) ----------------


_CODEX_DO_APP: list[str] = []


def _exe_codex() -> str | None:
    achado = shutil.which('codex')
    if achado:
        return achado
    if _CODEX_DO_APP and os.path.isfile(_CODEX_DO_APP[0]):
        return _CODEX_DO_APP[0]
    # o app Codex da Microsoft Store traz o codex.exe dentro do pacote (pasta que o Windows não deixa listar)
    try:
        pasta = subprocess.run(
            ['powershell', '-NoProfile', '-Command', '(Get-AppxPackage OpenAI.Codex).InstallLocation'],
            capture_output=True,
            text=True,
            timeout=20,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    exe = os.path.join(pasta, 'app', 'resources', 'codex.exe') if pasta else ''
    if exe and os.path.isfile(exe):
        _CODEX_DO_APP[:] = [exe]
        return exe
    return None


def _codex_logado() -> bool:
    try:
        d = json.loads((PASTA_CODEX / 'auth.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return False
    return d.get('auth_mode') == 'chatgpt' and bool(d.get('tokens'))


def _situacao_codex(chave: str = '') -> str:
    if not _exe_codex():
        return 'Falta instalar o app Codex (OpenAI) neste PC'
    if not _codex_logado():
        return 'Falta entrar no app Codex com a sua conta do ChatGPT'
    return 'Pronto: Codex logado com a conta do ChatGPT'


def _modelo_padrao_codex() -> str:
    try:
        return str(
            tomllib.loads((PASTA_CODEX / 'config.toml').read_text(encoding='utf-8')).get('model') or ''
        )
    except (OSError, ValueError):
        return ''


def _em_portugues(desc: str) -> str:
    """a descrição que a OpenAI manda (em inglês), dita em português simples."""
    d = desc.lower()
    idade = 'antigo · ' if 'legacy' in d else 'geração anterior · ' if 'previous' in d else ''
    if 'most capable' in d or 'complex' in d:
        jeito = 'o mais forte (mais lento, gasta mais do limite)'
    elif 'visual' in d:
        jeito = 'bom em entender fotos'
    elif 'affordable' in d or 'easier' in d or 'simpler' in d:
        jeito = 'rápido e econômico, para coisas simples'
    elif 'fast' in d or 'everyday' in d or 'go-to' in d:
        jeito = 'rápido, para o dia a dia'
    else:
        jeito = desc
    return idade + jeito


def _modelos_codex(chave: str = '') -> list[dict]:
    """a lista que a própria conta do ChatGPT oferece (o app Codex guarda em models_cache.json)."""
    try:
        d = json.loads((PASTA_CODEX / 'models_cache.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        raise RuntimeError('Abra o app Codex uma vez, logado, para ele baixar a lista de modelos.') from None
    padrao = _modelo_padrao_codex()
    saida = []
    for m in d.get('models') or []:
        if m.get('visibility') != 'list' or 'image' not in (m.get('input_modalities') or []):
            continue  # escondido, ou não enxerga fotos
        saida.append(
            {
                'id': m['slug'],
                'nome': m.get('display_name') or m['slug'],
                'obs': _em_portugues(str(m.get('description') or '')),
                'padrao': m['slug'] == padrao,
            }
        )
    return saida


def _rodar_codex(
    exe: str, modelo: str, entrada: str, imagens: list[str], pesquisa: bool = True
) -> Iterator[tuple[str, str]]:
    """roda o `codex exec` e devolve ('passo', frase) a cada coisa que ele faz e ('fim', última mensagem)."""
    cmd = [
        exe,
        *(['--search'] if pesquisa else []),  # pesquisa na internet
        'exec',
        '--json',
        '--ephemeral',  # não enche o histórico do app Codex
        '--ignore-user-config',  # sem os plugins do app: só o pedido
        '--skip-git-repo-check',
        '-s',
        'read-only',
        '-c',
        'approval_policy="never"',
        '-m',
        modelo,
    ]
    for img in imagens:
        cmd += ['--image', img]
    proc = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding='utf-8',
        cwd=os.environ.get('TEMP') or None,
        creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
    )
    proc.stdin.write(entrada)
    proc.stdin.close()
    ultima, erro = None, ''
    try:
        yield 'passo', 'Pedido enviado ao Codex. Aguardando a primeira atividade.'
        for linha in proc.stdout:
            try:
                ev = json.loads(linha)
            except ValueError:
                continue
            tipo, item = ev.get('type'), ev.get('item') or {}
            if tipo == 'item.started' and item.get('type') == 'web_search':
                yield 'passo', 'Pesquisando na internet'
            elif tipo == 'item.completed' and item.get('type') == 'web_search':
                yield (
                    'passo',
                    _passo_busca(item.get('action') or {'type': 'search', 'query': item.get('query')}),
                )
            elif tipo == 'item.completed' and item.get('type') == 'agent_message':
                ultima = item.get('text') or ''
                yield 'passo', 'Escrevendo o parecer' if '{' in ultima else ultima[:150]
            elif tipo == 'error':
                erro = str(ev.get('message') or '')
            elif tipo == 'turn.failed':
                erro = str((ev.get('error') or {}).get('message') or erro)
        proc.wait(timeout=60)
    finally:
        if proc.poll() is None:
            proc.kill()
    if erro or ultima is None:
        msg = erro or (proc.stderr.read() or '').strip()[-200:]
        if re.search(r'login|auth|401|unauthori', msg, re.I):
            msg = 'login do Codex vencido: abra o app Codex e entre de novo com a conta do ChatGPT'
        elif re.search(r'usage limit|rate limit|429', msg, re.I):
            volta = re.search(r'try again at ([0-9:]+\s*[AP]M)', msg, re.I)
            hora = ''
            if volta:
                h, _, resto = volta.group(1).partition(':')
                mm, ampm = resto[:2], resto[2:].strip().upper()
                hora = f' (libera às {(int(h) % 12) + (12 if ampm == "PM" else 0):02d}:{mm})'
            msg = f'acabou o limite do ChatGPT Plus por agora{hora}; tente depois ou troque de IA nas Configurações'
        raise RuntimeError(f'o Codex parou: {msg[:180]}')
    yield 'fim', ultima


class Codex:
    """porta AnalistaIA com o Codex do PC (conta do ChatGPT). A revisão manda o parecer anterior de novo."""

    situacao = staticmethod(_situacao_codex)
    modelos = staticmethod(_modelos_codex)

    def __init__(self, modelo: str = '', chave: str = '') -> None:
        self.exe = _exe_codex()
        self.modelo = modelo or _modelo_padrao_codex()

    def analisar(self, lote: LoteParaAnalise) -> Iterator[Andamento | Resultado]:
        if not self.exe:
            raise RuntimeError('o app Codex não está instalado neste PC')
        if not self.modelo:
            raise RuntimeError('escolha o modelo do Codex em Configurações da IA')
        yield Andamento(passo=0, total=0, agora=f'Baixando as {len(lote.fotos)} fotos do lote')
        fotos = baixar_fotos(lote)
        total = 14
        passo = 0
        yield Andamento(
            passo=0,
            total=total,
            agora=f'Começando: o ChatGPT vai olhar as {len(fotos)} fotos e pesquisar (2 a 6 min)',
        )
        for tipo, texto in _rodar_codex(self.exe, self.modelo, _pedido(lote, len(fotos)), fotos):
            if tipo == 'passo':
                passo = min(passo + 1, total - 1)
                yield Andamento(passo=passo, total=total, agora=texto)
            else:
                parecer = _json_do_texto(texto, 'o ChatGPT')
                parecer['_fotos'] = len(fotos)
                yield _resultado(parecer, f'ChatGPT {self.modelo} + pesquisa na internet')


class PesquisaPrecosCodex:
    def __init__(self, modelo: str = '', chave: str = '') -> None:
        self.exe = _exe_codex()
        self.modelo = modelo or _modelo_padrao_codex()

    def pesquisar(self, carro: str, ano: int | None) -> tuple[list[dict], str]:
        if not self.exe:
            raise RuntimeError('o app Codex não está instalado neste PC')
        texto = ''
        pedido = PROMPT_PRECO.format(carro=carro, ano=ano or 'não informado')
        for tipo, t in _rodar_codex(self.exe, self.modelo, pedido, []):
            if tipo == 'fim':
                texto = t
        j = _json_do_texto(texto, 'o ChatGPT')
        return j.get('anuncios') or [], j.get('obs') or ''


# ---------------- API da OpenAI (chave) ----------------


def _api(caminho: str, chave: str, corpo: dict | None = None, timeout: int = 30):
    req = urllib.request.Request(
        API + caminho,
        data=json.dumps(corpo).encode() if corpo is not None else None,
        headers={'Authorization': f'Bearer {chave}', 'Content-Type': 'application/json'},
        method='POST' if corpo is not None else 'GET',
    )
    try:
        return urllib.request.urlopen(req, timeout=timeout)
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read()).get('error', {}).get('message', '')
        except ValueError:
            msg = ''
        if e.code == 401:
            raise RuntimeError('a OpenAI recusou a chave (confira se copiou inteira)') from None
        if e.code == 429:
            raise RuntimeError(
                'a conta da API está sem saldo ou no limite (platform.openai.com > Billing)'
            ) from None
        raise RuntimeError(f'a OpenAI respondeu erro {e.code}: {msg[:150]}') from None
    except OSError as e:
        raise RuntimeError(f'não consegui falar com a OpenAI: {e}') from None


def _situacao_chave(chave: str = '') -> str:
    return f'Chave guardada (…{chave[-4:]})' if chave else 'Falta colar a chave da OpenAI'


def _modelos_chave(chave: str = '') -> list[dict]:
    """os modelos que a chave pode usar (a OpenAI responde na hora)."""
    if not chave:
        raise RuntimeError('cole a chave da OpenAI para ver os modelos')
    with _api('/models', chave) as r:
        dados = json.loads(r.read()).get('data') or []
    fora = re.compile(
        r'audio|realtime|tts|transcri|image|embedding|moderation|search|instruct|codex|\d{4}-\d\d-\d\d'
    )
    ids = sorted(
        {m['id'] for m in dados if m.get('id', '').startswith(('gpt-', 'o')) and not fora.search(m['id'])}
    )
    return [{'id': i, 'nome': i, 'obs': ''} for i in reversed(ids)]


def _foto_base64(caminho: str) -> str:
    sufixo = Path(caminho).suffix.lower()
    tipo = {'.png': 'image/png', '.webp': 'image/webp', '.gif': 'image/gif'}.get(sufixo, 'image/jpeg')
    return f'data:{tipo};base64,' + base64.b64encode(Path(caminho).read_bytes()).decode()


def _rodar_api(
    chave: str, modelo: str, texto: str, fotos: list[str], pesquisa: bool = True
) -> Iterator[tuple[str, str]]:
    """Responses API com a pesquisa na internet, em fluxo: ('passo', frase) a cada busca e ('fim', texto)."""
    conteudo = [{'type': 'input_text', 'text': texto}]
    conteudo += [{'type': 'input_image', 'image_url': _foto_base64(f), 'detail': 'auto'} for f in fotos]
    corpo = {
        'model': modelo,
        'input': [{'role': 'user', 'content': conteudo}],
        'tools': [{'type': 'web_search'}] if pesquisa else [],
        'stream': True,
    }
    final = None
    escrevendo = False
    with _api('/responses', chave, corpo, timeout=900) as r:
        yield 'passo', 'Pedido recebido pela API da OpenAI. Aguardando a primeira atividade.'
        for bruta in r:
            linha = bruta.decode('utf-8', 'replace').strip()
            if not linha.startswith('data:'):
                continue
            try:
                ev = json.loads(linha[5:])
            except ValueError:
                continue
            tipo = ev.get('type', '')
            item = ev.get('item') or {}
            if tipo == 'response.output_item.added' and item.get('type') == 'web_search_call':
                yield 'passo', 'Pesquisando na internet'
            elif tipo == 'response.output_item.done' and item.get('type') == 'web_search_call':
                yield 'passo', _passo_busca(item.get('action') or {})
            elif tipo == 'response.output_text.delta' and not escrevendo:
                escrevendo = True
                yield 'passo', 'Escrevendo o parecer'
            elif tipo in ('response.completed', 'response.incomplete'):
                final = ev.get('response') or {}
            elif tipo in ('response.failed', 'error'):
                erro = (ev.get('response') or {}).get('error') or ev.get('error') or ev
                raise RuntimeError(f'a OpenAI parou: {str(erro.get("message") or erro)[:180]}')
    if final is None:
        raise RuntimeError('a OpenAI parou sem responder')
    texto_final = ''.join(
        c.get('text', '')
        for o in final.get('output') or []
        if o.get('type') == 'message'
        for c in o.get('content') or []
        if c.get('type') == 'output_text'
    )
    yield 'fim', texto_final


class OpenAIChave:
    """porta AnalistaIA com a API da OpenAI (chave guardada nas Configurações)."""

    situacao = staticmethod(_situacao_chave)
    modelos = staticmethod(_modelos_chave)

    def __init__(self, modelo: str = '', chave: str = '') -> None:
        self.modelo, self.chave = modelo, chave

    def analisar(self, lote: LoteParaAnalise) -> Iterator[Andamento | Resultado]:
        if not self.chave:
            raise RuntimeError('falta a chave da OpenAI em Configurações da IA')
        if not self.modelo:
            raise RuntimeError('escolha o modelo da OpenAI em Configurações da IA')
        yield Andamento(passo=0, total=0, agora=f'Baixando as {len(lote.fotos)} fotos do lote')
        fotos = baixar_fotos(lote)
        total, passo = 14, 0
        yield Andamento(
            passo=0,
            total=total,
            agora=f'Começando: a OpenAI vai olhar as {len(fotos)} fotos e pesquisar (2 a 6 min)',
        )
        for tipo, texto in _rodar_api(self.chave, self.modelo, _pedido(lote, len(fotos)), fotos):
            if tipo == 'passo':
                passo = min(passo + 1, total - 1)
                yield Andamento(passo=passo, total=total, agora=texto)
            else:
                parecer = _json_do_texto(texto, 'a OpenAI')
                parecer['_fotos'] = len(fotos)
                yield _resultado(parecer, f'OpenAI {self.modelo} + pesquisa na internet')


class PesquisaPrecosChave:
    def __init__(self, modelo: str = '', chave: str = '') -> None:
        self.modelo, self.chave = modelo, chave

    def pesquisar(self, carro: str, ano: int | None) -> tuple[list[dict], str]:
        if not self.chave or not self.modelo:
            raise RuntimeError('falta a chave ou o modelo da OpenAI em Configurações da IA')
        texto = ''
        pedido = PROMPT_PRECO.format(carro=carro, ano=ano or 'não informado')
        for tipo, t in _rodar_api(self.chave, self.modelo, pedido, []):
            if tipo == 'fim':
                texto = t
        j = _json_do_texto(texto, 'a OpenAI')
        return j.get('anuncios') or [], j.get('obs') or ''


# ---------------- conversa sobre a análise ----------------


def _responder(rodar: Iterator[tuple[str, str]], quem: str) -> Iterator[Andamento | Resposta]:
    for tipo, texto in rodar:
        if tipo == 'passo':
            frase = 'Escrevendo a resposta' if texto.startswith(('Escrevendo', '{')) else texto
            yield Andamento(passo=0, total=0, agora=frase[:150])
        else:
            yield resposta_do_texto(texto, quem)


class ConversaCodex:
    """porta ConversaIA com o Codex do PC (conta do ChatGPT): internet, fotos e quadros do vídeo."""

    def __init__(self, modelo: str = '', chave: str = '') -> None:
        self.exe = _exe_codex()
        self.modelo = modelo or _modelo_padrao_codex()

    def responder(self, pergunta: PerguntaParaIA) -> Iterator[Andamento | Resposta]:
        if not self.exe:
            raise RuntimeError('o app Codex não está instalado neste PC')
        yield Andamento(passo=0, total=0, agora='Separando as fotos (e o vídeo, se veio link)')
        imagens, midias = midias_da_conversa(pergunta)
        yield Andamento(passo=0, total=0, agora=f'O ChatGPT está investigando ({len(imagens)} imagens)')
        rodar = _rodar_codex(self.exe, self.modelo, pedido_conversa(pergunta, midias), imagens)
        yield from _responder(rodar, 'o ChatGPT')


class ConversaChave:
    """porta ConversaIA com a API da OpenAI (chave)."""

    def __init__(self, modelo: str = '', chave: str = '') -> None:
        self.modelo, self.chave = modelo, chave

    def responder(self, pergunta: PerguntaParaIA) -> Iterator[Andamento | Resposta]:
        if not self.chave:
            raise RuntimeError('falta a chave da OpenAI em Configurações da IA')
        imagens, midias = midias_da_conversa(pergunta)
        rodar = _rodar_api(self.chave, self.modelo, pedido_conversa(pergunta, midias), imagens)
        yield from _responder(rodar, 'a OpenAI')
