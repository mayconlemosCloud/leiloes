# Liga / desliga o SISTEMA NOVO (branch sistema-novo) no PC: API (porta 8000), fila e tela (porta 5173).
# Uso:  .\sistema.ps1 ligar | desligar | status    (ou clique em "Ligar sistema novo.bat" / "Desligar sistema novo.bat")
# Roda escondido: fechar o terminal ou o navegador não desliga. Os registros ficam em logs\.
# Tela e API se atualizam sozinhas quando o código muda. As filas NÃO (cortariam uma análise da IA no meio):
# mudança na análise ou nas filas só vale ao desligar e ligar.
# NUNCA mexe no painel atual (portas 8765, 8766 e 8767).
param([ValidateSet('ligar', 'desligar', 'status')][string]$acao = 'status')

$aqui = Split-Path -Parent $MyInvocation.MyCommand.Path
$back = Join-Path $aqui 'backend'
$front = Join-Path $aqui 'frontend'
$logs = Join-Path $aqui 'logs'
# o ambiente do Python fica fora do OneDrive (caminho curto); é só deste sistema
$env:UV_PROJECT_ENVIRONMENT = Join-Path $env:LOCALAPPDATA 'leiloes\venv-backend'
$py = Join-Path $env:UV_PROJECT_ENVIRONMENT 'Scripts\python.exe'
$portaApi = 8000
$portaTela = 5173
$url = "http://127.0.0.1:$portaTela"

function Get-PidDaPorta([int]$porta) {
    $c = Get-NetTCPConnection -LocalPort $porta -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($c) { return $c.OwningProcess }
    return $null
}

function Get-Fila {
    # o trabalhador da fila: o python deste sistema rodando "manage.py db_worker"
    Get-CimInstance Win32_Process -Filter "Name='python.exe'" -ErrorAction SilentlyContinue |
        Where-Object { $_.CommandLine -match 'manage\.py\s+db_worker' -and ($_.ExecutablePath -eq $py -or $_.CommandLine -match 'venv-backend') }
}

function Show-Status {
    $api = Get-PidDaPorta $portaApi; $tela = Get-PidDaPorta $portaTela; $fila = @(Get-Fila)
    $linha = { param($nome, $ok, $extra) if ($ok) { Write-Host "  $nome LIGADO $extra" -ForegroundColor Green } else { Write-Host "  $nome DESLIGADO" -ForegroundColor Yellow } }
    Write-Host 'Sistema novo:'
    & $linha 'API ' $api "(porta $portaApi)"
    $ia = @($fila | Where-Object { $_.ExecutablePath -eq $py -and $_.CommandLine -match 'queue-name\s+ia' }).Count
    & $linha 'Fila comum' (@($fila | Where-Object { $_.CommandLine -notmatch 'queue-name\s+ia' }).Count -gt 0) ''
    & $linha 'Fila da IA' ($ia -gt 0) "($ia para análise completa)"
    & $linha 'Tela' $tela "($url)"
}

function Start-Escondido([string]$nome, [string]$exe, [string[]]$argumentos, [string]$pasta) {
    Start-Process -FilePath $exe -ArgumentList $argumentos -WorkingDirectory $pasta -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $logs "$nome.log") -RedirectStandardError (Join-Path $logs "$nome.erro.log") | Out-Null
}

function Wait-Porta([int]$porta, [int]$segundos) {
    foreach ($i in 1..($segundos * 2)) {
        Start-Sleep -Milliseconds 500
        if (Get-PidDaPorta $porta) { return $true }
    }
    return $false
}

