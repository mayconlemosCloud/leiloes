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
from modulos.relatorios.portas import (
    Achado,
    Andamento,
    LoteParaAnalise,
    PerguntaParaIA,
    Resposta,
    Resultado,
)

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


# pedido v2 (aprovado em 06/12: design/prompt-analise-completa-v2.md). A IA traz fatos e anúncios com link;
# as faixas de revenda e as contas são do sistema (relatorios.dominio), com as premissas de Configurações.
PROMPT = """Você é um especialista em compra de veículos em leilão no Brasil para REVENDA. Vai dar um PARECER PROFUNDO
sobre UM lote ({tipo}). O comprador mora em {cidade}, compra para revender e decide sozinho. Seja direto, honesto e
CONCRETO sobre ESTE veículo — nada de texto genérico. Português do Brasil, frases simples.

REGRAS FIXAS (não mude)
- O lance é SEMPRE do sistema. NÃO calcule nem proponha lance.
- Os preços de revenda e as faixas são calculados pelo SISTEMA com os anúncios que você trouxer. Você NÃO calcula
  faixa nem preço de revenda: traz anúncios reais com link e diz em qual faixa ESTE veículo deve vender e por quê.
- Total pago = lance + {comissao}% de comissão + taxa do lote. Nunca some frete, transferência nem conserto.
- Conserto fica separado da conta, mas PESQUISE o preço das peças (item 5).
- "modelo_fipe": copie EXATAMENTE um nome da lista "VERSÕES FIPE POSSÍVEIS".
- Campo que você não souber = null. Não invente. Se não tem base, não escreva o ponto.

TODO PONTO DIZ DE ONDE SAIU ("base") E QUÃO CERTO É ("certeza": "certo" | "provável" | "suspeita")
- "ficha" (copie o trecho) | "edital" (copie o trecho) | "foto N" (o que viu) | "pesquisa" (link) | "conta"

1. ORIGEM, DANO E DOCUMENTO (ficha, edital e fotos)
- De onde veio: financeira/banco (recuperado de financiamento), seguradora (sinistro), pátio/Detran, frota, outro.
- Se for de seguradora: pequena, média ou grande monta, e o que isso muda (volta a rodar? vistoria? só peças?).
- Procure: chassi remarcado, documento baixado, "conservado", alagamento, incêndio, furto/roubo recuperado,
  blindagem, gravame.
- Documento: vem com documento? Débitos (IPVA, multas, licenciamento): quem paga segundo o EDITAL?

2. ESTADO BÁSICO
- Tem chave? Liga? Anda? ("motor não testado" = risco). Km: leia no painel da foto, se aparecer.

3. FOTOS
{fotos}
- Descreva CADA foto. Avise foto repetida, de outro veículo, escura ou que não mostra nada.
- O que não dá para saber sem ver o veículo vai em "nao_deu_para_ver".

4. EDITAL (o que muda a decisão)
{edital}
- Prazo para pagar, prazo e local de retirada, multa por desistência, débitos, "venda no estado, sem garantia",
  prazo para transferir. Cite o trecho.

5. PEÇAS E CONSERTO (OBRIGATÓRIO: pesquise, não deixe em branco)
- Liste em "pecas" CADA peça que aparece quebrada, amassada, faltando, queimada ou com defeito nas fotos/ficha,
  mesmo se for só suspeita (aí "confirmado": false). Não diga "não dá para orçar": orce o que dá.
- Para CADA peça, FAÇA a busca no Mercado Livre ("mercado livre <peça> <marca> <modelo> <ano>") e traga de 1 a 3
  anúncios: menor e maior preço achados e o link do anúncio mais barato que serve. Escreva em "busca" o texto
  exato que você pesquisou (o sistema refaz a busca pelo Chrome do comprador se o site bloquear você).
- Compatibilidade: anúncio do mesmo modelo e geração (ano ±2) serve; se não tiver certeza, traga mesmo assim e
  escreva em "obs" "conferir compatibilidade". Só deixe preço e link null se a busca não mostrou NENHUM anúncio,
  e diga isso em "obs".
- Mão de obra: faixa estimada separada (R$ X a R$ Y), dentro de "custo_reparo_estimado", com o que entra nela.
- Sem nenhum dano visível nas fotos: "pecas": [] e "custo_reparo_estimado" começando com "Sem dano visível".
- O conserto NUNCA entra na conta do lance; é informação para ele decidir.
- Foto de anúncio de peça nunca prova o estado deste lote.

6. MERCADO DE REVENDA (o mais importante para ele)
- Procure anúncios À VENDA deste modelo, ano ±1 e versão parecida. Comece em {cidade}; com menos de
  {min_anuncios} anúncios, amplie para os estados vizinhos e depois o Brasil.
- Traga DOIS grupos, até 20 anúncios cada, na lista "anuncios" (marque "de_leilao"):
  a) de leilão: anúncios que dizem ser de leilão, sinistro, recuperado, com monta (procure "leilão", "sinistro",
     "recuperado", "monta" junto do modelo);
  b) comuns: os demais.
- Cada anúncio: título, preço, km, cidade, link e de_leilao. Só anúncio que você abriu ou viu no resultado da
  busca com preço. Nada de anúncio inventado.
- Se achar o MESMO modelo/ano/versão nos dois grupos, junte em "pares" (os dois links): é assim que o sistema
  mede quanto o leilão derruba o preço.
- Já levantado pelo sistema: {mercado}. Use, e diga se concorda.
- Diga a lacuna se faltou anúncio verificável. Preço pedido não é preço de venda.
- Diga se veículo de leilão deste modelo vende devagar, se o seguro costuma ser recusado ou mais caro, e se o
  preço de usado está caindo ("tendencia_preco").
- Diga quanto este modelo sofre com a concorrência dos carros chineses novos ("exposicao_chineses": Alta, Média
  ou Baixa): carros chineses na mesma faixa de preço e categoria derrubam a revenda.
- Escolha em qual faixa ESTE veículo deve vender e por quê (estado, dano, documento, km, cor, versão):
  "otima" (pessoa física, sem pressa), "boa" (pessoa física, normal), "apertada" (precisa vender logo)
  ou "no_limite" (repasse para lojista).

7. HISTÓRICO DE LEILÕES
- Lotes parecidos que já foram vendidos: {historico}. Se houver, diga se o lance atual está acima ou abaixo.

8. PROBLEMAS DO MODELO
- Problemas crônicos e recalls deste modelo/ano/motor/câmbio, com link. Diga se afeta ESTA versão.

NOTA E VEREDITO (sempre o mesmo critério; o sistema confere com as faixas depois)
- "Vale disputar": documento limpo ou monta pequena, sem dano estrutural, revenda rápida ou normal.
- "Com cuidado": dano leve/mecânico, documento com pendência resolvível, ou revenda devagar.
- "Evitar": monta média/grande, estrutural, motor, chassi remarcado, documento baixado.
- Nota 0 a 10: comece em 10 e tire 1 a 3 por ponto que pesa (dano, documento, revenda lenta, poucas fotos,
  motor não testado). Diga o que tirou.

DADOS DO LOTE
{dados}

Responda SÓ com JSON:
{{"veredito":"Vale disputar|Com cuidado|Evitar",
 "nota":{{"valor":0-10,"descontos":["-2: frente batida (foto 3)"]}},
 "resumo":"2 a 4 frases sobre ESTE veículo",
 "origem":{{"tipo":"financeira|seguradora|patio|frota|outro|null","monta":"pequena|media|grande|null",
           "alertas":["..."],"base":"...","trecho":"...","certeza":"..."}},
 "documento":{{"tem_documento":true/false/null,"debitos_quem_paga":"comprador|vendedor|null","trecho_edital":"..."}},
 "estado":{{"chave":true/false/null,"liga":true/false/null,"km":numero ou null,"base":"..."}},
 "edital":{{"prazo_pagamento":"...","retirada":"...","multa_desistencia":"...","outros":["..."]}},
 "fotos_vistas":[{{"foto":"1","o_que_vi":"...","problema":"repetida|outro veículo|escura|null"}}],
 "nao_deu_para_ver":["..."],
 "pontos_fortes":[{{"texto":"...","base":"...","trecho":"...","fonte":"url|null","certeza":"..."}}],
 "riscos":[{{"titulo":"...","explicacao":"...","custo":"R$ x a y|null","base":"...","trecho":"...","fonte":"url|null","certeza":"..."}}],
 "problemas_do_modelo":[{{"titulo":"...","explicacao":"...","fonte":"url"}}],
 "pecas":[{{"peca":"...","confirmado":true,"busca":"texto pesquisado no Mercado Livre","preco_min":numero ou null,
   "preco_max":numero ou null,"link":"url|null","obs":"conferir compatibilidade|null"}}],
 "custo_reparo_estimado":"peças R$ x a y + mão de obra R$ x a y (o que entra), e o que ficou de fora | Sem dano visível",
 "mercado":{{"data_pesquisa":"AAAA-MM-DD","onde_procurou":"...",
   "anuncios":[{{"titulo":"...","preco":numero,"km":numero ou null,"local":"cidade/UF","link":"url","de_leilao":true/false}}],
   "pares":[{{"comum":"link","leilao":"link"}}],
   "lacunas":"...","revende":"rápido|normal|devagar","seguro":"...","tendencia_preco":"subindo|estável|caindo|null"}},
 "faixa_esperada":{{"faixa":"otima|boa|apertada|no_limite","por_que":"..."}},
 "historico":"acima/abaixo dos lotes parecidos e quanto, ou null",
 "na_visita":["..."],
 "fontes":["urls"],
 "analise":{{"carro":"...","tipo":"Passeio|SUV|Caminhonete|Moto|Caminhão","modelo_fipe":"nome exato ou null",
   "revenda":"Alta|Média|Baixa","exposicao_chineses":"Alta|Média|Baixa","gravidade":"Bom|Leve|Mecânico/elétrico|Estrutural|Grave (motor)",
   "patio":"cidade/UF","perfil_desconto":"Desconto – Carro limpo|Desconto – Defeito mecânico/elétrico|Desconto – Sinistro recuperado ou blindado|Desconto – Defeito grave ou estrutural"}}}}"""


