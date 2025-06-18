# Script de Instalacao dos Git Aliases PowerShell
param(
    [switch]$Uninstall,
    [switch]$Reinstall
)

$START_MARKER = "# === GIT ALIASES START ==="
$END_MARKER = "# === GIT ALIASES END ==="

$ALIASES_FILE = Join-Path (Split-Path $PSScriptRoot -Parent) "git-aliases.ps1"

function Test-AliasesFile {
    if (-not (Test-Path $ALIASES_FILE)) {
        Write-Host "Erro: Arquivo git-aliases.ps1 nao encontrado!" -ForegroundColor Red
        Write-Host "Esperado em: $ALIASES_FILE" -ForegroundColor Yellow
        return $false
    }
    return $true
}

function Get-PowerShellProfile {
    if (-not (Test-Path $PROFILE)) {
        Write-Host "Criando perfil do PowerShell..." -ForegroundColor Yellow
        New-Item -ItemType File -Path $PROFILE -Force | Out-Null
    }
    return $PROFILE
}

function Remove-GitAliases {
    $profilePath = Get-PowerShellProfile
    $content = Get-Content $profilePath -Raw -ErrorAction SilentlyContinue
    
    if ($content -and $content.Contains($START_MARKER)) {
        Write-Host "Removendo aliases do perfil..." -ForegroundColor Yellow
        $regex = [regex]::new("$([regex]::Escape($START_MARKER)).*?$([regex]::Escape($END_MARKER))", [System.Text.RegularExpressions.RegexOptions]::Singleline)
        $newContent = $regex.Replace($content, "")
        $newContent = $newContent -replace "`r?`n`r?`n`r?`n", "`r`n`r`n"
        Set-Content -Path $profilePath -Value $newContent.Trim()
        Write-Host "Aliases removidos com sucesso!" -ForegroundColor Green
        return $true
    } else {
        Write-Host "Nenhum alias encontrado no perfil." -ForegroundColor Cyan
        return $false
    }
}

function Add-GitAliases {
    if (-not (Test-AliasesFile)) { return }
    
    $profilePath = Get-PowerShellProfile
    $content = Get-Content $profilePath -Raw -ErrorAction SilentlyContinue
    
    if ($content -and $content.Contains($START_MARKER)) {
        Write-Host "Aliases ja estao instalados!" -ForegroundColor Yellow
        Write-Host "Use -Reinstall para reinstalar ou -Uninstall para remover." -ForegroundColor White
        return
    }
    
    Write-Host "Adicionando aliases ao perfil do PowerShell..." -ForegroundColor Cyan
    
    $aliasPath = Resolve-Path $ALIASES_FILE
    $aliasBlock = @"

$START_MARKER
# Git Aliases PowerShell - Carregamento Automatico

if (Test-Path "$($aliasPath.Path)") {
    . "$($aliasPath.Path)"
    Write-Host "Git Aliases carregados!" -ForegroundColor Green
} else {
    Write-Host "Git Aliases nao encontrados em: $($aliasPath.Path)" -ForegroundColor Yellow
}
$END_MARKER
"@

    Add-Content -Path $profilePath -Value $aliasBlock
    Write-Host "Aliases instalados com sucesso!" -ForegroundColor Green
}

function Main {
    Write-Host "Setup Git Aliases PowerShell" -ForegroundColor Magenta
    Write-Host "=============================" -ForegroundColor Magenta
    
    if ($Uninstall) {
        Remove-GitAliases
        Write-Host ""
        Write-Host "Reinicie o PowerShell para aplicar as mudancas." -ForegroundColor Yellow
        return
    }
    
    if ($Reinstall) {
        Write-Host "Reinstalando aliases..." -ForegroundColor Yellow
        Remove-GitAliases | Out-Null
        Add-GitAliases
    } else {
        Add-GitAliases
    }
    
    Write-Host ""
    Write-Host "Informacoes importantes:" -ForegroundColor White
    Write-Host "• Reinicie o PowerShell para usar os aliases" -ForegroundColor Gray
    Write-Host "• Use 'git-aliases' para ver todos os comandos disponiveis" -ForegroundColor Gray
    Write-Host "• Exemplo: gst (git status), gaa (git add --all)" -ForegroundColor Gray
    Write-Host ""
    Write-Host "Proximos passos:" -ForegroundColor Yellow
    Write-Host "1. Feche e reabra o PowerShell" -ForegroundColor White
    Write-Host "2. Digite 'git-aliases' para ver a lista completa" -ForegroundColor White
    Write-Host "3. Teste com: gst (equivale a git status)" -ForegroundColor White
    Write-Host ""
    Write-Host "Opcoes do script:" -ForegroundColor Cyan
    Write-Host ".\setup-git-aliases.ps1 -Uninstall   # Remove os aliases" -ForegroundColor Gray
    Write-Host ".\setup-git-aliases.ps1 -Reinstall   # Reinstala os aliases" -ForegroundColor Gray
}

Main