# Sobe o sistema novo no PC: API (porta 8000), fila e tela (porta 5173), uma janela para cada.
#   .\dev.ps1 -Preparar   na primeira vez: instala tudo, cria o banco e a pessoa da equipe
#   .\dev.ps1             nas outras vezes
# Não mexe no painel atual (portas 8765, 8766 e 8767).
param([switch]$Preparar)
$ErrorActionPreference = 'Stop'

# O ambiente do Python fica fora do OneDrive e num caminho curto: o Windows limita caminhos a
# 260 caracteres e a pasta do projeto já é funda.
$env:UV_PROJECT_ENVIRONMENT = Join-Path $env:LOCALAPPDATA 'leiloes\venv-backend'
$back = Join-Path $PSScriptRoot 'backend'
$front = Join-Path $PSScriptRoot 'frontend'

if ($Preparar) {
    Push-Location $back
    try {
        uv sync
        uv run python manage.py migrate
        uv run python manage.py criar_equipe
    } finally { Pop-Location }
    Push-Location $front
    try { npm install } finally { Pop-Location }
}

function Start-Janela([string]$titulo, [string]$pasta, [string]$comando) {
    $script = "`$Host.UI.RawUI.WindowTitle = '$titulo'; " +
        "`$env:UV_PROJECT_ENVIRONMENT = '$env:UV_PROJECT_ENVIRONMENT'; " +
        "Set-Location '$pasta'; $comando"
    Start-Process powershell -ArgumentList '-NoExit', '-Command', $script
}

# 127.0.0.1 e não localhost: no Windows o localhost tenta IPv6 antes e perde 2 s por pedido.
Start-Janela 'Leilões: API' $back 'uv run python manage.py runserver 127.0.0.1:8000'
Start-Janela 'Leilões: fila' $back 'uv run python manage.py db_worker --queue-name * --no-startup-delay'
Start-Janela 'Leilões: tela' $front 'npx vite dev --host 127.0.0.1 --port 5173 --strictPort'

Write-Host ''
Write-Host 'Abra http://127.0.0.1:5173 no navegador.'
Write-Host 'Pessoa de teste: usuário demo, senha demo-local-123 (ou a que estiver em DEMO_SENHA).'