def pedido(lote: LoteParaAnalise, fotos: str) -> str:
    """o pedido inteiro (Claude e ChatGPT usam o mesmo)."""
    edital = (
        f'Edital: {lote.edital} — abra e leia (WebFetch) antes de responder.'
        if lote.edital
        else 'O sistema não tem o link do edital: procure-o na página do lote/leilão; se não achar, diga isso.'
    )
    mercado = json.dumps(lote.mercado, ensure_ascii=False) if lote.mercado else 'nada ainda'
    return PROMPT.format(
        tipo={'moto': 'moto'}.get(lote.tipo, 'carro'),
        cidade=lote.cidade or 'RJ',
        comissao=f'{lote.comissao_pct:g}',
        min_anuncios=lote.min_anuncios,
        fotos=fotos,
        edital=edital,
        mercado=mercado,
        historico=lote.historico or 'o sistema ainda não guarda arremates; diga "sem histórico"',
        dados=dados_do_lote(lote) + revisao(lote),
    )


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
            str(40 + 2 * len(fotos)),  # v2 pesquisa mais (anúncios, edital)
            '--allowedTools',
            'WebSearch WebFetch' + (' Read' if fotos else ''),
        ]
        for d in sorted({os.path.dirname(p) for p in fotos}):
            cmd += ['--add-dir', d]
        entrada = pedido(lote, txt)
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


