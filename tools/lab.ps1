# Atalhos do laboratório de combate (docs/LAB_COMBATE.md). Chamado por tools\lab.cmd, que funciona de qualquer
# pasta depois que tools\ está no PATH do usuário.
param([string]$Comando = "ajuda", [Parameter(ValueFromRemainingArguments = $true)][string[]]$Resto)

$Raiz = Split-Path -Parent $PSScriptRoot
$Art = Join-Path $Raiz "art"
$Lab = Join-Path $Art "forge\out\lab"

function Get-LabRconReady {
    try {
        $c = New-Object System.Net.Sockets.TcpClient
        $c.Connect("127.0.0.1", 25598)
        $c.Close()
        return $true
    } catch { return $false }
}

function Start-LabServer {
    if (Get-LabRconReady) {
        Write-Host "o servidor de laboratório já está ligado"
        return
    }
    Write-Host "ligando o servidor de laboratório numa janela nova (Ctrl+C nela desliga)..."
    Start-Process cmd -ArgumentList "/k", "title Old Stories - servidor de laboratorio && cd /d `"$Art`" && python -m forge lab servidor" | Out-Null
}

function Wait-LabServer {
    Write-Host -NoNewline "esperando o servidor"
    for ($i = 0; $i -lt 300; $i++) {
        if (Get-LabRconReady) { Write-Host " pronto."; return $true }
        Start-Sleep -Seconds 2
        Write-Host -NoNewline "."
    }
    Write-Host " não ligou (veja a janela do servidor)."
    return $false
}

function Start-LabGame {
    Write-Host "abrindo o jogo numa janela nova; ele entra sozinho no laboratório (127.0.0.1:25599)..."
    Start-Process cmd -ArgumentList "/k", "title Old Stories - jogo (assistir) && cd /d `"$Raiz`" && gradlew.bat runLabWatch" | Out-Null
}

function Open-LabPage([string]$Lote) {
    if (-not $Lote) { $Lote = "f3" }
    $p = Join-Path $Lab "arena\$Lote\index.html"
    if (-not (Test-Path $p)) {
        Write-Host "não achei $p (rode: lab lote $Lote ... ou lab relatorio $Lote)"
        return
    }
    Start-Process $p | Out-Null
    Write-Host "página aberta: $p"
}

function Invoke-LabPython([string[]]$Args2) {
    Push-Location $Art
    try { & python -m forge lab @Args2 } finally { Pop-Location }
}

switch ($Comando) {
    "tudo" {
        Start-LabServer
        if (Wait-LabServer) { Start-LabGame }
        Open-LabPage ($Resto | Select-Object -First 1)
        Write-Host ""
        Write-Host "No jogo: /lab rever f3 <luta>  |  /lab luta <mob> [arena] [bot] [semente]  |  /lab assistir  |  /tick rate 10"
    }
    "servidor" { Start-LabServer }
    "jogo" { Start-LabGame }
    "pagina" { Open-LabPage ($Resto | Select-Object -First 1) }
    "conta" {
        $p = Join-Path $Lab "conta\index.html"
        if (Test-Path $p) { Start-Process $p | Out-Null } else { Invoke-LabPython @("conta", "--abrir") }
    }
    "lote" { Invoke-LabPython (@("arena") + $Resto + @("--abrir")) }
    "relatorio" {
        $l = $Resto | Select-Object -First 1
        if (-not $l) { $l = "f3" }
        Invoke-LabPython @("arena", "--lote", $l, "--so-relatorio", "--abrir")
    }
    "determinismo" { Invoke-LabPython (@("determinismo") + $Resto) }
    "parar" {
        if (-not (Get-LabRconReady)) { Write-Host "o servidor de laboratório não está ligado"; break }
        Push-Location $Art
        try { & python -c "from forge.lab import servidor as S; r=S.Rcon(porta=S.PORTA_RCON, senha=S.SENHA); print(r.comando('stop') or 'parando')" }
        finally { Pop-Location }
    }
    default {
        Write-Host @"
lab - atalhos do laboratório de combate

  lab tudo [lote]        liga o servidor, abre o jogo já entrando nele e abre a página do lote (padrão f3)
  lab servidor           só o servidor de laboratório (janela nova; Ctrl+C nela desliga)
  lab jogo               só o jogo, entrando direto no servidor de laboratório
  lab pagina [lote]      abre a página da arena com o replay visto de cima (não precisa de jogo nem servidor)
  lab conta              abre a página da conta (F1)
  lab lote <mob ...> [--arenas a,b] [--bots inerte,parado] [--sementes 5] [--lote nome]
                         roda um lote novo (liga e desliga o servidor sozinho) e abre a página
  lab relatorio [lote]   refaz a página de um lote já rodado
  lab determinismo [mob] confere replay e paralelo idênticos
  lab parar              desliga o servidor de laboratório

No jogo (espectador, relógio normal):
  /lab rever f3 <luta>   a luta gravada de novo, igual (o id está na página, ao lado de cada defeito)
  /lab luta <mob> [arena] [bot] [semente]     bots: inerte, parado, fujao, andarilho
  /lab assistir          vai até a luta que está rodando
  /tick rate 10          câmera lenta (20 = normal)
"@
    }
}
