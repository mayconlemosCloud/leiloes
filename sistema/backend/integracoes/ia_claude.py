"""Análise completa com o Claude do PC: a MESMA do painel atual (painel/app/infra/ia_claude.py, parecer profundo).
O Claude Code (`claude`, já logado no PC) recebe a ficha, a conta, as versões FIPE e as fotos do lote; abre cada foto,
pesquisa na internet (problemas do modelo, preço de peças) e devolve o parecer em JSON.
Diferença do painel: o andamento é o que o Claude está fazendo de verdade (lê o fluxo de eventos dele):
"Olhando a foto 3 de 9", "Pesquisando: ...", "Lendo reclameaqui.com.br"...
Tem custo de uso do Claude: só roda quando a pessoa clica em "Análise completa com IA"."""

import json
import os
import re
import shutil
import subprocess
import tempfile
import urllib.request
from collections.abc import Iterator
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit

from modulos.relatorios.dominio import achados_do_parecer
from modulos.relatorios.portas import Achado, Andamento, LoteParaAnalise, Resultado

PASTA_FOTOS = Path(os.environ.get('LOCALAPPDATA') or tempfile.gettempdir()) / 'leiloes' / 'fotos_ia'
MODELOS = [
    {'id': 'sonnet', 'nome': 'Sonnet', 'obs': 'o mesmo do painel atual; bom e equilibrado', 'padrao': True},
    {'id': 'opus', 'nome': 'Opus', 'obs': 'o mais forte; gasta mais do limite e demora mais'},
    {'id': 'haiku', 'nome': 'Haiku', 'obs': 'o mais rápido; erra mais nos detalhes'},
]


def _exe_claude() -> str | None:
    return shutil.which('claude')


def _situacao_claude(chave: str = '') -> str:
    return (
        'Pronto: Claude Code instalado neste PC' if _exe_claude() else 'Falta instalar o Claude Code neste PC'
    )


def _modelos_claude(chave: str = '') -> list[dict]:
    return MODELOS


def _nome(modelo: str) -> str:
    return f'Claude {(modelo or "sonnet").title()} + pesquisa na internet'