# ── conversa sobre a análise (protótipo design/prototipo-perguntar-analise.html) ──

PROMPT_CONVERSA = """Você fez a análise completa de um veículo de leilão para um comprador que REVENDE. Agora ele
conversa com você sobre essa análise, começando pelo bloco indicado. Aja como uma IA normal, com todas as suas
ferramentas: você TEM internet, as fotos do lote{video} junto desta mensagem. Português do Brasil, simples.

COMO RESPONDER
- Faça o que ele pedir. "Investigue", "olha de novo", "confere", "por quê?": abra a página do lote e o edital, olhe
  as fotos de novo, pesquise o modelo, a monta, o leiloeiro, o que precisar, e traga o que achou com o link.
- Não responda "não sei" sem antes tentar descobrir. Se mesmo assim não der, diga o que tentou e o que falta.
- Diga de onde saiu cada coisa: foto N, vídeo m:ss, ficha, edital, link, conta do sistema.
- Números de revenda, lance máximo e lucro vêm das CONTAS DO SISTEMA: explique como ele chegou neles; se achar que
  estão errados, diga por quê (e marque corrigir), mas não troque por um número seu.
- A conta do comprador é lance + comissão + taxa. Nunca some frete, transferência nem conserto na conta.
- Se descobrir que a análise ERROU (dado, foto mal lida, anúncio de outro modelo, peça errada), diga o erro e marque
  "corrigir": true.
- Tamanho: o necessário. Pergunta simples, resposta curta; investigação, conte o que achou.

VEÍCULO: {veiculo}
BLOCO: {bloco}
LINKS DO LOTE: {links}
{fotos}

ANÁLISE (como você escreveu):
{parecer}

CONTAS DO SISTEMA:
{sistema}

CONVERSA ATÉ AGORA:
{historico}

PERGUNTA: {texto}

Responda SÓ com JSON:
{{"resposta":"...","base":"foto 3 · vídeo 0:20 · ficha · edital · link · conta do sistema","corrigir":false}}"""

_FORA_DA_CONVERSA = ('_fotos', '_antes', '_sessao')


