# Vigia do USB: plugar o Koda abre a API minimizada; desplugar fecha a API que este vigia abriu.
# Para iniciar o vigia junto com o Windows: .\tools\koda_usb.ps1 -Instalar
# Para desfazer: .\tools\koda_usb.ps1 -Desinstalar
param([switch]$Instalar, [switch]$Desinstalar)

$ErrorActionPreference = "Stop"
$shortcutPath = Join-Path ([Environment]::GetFolderPath("Startup")) "Koda USB.lnk"

if ($Desinstalar) {
    if (Test-Path -LiteralPath $shortcutPath) { Remove-Item -LiteralPath $shortcutPath }
    exit 0
}
if ($Instalar) {
    $shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut($shortcutPath)
    # O conhost sem janela evita um terminal aberto o tempo todo.
    $shortcut.TargetPath = Join-Path $env:SystemRoot "System32\conhost.exe"
    $shortcut.Arguments = "--headless powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`""
    $shortcut.Save()
    exit 0
}

$launcherPath = Join-Path $PSScriptRoot "rocky_launcher.ps1"
# Tolera um mau contato ou o PC voltando da suspensão.
$unplugGraceSeconds = 60
$api = $null
$wasPresent = $false
$lastSeenAt = Get-Date

Register-CimIndicationEvent -ClassName Win32_DeviceChangeEvent -SourceIdentifier KodaUsb
while ($true) {
    # O número de série é o desta ESP32: outro USB, mesmo com o chip igual, não abre a API.
    $present = $null -ne (Get-CimInstance Win32_PnPEntity -Filter "DeviceID = 'USB\\VID_1A86&PID_55D3\\5AE7026587'")
    if ($present) {
        $lastSeenAt = Get-Date
        # Só ao plugar: se a janela for fechada à mão, continua fechada até a próxima vez.
        if (-not $wasPresent) {
            $portInUse = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue
            if (-not $portInUse -and ($null -eq $api -or $api.HasExited)) {
                $api = Start-Process powershell.exe -WindowStyle Minimized -PassThru -ArgumentList (
                    "-NoProfile -ExecutionPolicy Bypass -File `"$launcherPath`" -Auto")
            }
        }
    }
    elseif ($null -ne $api -and ((Get-Date) - $lastSeenAt).TotalSeconds -ge $unplugGraceSeconds) {
        if (-not $api.HasExited) {
            & taskkill.exe /PID $api.Id /T /F | Out-Null
        }
        $api = $null
    }
    $wasPresent = $present

    # Acorda na hora quando um dispositivo muda; o prazo serve para contar a tolerância.
    Wait-Event -SourceIdentifier KodaUsb -Timeout 15 | Out-Null
    Remove-Event -SourceIdentifier KodaUsb -ErrorAction SilentlyContinue
}