# o mesmo pedido do painel atual (PROMPT_PARECER), só com a conta do sistema novo
PROMPT = """Você é um especialista em compra de carros em leilão no Brasil e vai dar um PARECER PROFUNDO sobre UM lote específico.
O comprador mora no RJ e decide sozinho. Seja direto, honesto e CONCRETO sobre ESTE carro — nada de texto genérico que serviria para qualquer carro.
Responda em português do Brasil, frases simples.

REGRAS FIXAS (não mude): o lance é SEMPRE calculado pelo sistema. NÃO calcule nem proponha valor de lance novo.
Campo que você não souber = null (o sistema mantém o que já tinha). Não invente.
- "modelo_fipe": a versão certa, copiada EXATAMENTE de um nome da lista "VERSÕES FIPE POSSÍVEIS" (o valor vem da tabela oficial, não de você).
Total pago = lance + 5% de comissão + taxa do lote — nunca some frete, transferência nem reparo ao total.
Custo de conserto é só IDEIA para ele decidir.

PEÇAS E CONSERTO (não chute):
- Para cada peça, pesquise no Mercado Livre ("mercado livre <peça> <marca> <modelo> <ano>") e preencha "pecas" com o preço visto e o link do anúncio.
- Sem anúncio encontrado: preco_min/preco_max/link = null (aparece como "sem preço confirmado") e NÃO entra na soma.
- Mão de obra é estimativa: diga isso e mostre separada das peças.
- Dano só SUSPEITO (não aparece claramente na foto nem está na ficha, ex.: radiador, longarina) = "confirmado": false e NÃO entra na soma; vai para "na_visita".

TODO PONTO PRECISA DIZER DE ONDE SAIU (campo "base"):
- "ficha"  = está escrito na ficha do lote (copie o trecho em "trecho")
- "foto N" = você VIU na foto N (diga o que viu)
- "pesquisa" = achou na internet (ponha o link em "fonte"; sem link, não afirme)
- "conta"  = números do sistema (FIPE, lances, taxa)
Se não tem base, não escreva o ponto.

FOTOS DO LOTE:
{fotos}

PESQUISE NA INTERNET (WebSearch/WebFetch), focado NESTE carro (modelo, versão, motor, câmbio e ano abaixo):
1. Problemas crônicos/recalls deste modelo e ano — com link.
2. Preço no Brasil das peças/consertos dos defeitos declarados E dos danos que você viu nas fotos (vidro, para-brisa, lataria, rodas, interior...).
Para cada peça, procure anúncios no Mercado Livre Brasil usando peça, modelo, versão e ano.
Confirme compatibilidade e informe o preço observado e o link direto. Se não conseguir verificar,
deixe preço e link nulos. Fotos de anúncio de peça nunca são evidência do estado deste lote.
3. Confira anúncios de veículos usados no RJ (OLX ou outras fontes públicas), separando veículos
com histórico de leilão dos demais. Diga a data da pesquisa e cite anúncios comparáveis.
Se faltarem anúncios verificáveis, explicite a lacuna. Preço pedido não é preço de venda.
4. Se revende bem e se o preço de usado está caindo.

DADOS DO LOTE:
{dados}

Responda SÓ com JSON:
{{"veredito":"Vale disputar" ou "Com cuidado" ou "Evitar",
"resumo":"2 a 4 frases sobre ESTE carro: vale ou não, e o motivo principal (cite o que viu nas fotos, se houver)",
"ate_onde_ir":"em qual faixa já calculada (ótimo, bom ou máximo) você pararia, e por quê",
"fotos_vistas":[{{"foto":"1","o_que_vi":"descrição objetiva: o que está faltando, quebrado, amassado, sem vidro, interior, rodas, sinais de batida/alagamento/arrombamento"}}],
"nao_deu_para_ver":["o que NÃO dá para saber sem ver o carro (ex.: se liga, motor, por baixo) — e, se não houver fotos, diga isso"],
"pontos_fortes":[{{"texto":"...","base":"ficha|foto N|pesquisa|conta","trecho":"o que está escrito/visto","fonte":"url ou null"}}],
"riscos":[{{"titulo":"...","explicacao":"...","custo":"R$ x a y ou null","base":"ficha|foto N|pesquisa|conta","trecho":"...","fonte":"url ou null"}}],
"problemas_do_modelo":[{{"titulo":"...","explicacao":"... e se afeta ESTE ano/versão","fonte":"url"}}],
"pecas":[{{"peca":"...","confirmado":true,"preco_min":numero ou null,"preco_max":numero ou null,"link":"anúncio no Mercado Livre ou null"}}],
"custo_reparo_estimado":"soma SÓ do confirmado e com preço (R$ x a y): peças + mão de obra, e o que ficou de fora",
"na_visita":["o que olhar no pátio, específico para este carro"],
"fontes":["urls consultadas"],
"analise":{{"carro":"nome curto e claro","tipo":"Passeio|SUV|Caminhonete|Moto|Caminhão","modelo_fipe":"nome exato da lista ou null","km":numero ou null,
"nota":"número de 0 a 10","opiniao":"2-3 frases: vale disputar? por quê?","revenda":"Alta|Média|Baixa","defeitos":"...",
"gravidade":"Bom|Leve|Mecânico/elétrico|Estrutural|Grave (motor)","documento":"...","patio":"cidade/UF",
"perfil_desconto":"Desconto – Carro limpo|Desconto – Defeito mecânico/elétrico|Desconto – Sinistro recuperado ou blindado|Desconto – Defeito grave ou estrutural"}}}}"""


