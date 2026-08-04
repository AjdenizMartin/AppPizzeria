param(
    [string]$InstallDir = "C:\Pizzeria\print_agent"
)

$ErrorActionPreference = "Stop"

$SourceDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ConfigPath = Join-Path $InstallDir "config.env"
$ExampleConfigPath = Join-Path $InstallDir "config.example.env"

New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null

Copy-Item -Force (Join-Path $SourceDir "agent.py") (Join-Path $InstallDir "agent.py")
Copy-Item -Force (Join-Path $SourceDir "run_agent.bat") (Join-Path $InstallDir "run_agent.bat")
Copy-Item -Force (Join-Path $SourceDir "install_task.ps1") (Join-Path $InstallDir "install_task.ps1")
Copy-Item -Force (Join-Path $SourceDir "config.example.env") $ExampleConfigPath
Copy-Item -Force (Join-Path $SourceDir "test_ticket.txt") (Join-Path $InstallDir "test_ticket.txt")

if (-not (Test-Path $ConfigPath)) {
    Copy-Item -Force $ExampleConfigPath $ConfigPath
}

Write-Host ""
Write-Host "Agente copiado en: $InstallDir"
Write-Host "Edita este archivo antes de arrancarlo:"
Write-Host "  $ConfigPath"
Write-Host ""
Write-Host "Impresoras disponibles:"
Get-Printer | Select-Object -ExpandProperty Name
Write-Host ""
Write-Host "Despues de editar config.env, prueba con:"
Write-Host "  $InstallDir\run_agent.bat"
