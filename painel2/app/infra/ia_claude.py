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


PROMPT_PARECER = """Você é um especialista em compra de carros em leilão no Brasil e vai dar um PARECER PROFUNDO sobre UM lote.
O comprador mora no RJ, quer o carro para uso próprio ou revenda, e decide sozinho: seja direto, honesto e prático.
Responda em português do Brasil, frases simples.

REGRAS FIXAS (não mude): o limite de lance já foi calculado pelo sistema (abaixo). NÃO recalcule lance.
Total pago = lance + 5% de comissão + taxa do lote — nunca some frete, transferência nem reparo ao total.
Fale de custo de conserto só como IDEIA para ele decidir. Use só os dados deste lote; não invente defeito que não está escrito.

PESQUISE NA INTERNET (WebSearch/WebFetch), rapidamente:
1. Problemas crônicos/conhecidos deste modelo, motor e câmbio no ano dele (ex.: recall, câmbio que quebra, motor que bebe óleo).
2. Quanto custam no Brasil as peças/consertos dos defeitos declarados neste carro (motor, câmbio, chave, airbag etc.).
3. Se o modelo revende bem e se o preço de usado está caindo.

DADOS DO LOTE:
{dados}

Responda SÓ com JSON:
{{"veredito":"Vale disputar" ou "Com cuidado" ou "Evitar",
"resumo":"2 a 4 frases: vale ou não, e o motivo principal",
"ate_onde_ir":"em qual faixa já calculada (ótimo, bom ou máximo) você pararia, e por quê",
"pontos_fortes":["..."],
"riscos":[{{"titulo":"...","explicacao":"...","custo":"R$ x a y ou null"}}],
"problemas_do_modelo":[{{"titulo":"...","explicacao":"...","fonte":"url ou null"}}],
"custo_reparo_estimado":"ideia da soma dos consertos (R$ x a y) ou 'não dá para estimar'",
"na_visita":["o que olhar no pátio"],
"fontes":["urls consultadas"]}}"""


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

    def parecer_profundo(self, dados):
        """parecer profundo de UM lote, com pesquisa na internet (só quando a pessoa clica; ~2 a 5 min e tem custo). -> dict."""
        exe = shutil.which('claude')
        if not exe: raise RuntimeError('o Claude Code não está instalado neste PC')
        r = subprocess.run([exe, '-p', '--output-format', 'json', '--model', 'sonnet', '--max-turns', '25', '--allowedTools', 'WebSearch WebFetch'],
                           input=PROMPT_PARECER.format(dados=dados), capture_output=True, text=True, encoding='utf-8', timeout=600,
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
