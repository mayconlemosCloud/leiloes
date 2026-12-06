"""Configuração comum. Tudo que muda entre PC, teste e produção vem de variável de ambiente."""

import os
from pathlib import Path

import dj_database_url

BASE_DIR = Path(__file__).resolve().parent.parent.parent


def env(nome: str, padrao: str = '') -> str:
    return os.environ.get(nome, padrao)


SECRET_KEY = env('DJANGO_SECRET_KEY', 'so-para-o-pc-nunca-em-producao')
DEBUG = False
ALLOWED_HOSTS = [h for h in env('DJANGO_ALLOWED_HOSTS').split(',') if h]

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django_tasks_db',
    'modulos.leiloes',
    'modulos.ao_vivo',
    'modulos.precos',
    'modulos.creditos',
    'modulos.relatorios',
    'modulos.configuracoes',
    'ferramentas',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    # Serve os arquivos do admin (/static) no próprio processo da API: sem pasta compartilhada no servidor.
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'
WSGI_APPLICATION = 'config.wsgi.application'
ASGI_APPLICATION = 'config.asgi.application'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

# PostgreSQL na produção (DATABASE_URL). Sem a variável, um SQLite local para o PC.
DATABASES = {
    'default': dj_database_url.config(
        default=f'sqlite:///{BASE_DIR / "local.sqlite3"}',
        conn_max_age=600,
    )
}
if DATABASES['default']['ENGINE'].endswith('sqlite3'):
    # No PC a API, a fila e o leitor escrevem juntos: WAL + espera em vez de "database is locked".
    DATABASES['default']['OPTIONS'] = {
        'timeout': 20,
        'transaction_mode': 'IMMEDIATE',
        'init_command': 'PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL;',
    }
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

LANGUAGE_CODE = 'pt-br'
TIME_ZONE = 'America/Sao_Paulo'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
# Fotos dos lotes enviadas pela equipe. Saem pela API (/api/leiloes/fotos/<id>), então o Caddy e o
# Vite não precisam de regra nova. No servidor esta pasta é um volume do Docker.
MEDIA_ROOT = Path(env('PASTA_FOTOS', str(BASE_DIR / 'midia')))
STATIC_ROOT = BASE_DIR / 'static'

# Fila oficial do Django 6 (django.tasks). O trabalhador é `manage.py db_worker`.
TASKS = {'default': {'BACKEND': 'django_tasks_db.DatabaseBackend', 'QUEUES': ['default', 'ia']}}

# Adaptadores: os módulos só conhecem as portas; aqui se escolhe quem faz o trabalho.
TEMPO_REAL = env('TEMPO_REAL', 'nucleo.tempo_real.Memoria')
CENTRIFUGO_URL = env('CENTRIFUGO_URL', 'http://127.0.0.1:8001')  # localhost no Windows perde 2 s
CENTRIFUGO_API_KEY = env('CENTRIFUGO_API_KEY')
CENTRIFUGO_HMAC = env('CENTRIFUGO_HMAC')
SITES_LEILOEIROS = env('SITES_LEILOEIROS', 'integracoes.leiloeiros.Sites')
TABELA_FIPE = env('TABELA_FIPE', 'integracoes.fipe.FipeOficial')
BANCO_ANTERIOR = env('BANCO_ANTERIOR', 'integracoes.leiloeiros.painel.BancoDoPainel')
# Análise completa e pesquisa de preço: a IA é escolhida na tela de Configurações (modulos.configuracoes).
# Cada provedor tem o adaptador da análise e o da pesquisa de preço.
IA_PROVEDORES = {
    'claude': {
        'nome': 'Claude Code (assinatura Claude, neste PC)',
        'explicacao': 'O mesmo do painel atual. Usa o Claude já logado no PC; não precisa de chave.',
        'analista': 'integracoes.ia_claude.ClaudeCode',
        'precos': 'integracoes.ia_claude.PesquisaPrecos',
        'conversa': 'integracoes.ia_claude.ConversaClaude',
    },
    'codex': {
        'nome': 'ChatGPT / Codex (assinatura ChatGPT Plus, neste PC)',
        'explicacao': 'Usa o app Codex logado com a sua conta do ChatGPT; gasta o limite do Plus, sem chave.',
        'analista': 'integracoes.ia_openai.Codex',
        'precos': 'integracoes.ia_openai.PesquisaPrecosCodex',
        'conversa': 'integracoes.ia_openai.ConversaCodex',
    },
    'openai': {
        'nome': 'OpenAI com chave (API, paga por uso)',
        'explicacao': 'Cobrado à parte do ChatGPT Plus, no site platform.openai.com.',
        'precisa_chave': True,
        'analista': 'integracoes.ia_openai.OpenAIChave',
        'precos': 'integracoes.ia_openai.PesquisaPrecosChave',
        'conversa': 'integracoes.ia_openai.ConversaChave',
    },
}
# Quantas análises completas rodam ao mesmo tempo (trabalhadores da fila 'ia' que o sistema.ps1 liga).
IA_TRABALHADORES = int(env('IA_TRABALHADORES', '3'))
# Só para testes: fixa um analista/pesquisa e ignora a escolha da tela.
IA_ANALISTA = env('IA_ANALISTA', '')
PESQUISA_PRECOS = env('PESQUISA_PRECOS', '')
IA_CONVERSA = env('IA_CONVERSA', '')
# Chrome do comprador com a ponte do Tampermonkey (ponte/mercado-livre.user.js): o site bloqueia robô, então a
# página é aberta no Chrome dele e o script devolve os anúncios. Vazio = não usa (testes, servidor sem Chrome).
NAVEGADOR_PONTE = env('NAVEGADOR_PONTE', 'integracoes.chrome.ChromeDoPc')
PORTA_API = int(env('PORTA_API', '8000'))
PONTE_ESPERA_S = int(env('PONTE_ESPERA_S', '45'))

# Chave que o processo leitor da live manda em cada leitura.
LEITOR_CHAVE = env('LEITOR_CHAVE', 'leitor-do-pc')

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {'console': {'class': 'logging.StreamHandler'}},
    'root': {'handlers': ['console'], 'level': env('LOG_NIVEL', 'INFO')},
}