def dados_do_lote(lote: LoteParaAnalise) -> str:
    """texto com tudo o que o sistema sabe do lote (o que a IA recebe), como o painel monta."""
    linhas = [
        f'Leilão: {lote.leilao} · Lote {lote.numero}: {lote.titulo} · ano {lote.ano or "não informado"}',
        f'Link: {lote.link or "não informado"}',
        'Conta do sistema (ótimo = 70% do máximo, bom = 85%, máximo = 100%; já sem comissão e taxa):',
        json.dumps(lote.conta, ensure_ascii=False, default=str),
    ]
    if 'incerta' in str(lote.conta.get('aviso', '')).lower():
        linhas.append(
            'ATENÇÃO — VERSÃO FIPE INCERTA: o título não diz a versão; o sistema usou a mais barata. '
            'Use as fotos/ficha para dizer qual versão é (motor, rodas, acabamento, câmbio) e qual FIPE vale de verdade.'
        )
    linhas += [
        'VERSÕES FIPE POSSÍVEIS: ' + json.dumps(list(lote.versoes), ensure_ascii=False),
        'Mercado (mediana dos anúncios; "leilao" = anúncios de carro de leilão): '
        + (json.dumps(lote.mercado, ensure_ascii=False) if lote.mercado else 'não buscado — diga que faltou'),
        'Ficha do lote no site (texto bruto):',
        '<ficha>',
        (lote.descricao or 'não informada')[:6000],
        '</ficha>',
    ]
    return '\n'.join(linhas)


def revisao(lote: LoteParaAnalise) -> str:
    """pedido de conferência ao refazer: o parecer anterior + o que a pessoa quer revisto (igual ao painel)."""
    if not lote.pergunta:
        return ''
    ant = {k: (lote.anterior or {}).get(k) for k in ('riscos', 'pecas', 'custo_reparo_estimado', 'resumo')}
    return '\n'.join(
        [
            '',
            '',
            'REVISÃO PEDIDA PELO COMPRADOR: ' + lote.pergunta,
            'Confira de novo nas fotos e na ficha, sem confiar no parecer anterior; retire o que não se sustentar e diga '
            'no "resumo" o que mudou.',
            'Parecer anterior: ' + json.dumps(ant, ensure_ascii=False),
        ]
    )


def baixar_fotos(lote: LoteParaAnalise) -> list[str]:
    """guarda as fotos do lote numa pasta do PC para o Claude abrir. Foto que não baixa fica de fora."""
    pasta = PASTA_FOTOS / str(lote.id)
    pasta.mkdir(parents=True, exist_ok=True)
    caminhos = []
    for i, f in enumerate(lote.fotos, start=1):
        if not f.startswith('http'):
            if Path(f).is_file():
                caminhos.append(f)
            continue
        destino = (
            pasta / f'foto_{i}_{sha256(f.encode()).hexdigest()[:16]}{Path(urlsplit(f).path).suffix or ".jpg"}'
        )
        if not destino.exists():
            try:
                req = urllib.request.Request(f, headers={'User-Agent': 'Mozilla/5.0'})
                with urllib.request.urlopen(req, timeout=30) as r:
                    corpo = r.read()
                if not corpo.startswith((b'\xff\xd8', b'\x89PNG', b'RIFF', b'GIF8')):
                    continue  # não era imagem (página de bloqueio etc.)
                destino.write_bytes(corpo)
            except OSError:
                continue
        caminhos.append(str(destino))
    return caminhos


def _o_que_faz(uso: dict, fotos: list[str]) -> str:
    """um passo do Claude em português simples, para a tela mostrar."""
    nome, ent = uso.get('name', ''), uso.get('input') or {}
    if nome == 'Read':
        alvo = os.path.normcase(str(ent.get('file_path', '')))
        n = next((i for i, p in enumerate(fotos, start=1) if os.path.normcase(p) == alvo), None)
        return f'Olhando a foto {n} de {len(fotos)}' if n else 'Lendo um arquivo'
    if nome == 'WebSearch':
        return f'Pesquisando na internet: {str(ent.get("query", ""))[:120]}'
    if nome == 'WebFetch':
        return f'Lendo {urlsplit(str(ent.get("url", ""))).hostname or "uma página"}'
    return 'Pensando'


