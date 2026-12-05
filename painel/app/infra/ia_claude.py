"""IA Claude (adaptador da porta AnalistaIA) — opcional e DESLIGADA por padrão (pode ter custo).
Recebe só os dados DESTE lote (ficha do site + FIPE oficial) e devolve as colunas de opinião; nunca escreve lance.
Credenciais: ANTHROPIC_API_KEY (SDK) ou, se não houver, o `claude` (Claude Code) instalado no PC.
"""
import json, os, re, shutil, subprocess
from ..dominio.analise import CAMPOS, PERFIS
from ..dominio.ficha import GRAVIDADES

ESQUEMA = {
    'type': 'object',
    'properties': {
        'carro': {'type': 'string', 'description': CAMPOS['carro'][2]},
        'tipo': {'type': 'string', 'enum': ['Passeio', 'SUV', 'Caminhonete', 'Moto', 'Caminhão']},
        'km': {'type': ['number', 'null'], 'description': 'km da ficha; null se não informada'},
        'nota': {'type': 'number', 'description': CAMPOS['nota'][2]},
        'opiniao': {'type': 'string', 'description': CAMPOS['opiniao'][2]},
        'revenda': {'type': 'string', 'enum': ['Alta', 'Média', 'Baixa']},
        'defeitos': {'type': 'string', 'description': CAMPOS['defeitos'][2]},
        'gravidade': {'type': 'string', 'enum': GRAVIDADES},
        'documento': {'type': 'string', 'description': CAMPOS['documento'][2]},
        'patio': {'type': 'string'},
        'taxa': {'type': ['number', 'null'], 'description': 'soma das despesas escritas na ficha (operacional + logística); null se não achar'},
        'perfil_desconto': {'type': 'string', 'enum': PERFIS},
        'fipe_confere': {'type': 'boolean', 'description': 'a versão FIPE informada é a do veículo do lote?'},
    },
    'required': ['carro', 'tipo', 'km', 'nota', 'opiniao', 'revenda', 'defeitos', 'gravidade', 'documento', 'patio', 'taxa', 'perfil_desconto', 'fipe_confere'],
    'additionalProperties': False,
}

def prompt(info):
    l, f = info['lote'], info['fipe'] or {}
    fipe_txt = f'"{f["modelo"]}" = R$ {f["valor"]:,.0f}'.replace(',', '.') if f.get('valor') else 'não encontrada'
    return f"""Você preenche UMA linha da planilha de análise de leilão de veículos de banco/financeira (Freitas Leiloeiro, SP).
O comprador quer o veículo para USO PRÓPRIO (mora no RJ). Responda em português do Brasil, frases simples e curtas.
Use SOMENTE as informações abaixo (deste lote, deste leilão). Se algo não estiver na ficha, escreva "não informado" — não invente.

Leilão {l['leilao']} ({info.get('leilao_nome') or ''}) · Lote {l['lote']}: {l['titulo']} · ano {l['ano']} · situação no site: {l['status']}
FIPE oficial encontrada: {fipe_txt}

Como preencher (mesmas regras da planilha):
- perfil_desconto: "{PERFIS[0]}" se não há defeito sério (financiamento/locadora); "{PERFIS[1]}" para arrefecimento, correia, airbag, injeção,
  elétrica, ferrugem, câmbio, motor não original; "{PERFIS[2]}" para sinistro recuperado ou blindado; "{PERFIS[3]}" para motor (biela, cabeçote,
  alagamento, motor faltando) ou dano estrutural (longarina, monobloco).
- gravidade: Bom / Leve (para-brisa, sem chave, estepe, etiquetas) / Mecânico/elétrico / Estrutural / Grave (motor).
- taxa: some os valores de despesas/taxas do lote escritos na ficha (operacional, pátio, logística). Se não houver, null.
- nota 0–10: defeitos, km, idade, facilidade de revenda e documento. NÃO depende do lance.
- opinião: diga se vale disputar e por quê. Não calcule lances: o sistema calcula pela regra.
- fipe_confere: false se a versão FIPE acima não for o mesmo modelo/motor do lote.
Nunca considere frete, transferência nem reparo.

Ficha do lote no site (texto bruto):
<ficha>
{info['ficha']}
</ficha>"""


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


