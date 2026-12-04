# Liga / desliga o painel dos leilões.
# Uso:  .\painel.ps1 ligar | desligar | status      (ou clique em "Ligar painel.bat" / "Desligar painel.bat")
param([ValidateSet('ligar', 'desligar', 'status')][string]$acao = 'status')

$porta = 8767
$aqui = Split-Path -Parent $MyInvocation.MyCommand.Path
# pasta do painel (na cópia de trabalho, se existir; senão a da raiz)
$pasta = Join-Path $aqui '.claude\worktrees\painel2-refatoracao-40e810\painel'
if (-not (Test-Path (Join-Path $pasta 'server.py'))) { $pasta = Join-Path $aqui 'painel' }
$log = Join-Path $pasta 'painel.log'
$url = "http://localhost:$porta"

function Get-PidDaPorta {
    $c = Get-NetTCPConnection -LocalPort $porta -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($c) { return $c.OwningProcess }
    return $null
}

switch ($acao) {
    'status' {
        $p = Get-PidDaPorta
        if ($p) { Write-Host "Painel LIGADO em $url (processo $p)" -ForegroundColor Green }
        else { Write-Host 'Painel DESLIGADO' -ForegroundColor Yellow }
    }
    'ligar' {
        $p = Get-PidDaPorta
        if ($p) {
            Write-Host "O painel já está ligado em $url" -ForegroundColor Green
            if (-not $env:PAINEL_SEM_NAVEGADOR) { Start-Process $url }
            break
        }
        $py = (Get-Command python -ErrorAction SilentlyContinue).Source
        if (-not $py) { Write-Host 'Python não encontrado no PATH.' -ForegroundColor Red; exit 1 }
        Write-Host "Ligando o painel ($pasta)..."
        # roda escondido e independente desta janela: fechar o terminal ou o navegador não derruba o painel
        Start-Process -FilePath $py -ArgumentList @('server.py', '--porta', $porta) -WorkingDirectory $pasta `
            -WindowStyle Hidden -RedirectStandardOutput $log -RedirectStandardError "$log.erro"
        $ok = $false
        foreach ($i in 1..60) {
            Start-Sleep -Milliseconds 500
            if (Get-PidDaPorta) { $ok = $true; break }
        }
        if ($ok) {
            Write-Host "Painel LIGADO em $url" -ForegroundColor Green
            if (-not $env:PAINEL_SEM_NAVEGADOR) { Start-Process $url }
        } else {
            Write-Host "O painel não respondeu em 30 s. Veja o erro em: $log.erro" -ForegroundColor Red
            if (Test-Path "$log.erro") { Get-Content "$log.erro" -Tail 15 }
            exit 1
        }
    }
    'desligar' {
        $p = Get-PidDaPorta
        if (-not $p) { Write-Host 'O painel já está desligado.' -ForegroundColor Yellow; break }
        # encerra o servidor e o que ele abriu (ffmpeg da leitura da tela, etc.)
        & taskkill /PID $p /T /F | Out-Null
        Start-Sleep -Milliseconds 500
        if (Get-PidDaPorta) { Write-Host 'Não consegui desligar o painel.' -ForegroundColor Red; exit 1 }
        Write-Host 'Painel DESLIGADO' -ForegroundColor Yellow
    }
}