class ClaudeCode:
    """porta AnalistaIA. Usa o `claude` do PC (mesma conta do painel atual); o modelo vem da tela de Configurações."""

    situacao = staticmethod(_situacao_claude)
    modelos = staticmethod(_modelos_claude)

    def __init__(self, modelo: str = '', chave: str = '', exe: str | None = None) -> None:
        self.exe = exe or _exe_claude()
        self.modelo = modelo or 'sonnet'

    def analisar(self, lote: LoteParaAnalise) -> Iterator[Andamento | Resultado]:
        if not self.exe:
            raise RuntimeError('o Claude Code não está instalado neste PC')
        yield Andamento(passo=0, total=0, agora=f'Baixando as {len(lote.fotos)} fotos do lote')
        fotos = baixar_fotos(lote)
        if fotos:
            txt = (
                'Abra CADA foto abaixo com a ferramenta Read (são imagens) ANTES de escrever, e descreva em "fotos_vistas" o que vê em cada uma.\n'
                + '\n'.join(f'foto {i}: {p}' for i, p in enumerate(fotos, start=1))
            )
        else:
            txt = 'NÃO há fotos deste lote (o site não mostrou). Diga isso em "nao_deu_para_ver" e não fale do estado visual do carro.'
        cmd = [
            self.exe,
            '-p',
            '--output-format',
            'stream-json',
            '--verbose',
            '--model',
            self.modelo,
            '--max-turns',
            str(30 + 2 * len(fotos)),
            '--allowedTools',
            'WebSearch WebFetch' + (' Read' if fotos else ''),
        ]
        for d in sorted({os.path.dirname(p) for p in fotos}):
            cmd += ['--add-dir', d]
        entrada = PROMPT.format(dados=dados_do_lote(lote) + revisao(lote), fotos=txt)
        sessao = (lote.anterior or {}).get('_sessao') if lote.pergunta else None
        if sessao:  # revisão: continua a MESMA conversa que fez a análise (como o painel)
            cmd += ['--resume', sessao]
            entrada = (
                'Continuando a análise que você fez deste lote. Atenda a revisão pedida no fim e responda SÓ com o '
                'JSON completo, no mesmo formato de antes.\n\n' + dados_do_lote(lote) + revisao(lote)
            )
        total = len(fotos) + 12  # estimativa: uma leitura por foto + pesquisas; a barra nunca passa do fim
        passo = 0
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
        yield Andamento(
            passo=0, total=total, agora='Pedido enviado ao Claude Code. Aguardando a primeira atividade.'
        )
        final = None
        try:
            for linha in proc.stdout:
                try:
                    ev = json.loads(linha)
                except ValueError:
                    continue
                if ev.get('type') == 'assistant':
                    for bloco in (ev.get('message') or {}).get('content') or []:
                        if bloco.get('type') == 'tool_use':
                            passo = min(passo + 1, total - 1)
                            yield Andamento(passo=passo, total=total, agora=_o_que_faz(bloco, fotos))
                        elif bloco.get('type') == 'text' and '{' in (bloco.get('text') or ''):
                            yield Andamento(passo=total - 1, total=total, agora='Escrevendo o parecer')
                elif ev.get('type') == 'result':
                    final = ev
            proc.wait(timeout=60)
        finally:
            if proc.poll() is None:
                proc.kill()
        if final is None:
            erro = (proc.stderr.read() or '').strip()
            raise RuntimeError(f'o Claude parou sem responder: {erro[:150]}')
        if final.get('is_error'):
            msg = str(final.get('result') or final.get('subtype') or 'o Claude não conseguiu terminar')
            if 'authenticate' in msg.lower() or 'oauth' in msg.lower() or 'login' in msg.lower():
                msg = 'login do Claude Code vencido: abra um terminal, rode "claude" e faça /login'
            elif re.search(r'spend limit|usage limit|rate limit|weekly limit', msg, re.I):
                volta = re.search(r'resets ([^(]+)', msg)
                msg = (
                    'acabou o limite de uso do Claude'
                    + (f' (renova {volta.group(1).strip()})' if volta else '')
                    + ('; troque de IA em Configurações ou tente depois')
                )
            raise RuntimeError(msg[:200])
        m = re.search(r'\{.*\}', final.get('result') or '', re.S)
        if not m:
            raise RuntimeError('o Claude não devolveu o parecer')
        parecer = json.loads(m.group(0))
        if not parecer.get('resumo'):
            raise RuntimeError('o Claude devolveu um parecer vazio')
        parecer['_sessao'] = final.get('session_id')
        parecer['_fotos'] = len(fotos)
        yield Resultado(
            achados=tuple(Achado(a['tipo'], a['titulo'], a['detalhe']) for a in achados_do_parecer(parecer)),
            venda_rapida=None,
            sem_pressa=None,
            anuncios=0,
            fonte=_nome(self.modelo),
            parecer=parecer,
        )


