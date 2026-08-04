param(
    [string]$InstallDir = "C:\Pizzeria\print_agent",
    [string]$TaskName = "Pizzeria Print Agent"
)

$ErrorActionPreference = "Stop"

$RunBat = Join-Path $InstallDir "run_agent.bat"
if (-not (Test-Path $RunBat)) {
    throw "No se encontro $RunBat. Ejecuta install.ps1 primero."
}

$Action = New-ScheduledTaskAction -Execute $RunBat -WorkingDirectory $InstallDir
$Trigger = New-ScheduledTaskTrigger -AtLogOn
$Settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit (New-TimeSpan -Days 365) `
    -RestartCount 999 `
    -RestartInterval (New-TimeSpan -Minutes 1)

Register-ScheduledTask `
    -TaskName $TaskName `
    -Action $Action `
    -Trigger $Trigger `
    -Settings $Settings `
    -Description "Agente de impresion de pedidos online de Pizzeria App" `
    -Force | Out-Null

Start-ScheduledTask -TaskName $TaskName

Write-Host "Tarea instalada y arrancada: $TaskName"
Write-Host "Puedes verla en Programador de tareas de Windows."
