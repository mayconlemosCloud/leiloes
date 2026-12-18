# Gera design/arquitetura.html: como o sistema novo se organiza (processos, pastas, status, produção).
# Usa os mesmos tokens e ícones das telas v5 (tom B claro).
import pathlib
import gerar_v5 as v5
from gerar_v4 import ic, etiqueta

AQUI = pathlib.Path(__file__).parent


def no(x, y, w, h, rot, titulo, sub, cls=''):
    return (f'<div class="no {cls}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px">'
            f'<div class="rot">{rot}</div><b>{titulo}</b><div class="s">{sub}</div></div>')


def rotulo(x, y, txt, cls=''):
    return f'<span class="rl {cls}" style="left:{x}px;top:{y}px">{txt}</span>'


LARG = 1616                       # largura útil dentro do cartão
W, VAO = 248, 94
xs = [i * (W + VAO) for i in range(5)]
c = [x + W // 2 for x in xs]       # centro de cada coluna
setas = ''.join(f'<path d="M{xs[i] + W} 115H{xs[i + 1] - 4}"/>' for i in range(4))
mapa = f'''<div class="mapa">
<svg width="{LARG}" height="450" class="setas"><defs><marker id="p" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 10 5 0 10z" fill="#7652FA"/></marker></defs>
<g stroke="#7652FA" stroke-width="2.2" fill="none" marker-end="url(#p)">
{setas}
<path d="M{c[4]} 55V24H{c[2]}V51"/>
<path d="M{c[2]} 180V266"/><path d="M{c[3]} 266V184"/><path d="M{c[4]} 180V266"/>
<path d="M{xs[1] + W - 20} 268 {xs[2] + 40} 184"/>
<path d="M{xs[3]} 330H{xs[2] + W + 4}" marker-start="url(#p)"/>
</g></svg>
{no(xs[0], 55, W, 125, 'Fora do sistema', 'Live do leiloeiro', 'Vídeo do YouTube, site da VIP, telão da Sodré.')}
{no(xs[1], 55, W, 125, 'Processo · 1 por leilão', 'Leitor da live', 'Lê lote, lance e fase a cada 2 s. Pode rodar no servidor ou num PC.', 'novo')}
{no(xs[2], 55, W, 125, 'Processo · Django', 'API', 'Regras, login e créditos. Grava a leitura e calcula o “você pagaria”.', 'centro')}
{no(xs[3], 55, W, 125, 'Serviço pronto · Centrifugo', 'Tempo real', 'Recebe 1 mensagem e entrega para milhares de telas abertas.')}
{no(xs[4], 55, W, 125, 'SvelteKit · celular e PC', 'App', 'Começa como site que se instala (PWA). Depois vai para as lojas.')}
{no(xs[1], 270, W, 115, 'Serviço de fora', 'Pix', 'O banco avisa a API quando o pagamento cai.')}
{no(xs[2], 270, W, 115, 'Banco', 'PostgreSQL', 'Dados, fila de tarefas e busca em português.', 'banco')}
{no(xs[3], 270, W, 115, 'Processo · mesmo código', 'Trabalhador', 'Relatório da IA, FIPE, anúncios e PDF. Cada etapa grava e avisa.')}
{no(xs[4], 270, W, 115, 'Serviço pronto', 'Arquivos', 'Fotos e PDF, guardados fora do servidor (padrão S3).')}
<div class="no nota-no" style="left:0;top:270px;width:{W}px;height:115px"><div class="rot">Onde roda o leitor</div><div class="s">1º teste num servidor Linux. Se o YouTube bloquear, roda num mini-PC com internet de casa. A API não muda.</div></div>
{''.join(rotulo(xs[i] + W + 6, 92, t) for i, t in enumerate(['vídeo / site', 'leitura', 'publica', 'empurra']))}
{rotulo(c[3] - 120, 10, 'pedir relatório · pagar · favoritar')}
{rotulo(c[2] + 10, 212, 'grava')}{rotulo(c[3] + 10, 212, 'andamento 7 de 15')}{rotulo(c[4] + 10, 212, 'fotos, PDF')}
{rotulo(xs[1] + W - 150, 222, 'pagamento caiu')}{rotulo(xs[2] + W + 26, 306, 'fila')}
<div class="sentry">{ic('alerta', 16)}<span><b>Sentry</b> recebe erro de qualquer caixa, com a tela e o passo onde aconteceu. Sem e-mail nem CPF da pessoa.</span></div>
</div>'''

backend = '''<i># backend/  · Django 6, um projeto só, dividido por assunto do negócio</i>
config/
  settings/          <i>base · local · producao · teste (segredos só em variável de ambiente)</i>
  urls.py  asgi.py
nucleo/              <i>peças de todos: dinheiro (Decimal), erros, relógio, eventos, porta TempoReal</i>
modulos/
  leiloes/           <i>leiloeiro, leilão, lote, ficha, edital</i>
    dominio.py       <i>regra pura, sem Django: dá para testar em milissegundos</i>
    models.py        <i>tabelas</i>
    servicos.py      <i>escrever: lote_importar(), lote_favoritar()</i>
    consultas.py     <i>ler: agenda_do_leilao(), lote_ficha()</i>
    api.py           <i>FACHADA: única porta que os outros módulos podem usar</i>
    rotas.py         <i>endpoints (Django Ninja → gera o contrato OpenAPI)</i>
    tarefas.py       <i>trabalhos da fila: finos, só chamam serviços</i>
    tests/
  ao_vivo/           <i>leitura, "o vídeo manda", placar, você pagaria</i>
  relatorios/        <i>pedido → fila → IA → pronto ou falhou (máquina de estados)</i>
  creditos/          <i>saldo em livro-razão: reservar · usar · devolver; Pix</i>
  precos/            <i>FIPE e anúncios → margem de revenda</i>
  busca/             <i>lote, edital e relatório (tsvector + unaccent)</i>
  contas/            <i>login, aparência, avisos</i>
integracoes/         <i>o mundo de fora, trocável: freitas, vip, sodre, ia, pix, fipe, ocr</i>
leitor/              <i>o processo da live: fonte → quadro → OCR → leitura → API</i>
.importlinter        <i>a CI barra import proibido entre camadas e módulos</i>'''

frontend = '''<i># frontend/  · SvelteKit + TypeScript, build estático (sem servidor Node)</i>
src/
  routes/            <i>telas: só montam peças, não têm regra</i>
    ao-vivo/[leilao]/
    leilao/[leilao]/
    lote/[id]/       <i>a ficha: UMA só, vira página no celular e painel no PC</i>
    conta/
  lib/
    tokens/          <i>base.css · tema.css (claro e escuro)</i>
    ui/              <i>peças sem regra: Botao, Etiqueta, Cartao, Abas, Gaveta, Faixa</i>
    modulos/         <i>a mesma divisão do backend</i>
      ao-vivo/       <i>Placar, estado do lance</i>
      relatorios/    <i>StatusRelatorio: etiqueta, botão e ficha leem o mesmo estado</i>
      lotes/  creditos/  busca/
    api/
      gerado/        <i>tipos gerados do contrato do Django: ninguém escreve à mão</i>
      cliente.ts     <i>openapi-fetch</i>
    tempo-real/      <i>um canal só: atualiza o status em todas as telas</i>
  service-worker/    <i>abre rápido e funciona como app instalado</i>
e2e/                 <i>Playwright: fluxos inteiros (ao vivo, pedir relatório, pagar)</i>'''

regras_pastas = [
    ('Dividido por assunto, não por tipo de arquivo', 'Como a Shopify e o PostHog: “leilões”, “relatórios”, “créditos”. Quem mexe em créditos abre uma pasta só.'),
    ('Cada módulo tem uma porta só: api.py', 'Relatórios chama créditos por creditos.api.reservar(). Nunca mexe na tabela do outro. O PostHog chama isso de fachada.'),
    ('A máquina confere as fronteiras', 'import-linter no Python e regra de import no front. Se alguém “atalhar”, a CI fica vermelha.'),
    ('Mesmo código, três comandos', 'API, trabalhador e leitor são o mesmo projeto. Para aguentar mais gente, sobe mais cópias do que estiver cheio.'),
]

estados = ['Sem relatório', 'Na fila', 'Gerando 7 de 15', 'Pronto']
fluxo_estado = ''.join(
    f'<div class="est {c}">{etiqueta(t, k)}</div>' + ('<span class="sx">→</span>' if i < 3 else '')
    for i, (t, k, c) in enumerate(zip(estados, ['neutra', 'marca', 'marca', 'ok'], ['', '', '', ''])))

py = '''<i># modulos/relatorios/servicos.py  · regra de uso, sem HTTP</i>
@transaction.atomic
def relatorio_pedir(*, pessoa: Pessoa, lote_id: int) -> Acesso:
    rel, novo = Relatorio.objects.select_for_update().get_or_create(lote_id=lote_id)
    acesso, criado = Acesso.objects.get_or_create(relatorio=rel, pessoa=pessoa)
    if not criado:
        return acesso                          <i># clicou 2 vezes: não cobra 2 vezes</i>
    creditos.api.reservar(pessoa, motivo=acesso)   <i># outro módulo, só pela fachada</i>
    if novo:
        rel.enfileirar()                       <i># transição protegida: sem_relatorio → na_fila</i>
        rel.save()
        transaction.on_commit(partial(gerar_relatorio.enqueue, relatorio_id=rel.id))
    return acesso'''

sv = '''<i>&lt;!-- lib/modulos/relatorios/StatusRelatorio.svelte --&gt;</i>
&lt;script lang="ts"&gt;
  import { relatorios } from './estado.svelte';  <i>// o tempo real alimenta</i>
  import Etiqueta from '$lib/ui/Etiqueta.svelte';
  let { loteId } = $props();
  const r = $derived(relatorios.de(loteId));
&lt;/script&gt;
&lt;Etiqueta tipo={r.cor}&gt;{r.texto}&lt;/Etiqueta&gt;
<i>&lt;!-- agenda, ficha e botão usam esta MESMA peça --&gt;</i>'''

passos = [
    ('1', 'Commit', 'Antes de subir: formatação e erros simples (pre-commit).'),
    ('2', 'Conferência automática', 'ruff, svelte-check, import-linter, eslint. O contrato e os tipos do front são gerados de novo e precisam bater.'),
    ('3', 'Testes', 'pytest (regras e serviços com banco), Hypothesis (contas de dinheiro), Vitest (peças).'),
    ('4', 'Uma imagem Docker', 'A mesma imagem vai para teste e produção. Muda só a variável de ambiente.'),
    ('5', 'Ambiente de teste', 'Cópia da produção. Playwright faz os fluxos de dinheiro e do ao vivo.'),
    ('6', 'Produção', 'Migração que não trava o banco. check --deploy. Se der ruim, volta a versão anterior.'),
    ('7', 'De olho', 'Sentry com o erro e a tela. Logs como fluxo. Aviso se o leitor parar.'),
]

bugs = [
    ('Contrato com tipos de ponta a ponta', 'O Django gera o contrato (OpenAPI) e o front gera os tipos dele. Se um campo muda no servidor, o front nem compila.'),
    ('Dinheiro calculado num lugar só', 'Hoje a versão web faz a mesma conta em Python e em JavaScript. No novo, o servidor calcula e a tela só mostra. O Hypothesis testa milhares de lances.'),
    ('Mais testes de “pedaço junto”', 'Kent C. Dodds: “mostly integration”. Poucos testes de ponta a ponta, só onde dá prejuízo: pagar, pedir relatório, ao vivo.'),
    ('Clique duplo não cobra duas vezes', 'Pedido de relatório e Pix com chave única. Pedir de novo devolve o mesmo pedido.'),
    ('Estado só muda por transição', 'django-fsm-2: não dá para pular de “na fila” para “pronto” na mão. E dois trabalhadores não gravam por cima um do outro.'),
    ('Erro aparece antes da reclamação', 'Sentry mostra o erro com a tela e o passo. O leitor parado vira aviso na hora.'),
]

fica_muda = [
    ('fica', 'Regras puras separadas (o painel atual já tem domínio, portas, casos e adaptadores)'),
    ('fica', 'Configuração em base, local e produção; consultas separadas (versão web)'),
    ('fica', 'Testes com quadros reais da Freitas'),
    ('muda', 'Leitura no navegador de cada pessoa → um leitor por leilão (o Android não deixa capturar aba)'),
    ('muda', 'Conta repetida em Python e JS → o servidor calcula, a tela mostra'),
    ('muda', 'Faixas ótimo, bom e apertado → margem de revenda (o que você aprovou)'),
    ('muda', 'SQLite → PostgreSQL; páginas Django + JS solto → SvelteKit'),
    ('muda', 'Relatório por pessoa → relatório por lote: a IA roda 1 vez e vende para quantos pedirem'),
]

fontes = [
    ('HackSoft Django Styleguide', 'github.com/HackSoftware/Django-Styleguide', 'services para escrever e selectors para ler; API fina; config/django com base, local, produção e teste'),
    ('PostHog · pasta products/', 'github.com/PostHog/posthog/tree/master/products', 'um produto por pasta, com backend e frontend; outros só entram pela facade; tipos do OpenAPI gerados'),
    ('Cosmic Python · cap. 4', 'cosmicpython.com/book/chapter_04_service_layer.html', 'domain, service_layer, adapters, entrypoints; testes unit, integration e e2e'),
    ('Shopify · Deconstructing the Monolith', 'shopify.engineering/deconstructing-monolith-…', 'mais módulos sem mais coisas para publicar; dividir por conceito do negócio'),
    ('SvelteKit · Project structure', 'svelte.dev/docs/kit/project-structure', 'src/lib, src/routes; pasta server só no servidor; testes Playwright'),
    ('SvelteKit · Single-page apps', 'svelte.dev/docs/kit/single-page-apps', 'build estático com fallback; serve para app de celular; primeira abertura mais lenta'),
    ('Feature-Sliced Design', 'feature-sliced.design/docs/get-started/overview', 'camadas que só importam para baixo; fatias por assunto'),
    ('Bulletproof React', 'github.com/alan2207/bulletproof-react', 'pasta features; nada de import entre features; shared → features → app conferido por eslint'),
    ('Immich (app grande em SvelteKit)', 'github.com/immich-app/immich', 'lib com components, stores, services; contrato OpenAPI na pasta open-api'),
    ('Django 6.0 · notas e Tasks', 'docs.djangoproject.com/en/6.0/topics/tasks/', 'fila oficial do Django: a tarefa se escreve igual em qualquer backend; enfileirar no on_commit'),
    ('django-tasks-db', 'github.com/RealOrangeOne/django-tasks-db', 'o trabalhador da fila oficial (db_worker), guardando as tarefas no próprio PostgreSQL; escolhido no lugar do Procrastinate por seguir o padrão do Django'),
    ('Django Ninja', 'django-ninja.dev', 'API com tipos e OpenAPI automático'),
    ('openapi-typescript', 'openapi-ts.dev', 'tipos TypeScript a partir do OpenAPI, sem código extra no app'),
    ('Centrifugo', 'centrifugal.dev', 'servidor de tempo real com SSE e WebSocket; escala em vários nós; funciona com qualquer backend'),
    ('Import Linter', 'import-linter.readthedocs.io', 'contratos de camadas, independência e proibição conferidos na CI'),
    ('django-fsm-2', 'github.com/django-commons/django-fsm-2', 'estado só muda por transição; trava contra gravação concorrente'),
    ('django-pg-zero-downtime-migrations', 'github.com/tbicr/django-pg-zero-downtime-migrations', 'migração sem travar tabela: índice concurrently, lock_timeout'),
    ('Twelve-Factor App', '12factor.net', 'config no ambiente, processos sem estado, mais cópias para escalar, logs como fluxo'),
    ('Django · deployment checklist', 'docs.djangoproject.com/en/6.0/howto/deployment/checklist/', 'check --deploy, DEBUG falso, HTTPS, Sentry'),
    ('Testing Trophy · Kent C. Dodds', 'kentcdodds.com/blog/the-testing-trophy-…', 'estático, unidade, integração e ponta a ponta; a maioria de integração'),
    ('Hypothesis', 'hypothesis.readthedocs.io', 'gera milhares de entradas para achar o caso esquecido'),
    ('caniuse · getDisplayMedia', 'caniuse.com/mdn-api_mediadevices_getdisplaymedia', 'Chrome no Android não captura tela ou aba; iPhone só a partir do iOS 27'),
    ('Material · tema escuro', 'm2.material.io/design/color/dark-theme.html', 'cinza #121212 e não preto; superfície mais clara para dar profundidade; cor dessaturada'),
]

CSS = v5.CSS + '''
.pag{background:var(--fundo);color:var(--tx)}
.blc{background:var(--sup);border-radius:24px;padding:22px 24px;box-shadow:var(--sombra);margin-top:10px}
.mapa{position:relative;width:1616px;height:450px}
.setas{position:absolute;left:0;top:0}
.no{position:absolute;background:var(--sup);border-radius:18px;padding:14px 16px;box-shadow:0 0 0 1px var(--ln),0 8px 20px rgba(24,22,31,.06);display:flex;flex-direction:column;gap:4px}
.no b{font-size:18px;font-weight:800;letter-spacing:-.2px}.no .s{font-size:13px;line-height:1.4}
.no.centro{box-shadow:0 0 0 2px var(--marca),0 10px 24px rgba(118,82,250,.18)}
.no.novo::after{content:'Novo';position:absolute;top:12px;right:12px;font-size:11px;font-weight:800;color:var(--marca-t);background:var(--marca-s);border-radius:99px;padding:2px 8px}
.no.banco{background:var(--sup2)}
.nota-no{background:transparent;box-shadow:none;border:1.5px dashed var(--ln2)}
.rl{position:absolute;font-size:12px;font-weight:700;color:var(--marca-t);background:var(--fundo);padding:1px 6px;border-radius:6px;white-space:nowrap}
.blc .rl{background:var(--sup)}
.sentry{position:absolute;left:0;right:0;top:404px;display:flex;gap:8px;align-items:center;font-size:13px;color:var(--tx2);border:1.5px dashed var(--ln2);border-radius:14px;padding:10px 14px}
.duas{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:10px}
.arv{background:#15141B;color:#E6E3F0;border-radius:20px;padding:18px 20px;font:13px/1.62 ui-monospace,Consolas,monospace;white-space:pre;overflow:hidden}
.arv i{color:#8E8AA3;font-style:normal}.arv b{color:#C3B5FF;font-weight:500}
.reg4{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-top:14px}
.reg{background:var(--sup);border-radius:18px;padding:14px 16px;box-shadow:0 0 0 1px var(--ln)}.reg b{display:block;margin-bottom:4px;font-size:15px}.reg span{font-size:13px;color:var(--tx2)}
.estados{display:flex;align-items:center;gap:10px;flex-wrap:wrap}.sx{color:var(--tx3);font-weight:800}
.est .eti{font-size:14px;padding:7px 14px}
.ramo{display:flex;gap:10px;align-items:center;margin-top:10px;font-size:13.5px;color:var(--tx2)}
.ouv{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-top:14px}
.ouv div{background:var(--sup2);border-radius:14px;padding:10px 12px;font-size:13px}.ouv b{display:block;font-size:14px}
.passos7{display:grid;grid-template-columns:repeat(7,1fr);gap:10px;margin-top:10px}
.pas{background:var(--sup);border-radius:18px;padding:14px;box-shadow:0 0 0 1px var(--ln);position:relative}
.pas .n{width:30px;height:30px;border-radius:50%;background:var(--marca);color:#fff;font-weight:800;display:flex;align-items:center;justify-content:center;margin-bottom:8px}
.pas b{display:block;font-size:14.5px;margin-bottom:4px}.pas span{font-size:12.5px;color:var(--tx2)}
.bugs{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-top:10px}
.bug{background:var(--sup);border-radius:18px;padding:16px;box-shadow:0 0 0 1px var(--ln)}.bug b{display:block;margin-bottom:4px;font-size:15px}.bug span{font-size:13px;color:var(--tx2)}
.fm{display:grid;grid-template-columns:1fr 1fr;gap:8px 24px;margin-top:10px}
.fm div{display:flex;gap:10px;align-items:flex-start;font-size:14px;background:var(--sup);border-radius:14px;padding:10px 14px;box-shadow:0 0 0 1px var(--ln)}
.fm .eti{flex:none}
.fontes{display:grid;grid-template-columns:1fr 1fr;gap:6px 24px;margin-top:10px}
.fonte{font-size:13px;padding:8px 0;border-bottom:1px solid var(--ln)}.fonte b{font-size:13.5px}.fonte code{font:12px ui-monospace,Consolas,monospace;color:var(--marca-t)}
.fonte span{display:block;color:var(--tx2)}
.confronto{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-top:10px}
.conf{background:var(--sup);border-radius:18px;padding:16px;box-shadow:0 0 0 1px var(--ln);border-left:5px solid var(--marca)}
.conf b{display:block;font-size:15px;margin-bottom:4px}.conf span{font-size:13px;color:var(--tx2)}
'''

corpo = f'''<div class="pag" data-tema="claro" style="background:none">
<h1 class="pg">Arquitetura do sistema novo</h1>
<div class="pgsub">Como as peças se falam, como as pastas ficam, como o status chega em todas as telas e como uma mudança vai para a produção sem susto. Fontes abertas e conferidas no fim.</div>

<h2>1 · O caminho de um lance</h2>
<div class="pgsub">Um leitor por leilão, e não um por pessoa. O custo cresce com o número de lives, não com o número de usuários.</div>
<div class="blc">{mapa}</div>

<h2>2 · Onde discordo de você (e por quê)</h2>
<div class="confronto">
<div class="conf"><b>“Escalável” não é microsserviço</b><span>Shopify e PostHog crescem com um projeto só, dividido em módulos com fronteira. Microsserviço traz rede, deploy e banco para cada pedaço. Para nós, só três processos: API, trabalhador e leitor. Cada um ganha mais cópias quando encher.</span></div>
<div class="conf"><b>A leitura não pode ficar no celular de cada pessoa</b><span>A versão web lê a live capturando a aba do navegador. O Chrome do Android não deixa capturar, e o iPhone só deixa a partir do iOS 27. Para ser mobile first, um leitor central lê e manda para todos.</span></div>
<div class="conf"><b>“Livre de bugs” não existe; errar pouco e ver cedo, sim</b><span>O que dá para garantir: tipos de ponta a ponta, dinheiro calculado num lugar só, transições de estado travadas e erro aparecendo no Sentry antes da reclamação.</span></div>
</div>

<h2>3 · Pastas</h2>
<div class="pgsub">O mesmo jeito de dividir nos dois lados: por assunto do negócio. Dentro do assunto, sempre os mesmos arquivos.</div>
<div class="duas"><div class="arv">{backend}</div><div class="arv">{frontend}</div></div>
<div class="reg4">{''.join(f'<div class="reg"><b>{t}</b><span>{d}</span></div>' for t, d in regras_pastas)}</div>

<h2>4 · Status universal: um estado, todas as telas</h2>
<div class="pgsub">O relatório é do lote; o acesso é da pessoa. Se duas pessoas pedem o lote 117, a IA roda uma vez e as duas veem o mesmo andamento.</div>
<div class="blc">
<div class="estados">{fluxo_estado}</div>
<div class="ramo">{etiqueta('Falhou', 'ruim')}<span>→ o crédito volta sozinho e a tela avisa. Cada mudança grava estado + versão + evento na mesma transação.</span></div>
<div class="ouv"><div><b>Agenda</b>etiqueta no favorito</div><div><b>Ficha</b>cartão da IA trabalhando</div><div><b>Botão</b>“Gerando… 7 de 15”</div><div><b>Computador</b>ficha ao lado, ao vivo</div></div>
</div>
<div class="duas"><div class="arv">{py}</div><div class="arv">{sv}</div></div>

<h2>5 · Do commit à produção</h2>
<div class="passos7">{''.join(f'<div class="pas"><div class="n">{n}</div><b>{t}</b><span>{d}</span></div>' for n, t, d in passos)}</div>

<h2>6 · Como fica com poucos bugs</h2>
<div class="bugs">{''.join(f'<div class="bug"><b>{t}</b><span>{d}</span></div>' for t, d in bugs)}</div>

<h2>7 · O que fica e o que muda do que já existe</h2>
<div class="fm">{''.join(f'<div>{etiqueta("Fica", "ok") if k == "fica" else etiqueta("Muda", "marca")}<span>{t}</span></div>' for k, t in fica_muda)}</div>

<h2>8 · Fontes que abri</h2>
<div class="fontes">{''.join(f'<div class="fonte"><b>{t}</b> · <code>{u}</code><span>{d}</span></div>' for t, u, d in fontes)}</div>
</div>'''

html = (f'<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>Arquitetura</title><style>{CSS}</style></head><body>{corpo}</body></html>')
(AQUI / 'arquitetura.html').write_text(html, encoding='utf-8')
print('arquitetura ok')