switch ($acao) {
    'status' { Show-Status }
    'ligar' {
        if (-not (Test-Path $py)) {
            Write-Host 'O Python do sistema ainda não foi instalado. Rode uma vez:  .\dev.ps1 -Preparar' -ForegroundColor Red; exit 1
        }
        New-Item -ItemType Directory -Force $logs | Out-Null
        Write-Host 'Ligando o sistema novo...'
        # banco sempre em dia com o código desta branch (não apaga nada)
        & $py (Join-Path $back 'manage.py') migrate --no-input *> (Join-Path $logs 'migracao.log')
        if ($LASTEXITCODE -ne 0) { Write-Host 'A atualização do banco falhou. Veja logs\migracao.log' -ForegroundColor Red; Get-Content (Join-Path $logs 'migracao.log') -Tail 10; exit 1 }

        if (-not (Get-PidDaPorta $portaApi)) {
            # 127.0.0.1 e não localhost: no Windows o localhost tenta IPv6 antes e perde 2 s por pedido
            # recarrega sozinha quando o código muda (1 a 2 s). Cuidado de quem mexe: migração ANTES do código
            # que usa a coluna nova (06/12 o placar travou por isso). O leitor da live espera a API voltar.
            Start-Escondido 'api' $py @('manage.py', 'runserver', "127.0.0.1:$portaApi") $back
        }
        $filas = @(Get-Fila)
        if (-not ($filas | Where-Object { $_.CommandLine -notmatch 'queue-name\s+ia' })) {
            # fila comum (análise grátis, importação, fotos): também sem recarregar sozinha
            Start-Escondido 'fila' $py @('manage.py', 'db_worker', '--queue-name', 'default', '--interval', '0.5', '--no-startup-delay', '--no-reload') $back
            # fila da IA, separada: a análise completa começa na hora e não espera a análise grátis.
            # 3 trabalhadores = até 3 análises completas ao mesmo tempo. Sem recarregar: mexer no código
            # não derruba uma análise no meio (para pegar código novo: desligar e ligar).
        }
        # Conta só os processos iniciados pelo venv. O Python filho no Windows repete os argumentos.
        $ativas = @($filas | Where-Object { $_.ExecutablePath -eq $py -and $_.CommandLine -match 'queue-name\s+ia' }).Count
        if ($ativas -lt 3) {
            foreach ($n in ($ativas + 1)..3) {
                Start-Escondido "ia$n" $py @('manage.py', 'db_worker', '--queue-name', 'ia', '--interval', '0.5', '--no-startup-delay', '--no-reload') $back
            }
        }
        if (-not (Get-PidDaPorta $portaTela)) {
            $npx = (Get-Command npx.cmd -ErrorAction SilentlyContinue).Source
            if (-not $npx) { Write-Host 'Node (npx) não encontrado no PATH.' -ForegroundColor Red; exit 1 }
            # modo dev: mudança na tela aparece na hora, sem recarregar a página. Pasta só do sistema: os
            # testes (que compilam a tela) não mexem na tela aberta.
            $env:SAIDA_TELA = '.svelte-kit-sistema'
            Start-Escondido 'tela' $npx @('vite', 'dev', '--host', '127.0.0.1', '--port', $portaTela, '--strictPort') $front
        }
        $okApi = Wait-Porta $portaApi 60
        $okTela = Wait-Porta $portaTela 60
        Show-Status
        if ($okApi -and $okTela) {
            Write-Host "Abra $url  (fechar o navegador NÃO desliga)" -ForegroundColor Green
            if (-not $env:SISTEMA_SEM_NAVEGADOR) { Start-Process $url }
        } else {
            Write-Host 'Algo não ligou. Veja os erros em logs\ (api.erro.log, tela.erro.log):' -ForegroundColor Red
            foreach ($n in 'api', 'tela', 'fila') { $f = Join-Path $logs "$n.erro.log"; if (Test-Path $f) { Write-Host "--- $n"; Get-Content $f -Tail 8 } }
            exit 1
        }
    }
    'desligar' {
        # a API com recarga automática são 2 processos (o vigia e o que atende): fecha o vigia primeiro,
        # senão ele sobe outro
        Get-CimInstance Win32_Process -Filter "Name='python.exe'" -ErrorAction SilentlyContinue |
            Where-Object { $_.CommandLine -match "manage\.py\s+runserver\s+127\.0\.0\.1:$portaApi" -and $_.CommandLine -notmatch 'noreload' } |
            ForEach-Object { & taskkill /PID $_.ProcessId /T /F 2>$null | Out-Null }
        foreach ($porta in $portaApi, $portaTela) {
            $p = Get-PidDaPorta $porta
            if ($p) { & taskkill /PID $p /T /F | Out-Null }
        }
        foreach ($f in @(Get-Fila)) {
            # o uv.exe que às vezes fica na frente do python também sai
            if ($f.ParentProcessId) { Get-CimInstance Win32_Process -Filter "ProcessId=$($f.ParentProcessId) AND Name='uv.exe'" | ForEach-Object { & taskkill /PID $_.ProcessId /T /F | Out-Null } }
            & taskkill /PID $f.ProcessId /T /F 2>$null | Out-Null
        }
        # janelas abertas pelo dev.ps1 (título "Leilões: ...") ficam vazias: fecha também
        Get-Process powershell -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowTitle -like 'Leilões:*' } | Stop-Process -Force
        Start-Sleep -Milliseconds 800
        Show-Status
    }
}