PROMPT_PARECER = """Você é um especialista em compra de carros em leilão no Brasil e vai dar um PARECER PROFUNDO sobre UM lote específico.
O comprador mora no RJ e decide sozinho. Seja direto, honesto e CONCRETO sobre ESTE carro — nada de texto genérico que serviria para qualquer carro.
Responda em português do Brasil, frases simples.

REGRAS FIXAS (não mude): o lance é SEMPRE calculado pelo sistema. NÃO calcule nem proponha valor de lance novo.
Sua análise SUBSTITUI a análise automática (que é superficial): preencha o bloco "analise" com o que a ficha, as fotos e a pesquisa mostram.
Campo que você não souber = null (o sistema mantém o que já tinha). Não invente.
- "modelo_fipe": a versão certa, copiada EXATAMENTE de um nome da lista "VERSÕES FIPE POSSÍVEIS" (o valor vem da tabela oficial, não de você).
- PREÇO DE MERCADO: use SOMENTE o "Mercado (OLX no RJ)" dos dados abaixo (comum e de leilão). NÃO use preço de outros sites; se faltar, diga que faltou.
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
3. Se revende bem e se o preço de usado está caindo.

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
"taxa":"soma das despesas escritas na ficha, número ou null",
"perfil_desconto":"Desconto – Carro limpo|Desconto – Defeito mecânico/elétrico|Desconto – Sinistro recuperado ou blindado|Desconto – Defeito grave ou estrutural"}}}}"""