def midias_da_conversa(p: PerguntaParaIA) -> tuple[list[str], str]:
    """as fotos do lote (as mesmas da análise) e os quadros dos vídeos do YouTube que vieram na pergunta.
    Devolve (arquivos, texto que diz à IA o que é cada imagem)."""
    from types import SimpleNamespace

    from .youtube_quadros import links_do_youtube, quadros

    fotos = baixar_fotos(SimpleNamespace(id=p.lote_id, fotos=p.fotos)) if p.fotos else []
    linhas = [f'foto {i}: {c}' for i, c in enumerate(fotos, start=1)]
    imagens = list(fotos)
    for link in links_do_youtube(p.texto)[:2]:
        try:
            q, desc = quadros(link, PASTA_FOTOS / 'video')
        except RuntimeError as erro:
            linhas.append(f'VÍDEO {link}: {erro}. Diga isso a ele.')
            continue
        linhas.append(f'QUADROS DO {desc}:')
        linhas += [f'  quadro {i}: {c}' for i, c in enumerate(q, start=1)]
        imagens += q
    return imagens, '\n'.join(linhas)


def pedido_conversa(p: PerguntaParaIA, midias: str = '') -> str:
    """o pedido da conversa (Claude, Codex e OpenAI usam o mesmo)."""
    parecer = {k: v for k, v in (p.parecer or {}).items() if k not in _FORA_DA_CONVERSA}
    historico = '\n'.join(f'- Ele: {q}\n  Você: {r}' for q, r in p.historico) or 'nenhuma pergunta antes'
    return PROMPT_CONVERSA.format(
        veiculo=p.veiculo,
        bloco=p.bloco,
        links=' · '.join(p.links) or 'não informados',
        video=' e os quadros do vídeo que ele mandou' if 'QUADROS DO' in midias else ' estão',
        fotos=('IMAGENS JUNTO DESTA MENSAGEM (na ordem):\n' + midias)
        if midias
        else 'Este lote não tem fotos.',
        parecer=json.dumps(parecer, ensure_ascii=False, default=str)[:24000],
        sistema=json.dumps(p.sistema, ensure_ascii=False, default=str),
        historico=historico,
        texto=p.texto,
    )


def resposta_do_texto(texto: str, quem: str) -> Resposta:
    m = re.search(r'\{.*\}', texto or '', re.S)
    try:
        j = json.loads(m.group(0)) if m else None
    except ValueError:
        j = None
    if not isinstance(j, dict) or not str(j.get('resposta') or '').strip():
        if (texto or '').strip():  # respondeu em texto solto: vale como resposta, sem base
            return Resposta(texto=texto.strip()[:6000], base='')
        raise RuntimeError(f'{quem} não respondeu')
    return Resposta(
        texto=str(j['resposta']).strip()[:6000],
        base=str(j.get('base') or '').strip(),
        corrigir=j.get('corrigir') is True,
    )


class ConversaClaude:
    """porta ConversaIA com o `claude` do PC: internet e as fotos/quadros do vídeo, como numa conversa normal."""

    def __init__(self, modelo: str = '', chave: str = '', exe: str | None = None) -> None:
        self.exe = exe or _exe_claude()
        self.modelo = modelo or 'sonnet'

    def responder(self, pergunta: PerguntaParaIA) -> Iterator[Andamento | Resposta]:
        if not self.exe:
            raise RuntimeError('o Claude Code não está instalado neste PC')
        yield Andamento(passo=0, total=0, agora='Separando as fotos (e o vídeo, se veio link)')
        imagens, midias = midias_da_conversa(pergunta)
        yield Andamento(passo=0, total=0, agora='O Claude está investigando para responder')
        cmd = [
            self.exe,
            '-p',
            '--output-format',
            'json',
            '--model',
            self.modelo,
            '--max-turns',
            str(30 + len(imagens)),
            '--allowedTools',
            'WebSearch WebFetch Read',
        ]
        for d in sorted({os.path.dirname(c) for c in imagens}):
            cmd += ['--add-dir', d]
        aviso = (
            '\nAbra com a ferramenta Read as imagens que precisar (são arquivos no PC).' if imagens else ''
        )
        r = subprocess.run(
            cmd,
            input=pedido_conversa(pergunta, midias) + aviso,
            capture_output=True,
            text=True,
            encoding='utf-8',
            timeout=900,
            cwd=os.environ.get('TEMP') or None,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )
        try:
            d = json.loads(r.stdout)
        except ValueError:
            raise RuntimeError(f'resposta inválida do Claude: {(r.stdout or r.stderr)[:150]}') from None
        if d.get('is_error'):
            raise RuntimeError(str(d.get('result') or 'o Claude não respondeu')[:200])
        yield resposta_do_texto(d.get('result') or '', 'o Claude')
