@echo off
cd /d "%~dp0"
echo Criando a tarefa semanal "Pipeline Combustiveis ANP" no Agendador de Tarefas...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$dir = (Get-Location).Path; $acao = New-ScheduledTaskAction -Execute (Join-Path $dir 'executar_pipeline.bat') -WorkingDirectory $dir; $gatilho = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Saturday -At 10:00; $config = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries; Register-ScheduledTask -TaskName 'Pipeline Combustiveis ANP' -Description 'Baixa a serie semanal da ANP e atualiza as camadas Silver e Gold' -Action $acao -Trigger $gatilho -Settings $config -Force -ErrorAction Stop | Out-Null; Write-Host 'OK: tarefa agendada para todo sabado as 10h.'"
if errorlevel 1 (
    echo.
    echo Nao foi possivel criar a tarefa. Feche esta janela, clique com o botao direito
    echo em agendar_pipeline.bat e escolha "Executar como administrador".
)
echo.
pause