class ClaudeAnalista:
    def __init__(self, modelo):
        self.nome = modelo

    def opinar(self, info):
        p = prompt(info)
        if os.environ.get('ANTHROPIC_API_KEY') or os.environ.get('ANTHROPIC_AUTH_TOKEN'): return self._sdk(p)
        return self._cli(p)

    def pesquisar_precos(self, carro, ano):
        """a IA pesquisa anúncios na internet (pode levar 1 a 3 min e tem custo). -> [{titulo, preco, km, link, de_leilao}]."""
        p = PROMPT_PRECO.format(carro=carro, ano=ano)
        exe = shutil.which('claude')
        if not exe: raise RuntimeError('o Claude Code não está instalado neste PC')
        r = subprocess.run([exe, '-p', '--output-format', 'json', '--model', 'sonnet', '--max-turns', '25', '--allowedTools', 'WebSearch WebFetch'],
                           input=p, capture_output=True, text=True, encoding='utf-8', timeout=420, cwd=os.environ.get('TEMP') or None)
        try: d = json.loads(r.stdout)
        except ValueError: raise RuntimeError(f'resposta inválida do claude: {(r.stdout or r.stderr)[:150]}')
        if d.get('is_error'): raise RuntimeError(str(d.get('result') or 'a IA não conseguiu pesquisar')[:200])
        try:
            with open(os.path.join(os.path.dirname(__file__), '..', '..', 'ia_precos.log'), 'a', encoding='utf-8') as f:
                f.write('--- ' + f'{carro} {ano}' + chr(10) + str(d.get('result')) + chr(10))
        except OSError: pass
        m = re.search(r'\{.*\}', d.get('result') or '', re.S)
        if not m: raise RuntimeError('a IA não devolveu a lista de anúncios')
        j = json.loads(m.group(0))
        self.ultima_obs = j.get('obs') or ''
        return j.get('anuncios') or []

    nome_profundo = 'Claude Sonnet + pesquisa na internet'

    def parecer_profundo(self, dados, fotos=(), sessao=None):
        """parecer profundo de UM lote, com pesquisa na internet e as fotos que o usuário colou (só quando a pessoa clica;
        ~2 a 6 min e tem custo). fotos = caminhos de arquivos de imagem. -> dict."""
        exe = shutil.which('claude')
        if not exe: raise RuntimeError('o Claude Code não está instalado neste PC')
        fotos = list(fotos)
        if fotos:
            txt = ('Abra CADA foto abaixo com a ferramenta Read (são imagens) ANTES de escrever, e descreva em "fotos_vistas" o que vê em cada uma.\n'
                   + '\n'.join(f'foto {i}: {p}' for i, p in enumerate(fotos, start=1)))
        else:
            txt = 'NÃO há fotos deste lote (o site não mostrou). Diga isso em "nao_deu_para_ver" e não fale do estado visual do carro.'
        cmd = [exe, '-p', '--output-format', 'json', '--model', 'sonnet', '--max-turns', str(30 + 2 * len(fotos)),
               '--allowedTools', 'WebSearch WebFetch' + (' Read' if fotos else '')]
        for d in sorted({os.path.dirname(p) for p in fotos}): cmd += ['--add-dir', d]
        entrada = PROMPT_PARECER.format(dados=dados, fotos=txt)
        if sessao:          # revisão: continua a MESMA conversa que fez a análise
            cmd += ['--resume', sessao]
            entrada = ('Continuando a análise que você fez deste lote. Atenda a revisão pedida no fim e responda SÓ com o JSON completo, '
                       'no mesmo formato de antes.' + chr(10) + chr(10) + dados)
        r = subprocess.run(cmd, input=entrada, capture_output=True, text=True, encoding='utf-8', timeout=900,
                           cwd=os.environ.get('TEMP') or None)
        try: d = json.loads(r.stdout)
        except ValueError: raise RuntimeError(f'resposta inválida do claude: {(r.stdout or r.stderr)[:150]}')
        if d.get('is_error'):
            msg = str(d.get('result') or d.get('terminal_reason') or 'a IA não conseguiu terminar')
            if 'authenticate' in msg.lower() or 'oauth' in msg.lower(): msg = 'login do Claude Code vencido: rode "claude" num terminal e faça /login'
            raise RuntimeError(msg[:200])
        m = re.search(r'\{.*\}', d.get('result') or '', re.S)
        if not m: raise RuntimeError('a IA não devolveu o parecer')
        j = json.loads(m.group(0))
        if not j.get('resumo'): raise RuntimeError('a IA devolveu um parecer vazio')
        j['_sessao'] = d.get('session_id')
        return j

    def _sdk(self, p):
        import anthropic
        r = anthropic.Anthropic().messages.create(model=self.nome, max_tokens=4000,
                                                  output_config={'effort': 'low', 'format': {'type': 'json_schema', 'schema': ESQUEMA}},
                                                  messages=[{'role': 'user', 'content': p}])
        if r.stop_reason == 'refusal': raise RuntimeError('a IA recusou a análise')
        return json.loads(next(b.text for b in r.content if b.type == 'text'))

    def _cli(self, p):
        exe = shutil.which('claude')
        if not exe: raise RuntimeError('sem ANTHROPIC_API_KEY e sem o Claude Code instalado')
        texto = p + '\n\nResponda APENAS com um objeto JSON com as chaves: ' + ', '.join(ESQUEMA['required']) + \
            f'. perfil_desconto deve ser exatamente um de: {PERFIS}.'
        r = subprocess.run([exe, '-p', '--output-format', 'json', '--model', 'opus', '--max-turns', '1'], input=texto, capture_output=True,
                           text=True, encoding='utf-8', timeout=300, cwd=os.environ.get('TEMP') or None)
        try: d = json.loads(r.stdout)
        except ValueError: raise RuntimeError(f'resposta inválida do claude: {(r.stdout or r.stderr)[:150]}')
        if d.get('is_error'):
            msg = str(d.get('result') or d.get('terminal_reason'))
            if 'authenticate' in msg.lower() or 'oauth' in msg.lower():
                msg = 'login do Claude Code vencido: abra um terminal, rode "claude" e faça /login (ou defina ANTHROPIC_API_KEY)'
            raise RuntimeError(msg[:200])
        m = re.search(r'\{.*\}', d.get('result') or '', re.S)
        if not m: raise RuntimeError('a IA não devolveu JSON')
        return json.loads(m.group(0))
