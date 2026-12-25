# wifi_fix.ps1 : brings back the MediaTek MT7921 Wi-Fi card when it crashes and vanishes (owner 2026-12-26: "make a .bat file which i can run when this wifi goes ... or make it auto run fix").
# Modes: auto (does nothing when the Wi-Fi is up) | install | remove | testwake | status.   -DryRun prints the steps only.
# Order: restart the card, off/on, restart its PCIe port, then the only thing known to work: cut its power = hibernate and wake by a timer. Every result is logged, steps that never help are skipped later.
param([ValidateSet('auto','install','remove','testwake','status')][string]$Mode = 'auto', [switch]$DryRun)
$ErrorActionPreference = 'Continue'
$Hw = 'PCI\VEN_14C3&DEV_7961*'; $Task = 'WiFiFix'; $WakeTask = 'WiFiFix-Wake'
$Dir = Join-Path $env:ProgramFiles 'WiFiFix'; $Data = Join-Path $env:ProgramData 'WiFiFix'; $Log = Join-Path $Data 'log.txt'; $State = Join-Path $Data 'state.json'; $Una = Join-Path $Data 'unattended_before.txt'; $UnaGuid = '7bc4a2f9-d8fc-4469-b07b-33eb785aaca0'
function Say($t) { $l = '{0}  {1}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $t; Write-Host $l; if (-not $DryRun) { try { if (-not (Test-Path $Data)) { New-Item -ItemType Directory -Path $Data -Force | Out-Null }; Add-Content -Path $Log -Value $l -Encoding utf8 -ErrorAction Stop } catch {} } }
function Is-Admin { ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator) }
function Get-Card { Get-PnpDevice -Class Net -ErrorAction SilentlyContinue | Where-Object { $_.InstanceId -like $Hw } | Select-Object -First 1 }
function Test-Up { [bool](Get-NetAdapter -Physical -ErrorAction SilentlyContinue | Where-Object { $_.PnPDeviceID -like $Hw -and $_.Status -eq 'Up' }) }
function Test-Cable { [bool](Get-NetAdapter -Physical -ErrorAction SilentlyContinue | Where-Object { $_.PnPDeviceID -notlike $Hw -and $_.Status -eq 'Up' -and $_.MediaType -eq '802.3' }) }
function Wait-Up([int]$sec) { $end = (Get-Date).AddSeconds($sec); do { if (Test-Up) { return $true }; Start-Sleep -Seconds 2 } while ((Get-Date) -lt $end); return $false }
function Read-State { $s = @{}; try { $j = Get-Content $State -Raw -ErrorAction Stop | ConvertFrom-Json; foreach ($k in 'card','offon','port') { $s["$k.ok"] = [int]$j."$k.ok"; $s["$k.no"] = [int]$j."$k.no" }; $s['cut'] = [string]$j.cut } catch {}; return $s }
function Save-State($s) { if (-not $DryRun) { try { $s | ConvertTo-Json | Set-Content $State -Encoding utf8 } catch {} } }
function Get-Power($guid) { $o = powercfg /qh SCHEME_CURRENT SUB_SLEEP $guid; $v = @($o | Select-String 'Current (AC|DC) Power Setting Index: 0x([0-9a-fA-F]+)' | ForEach-Object { [Convert]::ToInt32($_.Matches[0].Groups[2].Value, 16) }); if ($v.Count -ge 2) { return $v[0..1] } else { return @(0, 0) } }
function Set-Power($guid, $v) { powercfg /setacvalueindex SCHEME_CURRENT SUB_SLEEP $guid $v[0]; powercfg /setdcvalueindex SCHEME_CURRENT SUB_SLEEP $guid $v[1]; powercfg /setactive SCHEME_CURRENT }
function Cut-Power([int]$count) {
    # hibernate = the card loses its power; a timer wakes the PC; open programs stay open
    Say "The PC turns off for about 2 minutes and should wake by itself. If it stays off: press the power button. Nothing is lost."
    if ($DryRun) { Say 'dry run: no hibernation'; return $false }
    while ([Console]::KeyAvailable) { [void][Console]::ReadKey($true) }
    for ($i = $count; $i -gt 0; $i--) { Write-Host ("`r  off in {0,3} s  -  press any key to CANCEL " -f $i) -NoNewline; for ($k = 0; $k -lt 10; $k++) { Start-Sleep -Milliseconds 100; if ([Console]::KeyAvailable) { [void][Console]::ReadKey($true); Write-Host ''; Say 'cancelled by a key press'; return $false } } }
    Write-Host ''
    $rtc = 'bd3b718a-0680-4d9d-8ab2-e1d2b4ac806d'; $r0 = Get-Power $rtc; $u0 = Get-Power $UnaGuid
    try {
        Set-Power $rtc @(1, 1); Set-Power $UnaGuid @(0, 0)                          # let a timer wake the PC, and do not fall asleep again 2 minutes later
        $a = New-ScheduledTaskAction -Execute "$env:SystemRoot\System32\cmd.exe" -Argument '/c exit'
        $t = New-ScheduledTaskTrigger -Once -At (Get-Date).AddSeconds(120)
        $s = New-ScheduledTaskSettingsSet -WakeToRun -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
        Register-ScheduledTask -TaskName $WakeTask -Action $a -Trigger $t -Settings $s -User 'SYSTEM' -RunLevel Highest -Force -ErrorAction Stop | Out-Null
        Say 'hibernating now'; $t0 = Get-Date; shutdown.exe /h; $rc = $LASTEXITCODE
        if ($rc -ne 0) { Say "hibernation refused (code $rc)"; return $false }
        do { Start-Sleep -Seconds 2 } while (((Get-Date) - $t0).TotalSeconds -lt 45)
        Add-Type -Namespace W -Name U -MemberDefinition '[DllImport("user32.dll")] public static extern void mouse_event(int f,int x,int y,int d,int e);' -ErrorAction SilentlyContinue; [W.U]::mouse_event(1, 2, 0, 0, 0); [W.U]::mouse_event(1, -2, 0, 0, 0)
        Say ('awake again after {0:N0} s' -f ((Get-Date) - $t0).TotalSeconds); return (Wait-Up 60)
    } finally { Set-Power $rtc $r0; Unregister-ScheduledTask -TaskName $WakeTask -Confirm:$false -ErrorAction SilentlyContinue; if (-not (Test-Path $Una)) { try { "$($u0[0]) $($u0[1])" | Set-Content $Una } catch {} } }      # the 2-minute sleep stays off, Auto fix OFF puts it back
}
function Run-Fix {
    if (Wait-Up 8) { Say 'Wi-Fi is up, nothing to do'; return }
    if (-not $DryRun -and -not (Is-Admin)) { Say 'needs administrator rights'; return }
    $s = Read-State; $card = Get-Card; if ($card) { Say "Wi-Fi is gone. Card in the list: $($card.Status), present $($card.Present)" } else { Say 'Wi-Fi is gone. Card not in the list' }
    $port = $null; if ($card) { $port = (Get-PnpDeviceProperty -InstanceId $card.InstanceId -KeyName 'DEVPKEY_Device_Parent' -ErrorAction SilentlyContinue).Data }
    $kids = @(); if ($port) { $kids = @((Get-PnpDeviceProperty -InstanceId $port -KeyName 'DEVPKEY_Device_Children' -ErrorAction SilentlyContinue).Data | Where-Object { $_ }) }
    $steps = @(
        @('card', 'restart the card', { pnputil.exe /restart-device "$($card.InstanceId)" | Out-Null; pnputil.exe /scan-devices | Out-Null }, 15),
        @('offon', 'switch the card off and on', { Disable-PnpDevice -InstanceId $card.InstanceId -Confirm:$false -ErrorAction SilentlyContinue; Start-Sleep -Seconds 3; Enable-PnpDevice -InstanceId $card.InstanceId -Confirm:$false -ErrorAction SilentlyContinue }, 15),
        @('port', 'restart the slot of the card', { pnputil.exe /restart-device "$port" | Out-Null; pnputil.exe /scan-devices | Out-Null }, 20))
    foreach ($q in $steps) {
        $k = $q[0]; if (-not $card) { continue }
        if ($k -eq 'port' -and (-not $port -or @($kids | Where-Object { $_ -notlike $Hw }).Count -gt 0)) { Say 'slot: something else hangs on it, left alone'; continue }
        if ([int]$s["$k.no"] -ge 2 -and [int]$s["$k.ok"] -eq 0) { Say "skipped (never helped): $($q[1])"; continue }
        Say "trying: $($q[1])"; if ($DryRun) { continue }
        & $q[2]; if (Wait-Up $q[3]) { $s["$k.ok"] = 1 + [int]$s["$k.ok"]; Save-State $s; Say "FIXED by: $($q[1])"; return }
        $s["$k.no"] = 1 + [int]$s["$k.no"]; Save-State $s
    }
    if (Test-Cable) { Say 'a LAN cable is connected, so the PC is online: no power cut'; return }
    $last = [datetime]::MinValue; if ($s['cut']) { [void][datetime]::TryParse($s['cut'], [ref]$last) }
    if (((Get-Date) - $last).TotalMinutes -lt 15) { Say 'the last power cut was less than 15 minutes ago: stopped, please shut the PC down once by hand'; return }
    $s['cut'] = (Get-Date).ToString('s'); Save-State $s
    if (Cut-Power 45) { Say 'FIXED by: power cut (hibernation)' } elseif (Test-Up) { Say 'FIXED' } else { Say 'NOT fixed. Shut the PC down (not Restart), wait 10 s, start it again' }
}
switch ($Mode) {
    'auto' { Run-Fix; if (-not $DryRun) { Start-Sleep -Seconds 6 } }
    'testwake' { if (-not (Is-Admin)) { Say 'needs administrator rights'; break }; Say 'TEST of the power cut'; if (Cut-Power 10) { Say 'TEST OK: the PC slept, woke and the Wi-Fi is up' } else { Say 'TEST ended without Wi-Fi or was cancelled' }; Read-Host 'Enter closes this window' }
    'install' {
        if (-not (Is-Admin)) { Say 'needs administrator rights'; break }
        New-Item -ItemType Directory -Path $Dir -Force | Out-Null; Copy-Item $PSCommandPath (Join-Path $Dir 'wifi_fix.ps1') -Force       # Program Files: only an administrator can change what the task runs
        $u = [Security.Principal.WindowsIdentity]::GetCurrent().Name; $f = Join-Path $Dir 'wifi_fix.ps1'
        $q = '<QueryList><Query Id="0" Path="System"><Select Path="System">*[System[Provider[@Name="mtkwlex"] and EventID=5002]]</Select><Select Path="System">*[System[Provider[@Name="Microsoft-Windows-NDIS"] and EventID=10317]]</Select></Query></QueryList>'
        $c = Get-CimClass -ClassName MSFT_TaskEventTrigger -Namespace Root/Microsoft/Windows/TaskScheduler; $t = New-CimInstance -CimClass $c -ClientOnly; $t.Enabled = $true; $t.Subscription = $q
        $a = New-ScheduledTaskAction -Execute "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$f`" -Mode auto"
        $p = New-ScheduledTaskPrincipal -UserId $u -LogonType Interactive -RunLevel Highest
        $s = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 30)
        Register-ScheduledTask -TaskName $Task -Action $a -Trigger $t -Principal $p -Settings $s -Description 'Brings the Wi-Fi card back when it crashes' -Force -ErrorAction Stop | Out-Null
        Say "auto fix is ON (task $Task, script $f)"; Read-Host 'Done. Enter closes this window' }
    'remove' { if (-not (Is-Admin)) { Say 'needs administrator rights'; break }; foreach ($n in $Task, $WakeTask) { Unregister-ScheduledTask -TaskName $n -Confirm:$false -ErrorAction SilentlyContinue }; if (Test-Path $Una) { $v = @((Get-Content $Una -TotalCount 1) -split ' ' | ForEach-Object { [int]$_ }); if ($v.Count -eq 2) { Set-Power $UnaGuid $v }; Remove-Item $Una -Force }; Remove-Item (Join-Path $Dir 'wifi_fix.ps1') -Force -ErrorAction SilentlyContinue; Say 'auto fix is OFF'; Read-Host 'Enter closes this window' }
    'status' { $k = Get-ScheduledTask -TaskName $Task -ErrorAction SilentlyContinue; $c = Get-Card; "Wi-Fi up: $(Test-Up)   cable: $(Test-Cable)   card: $($c.Status)   auto fix: $(if ($k) { $k.State } else { 'not installed' })"; if (Test-Path $Log) { Get-Content $Log -Tail 12 } }
}