# o mesmo pedido do painel atual (PROMPT_PRECO)
PROMPT_PRECO = """Preciso do preço de mercado de um carro usado: {carro}, ano modelo {ano}.
Pesquise anúncios À VENDA (OLX, Webmotors, iCarros, Mobiauto, Kavak, Chaves na Mão, Usadosbr, sites de lojas etc.).
1. Comece pelo estado do Rio de Janeiro. Se achar menos de 5, amplie para SP, MG, ES e depois o Brasil todo.
2. Aceite ano modelo {ano} (o mesmo modelo; versão/acabamento parecidos servem — anote a versão no título).
3. A OLX costuma bloquear leitura direta: use também os trechos dos resultados da busca (que já mostram preço) e as páginas
   de busca/listagem da Webmotors, iCarros, Mobiauto etc. Cada anúncio precisa de preço e link de onde você viu.
4. Marque de_leilao=true nos que dizem ser carro de leilão, sinistro, recuperado ou com monta.
Não invente anúncios. Responda SÓ com JSON:
{{"anuncios":[{{"titulo":"marca modelo versão ano","preco":numero,"km":numero ou null,"local":"cidade/UF","link":"url","de_leilao":true/false}}],
"obs":"uma frase: onde procurou e por que achou pouco, se for o caso"}}
(até 20 anúncios)."""


class PesquisaPrecos:
    """o Claude do PC pesquisa anúncios na internet (1 a 3 min, tem custo; só quando a pessoa clica)."""

    def __init__(self, modelo: str = '', chave: str = '', exe: str | None = None) -> None:
        self.exe = exe or _exe_claude()
        self.modelo = modelo or 'sonnet'

    def pesquisar(self, carro: str, ano: int | None) -> tuple[list[dict], str]:
        if not self.exe:
            raise RuntimeError('o Claude Code não está instalado neste PC')
        r = subprocess.run(
            [
                self.exe,
                '-p',
                '--output-format',
                'json',
                '--model',
                self.modelo,
                '--max-turns',
                '25',
                '--allowedTools',
                'WebSearch WebFetch',
            ],
            input=PROMPT_PRECO.format(carro=carro, ano=ano or 'não informado'),
            capture_output=True,
            text=True,
            encoding='utf-8',
            timeout=420,
            cwd=os.environ.get('TEMP') or None,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )
        try:
            d = json.loads(r.stdout)
        except ValueError:
            raise RuntimeError(f'resposta inválida do Claude: {(r.stdout or r.stderr)[:150]}') from None
        if d.get('is_error'):
            msg = str(d.get('result') or 'a IA não conseguiu pesquisar')
            if 'authenticate' in msg.lower() or 'login' in msg.lower():
                msg = 'login do Claude Code vencido: abra um terminal, rode "claude" e faça /login'
            elif re.search(r'spend limit|usage limit|rate limit|weekly limit', msg, re.I):
                volta = re.search(r'resets ([^(]+)', msg)
                msg = (
                    'acabou o limite de uso do Claude'
                    + (f' (renova {volta.group(1).strip()})' if volta else '')
                    + ('; troque de IA em Configurações ou tente depois')
                )
            raise RuntimeError(msg[:200])
        m = re.search(r'\{.*\}', d.get('result') or '', re.S)
        if not m:
            raise RuntimeError('a IA não devolveu a lista de anúncios')
        j = json.loads(m.group(0))
        return j.get('anuncios') or [], j.get('obs') or ''
