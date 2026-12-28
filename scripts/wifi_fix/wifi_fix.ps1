# wifi_fix.ps1 : brings back the MediaTek MT7921 Wi-Fi card when it crashes and vanishes (owner 2026-12-26: "make a .bat file which i can run when this wifi goes ... or make it auto run fix").
# Modes: auto (started by Windows when the card crashes) | now (by hand, Fix WiFi.bat) | install | remove | testwake | status.   -DryRun prints the steps only.   -Load only defines the functions (test_wifi_fix.ps1).
# 2026-12-28 (owner: "it kept saying wifi is good even when it's not"): Windows kept "Up" for a card whose driver was stuck. "Good" now means the router or the internet ANSWERED through the Wi-Fi, twice.
# Every step has a time limit. A step that hangs = driver stuck: then no hibernation (that ended in a blue screen, 0x9F mtkwl6ex.sys, 28 Dec 19:34), only a restart helps and he is told so.
param([ValidateSet('auto','now','install','remove','testwake','status')][string]$Mode = 'auto', [switch]$DryRun, [switch]$Load)
$ErrorActionPreference = 'Continue'
$Hw = 'PCI\VEN_14C3&DEV_7961*'; $Task = 'WiFiFix'; $NowTask = 'WiFiFix-Now'; $WakeTask = 'WiFiFix-Wake'
$Dir = Join-Path $env:ProgramFiles 'WiFiFix'; $Data = Join-Path $env:ProgramData 'WiFiFix'; $Log = Join-Path $Data 'log.txt'; $State = Join-Path $Data 'state.json'; $Una = Join-Path $Data 'unattended_before.txt'; $UnaGuid = '7bc4a2f9-d8fc-4469-b07b-33eb785aaca0'
$Internet = @('1.1.1.1:443', '8.8.8.8:443'); $script:Stuck = $false
function Say($t) { $l = '{0}  {1}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $t; Write-Host $l; if (-not $DryRun) { try { if (-not (Test-Path $Data)) { New-Item -ItemType Directory -Path $Data -Force | Out-Null }; Add-Content -Path $Log -Value $l -Encoding utf8 -ErrorAction Stop } catch {} } }
function Is-Admin { ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator) }
# ---- a program with a time limit: returns its text, or $null and Stuck = true when it does not end
function Invoke-Limited([string]$exe, [string]$arg, [int]$sec) {
    $i = New-Object Diagnostics.ProcessStartInfo $exe, $arg; $i.UseShellExecute = $false; $i.CreateNoWindow = $true; $i.RedirectStandardOutput = $true
    try { $p = [Diagnostics.Process]::Start($i) } catch { Say "could not start $exe"; return '' }
    $r = $p.StandardOutput.ReadToEndAsync()
    if (-not $p.WaitForExit($sec * 1000)) { try { $p.Kill() } catch {}; $script:Stuck = $true; return $null }
    if ($r.Wait(2000)) { return $r.Result } else { return '' }
}
function Invoke-Ps([string]$code, [int]$sec) { Invoke-Limited "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe" ('-NoProfile -EncodedCommand ' + [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes('$ProgressPreference="SilentlyContinue";' + $code))) $sec }
# ---- the real check
# every connection of the PC with an address and a router: the card, a USB Wi-Fi stick, a LAN cable
function Get-Links { @([Net.NetworkInformation.NetworkInterface]::GetAllNetworkInterfaces() | Where-Object { $_.NetworkInterfaceType -in 'Wireless80211', 'Ethernet', 'GigabitEthernet' -and $_.OperationalStatus -eq 'Up' -and $_.Description -notmatch 'Virtual|VPN|TAP|Hyper-V|WireGuard|Tailscale' } | ForEach-Object { $q = $_.GetIPProperties(); $ip = $q.UnicastAddresses | Where-Object { $_.Address.AddressFamily -eq 'InterNetwork' -and "$($_.Address)" -notlike '169.254.*' } | Select-Object -First 1; $gw = $q.GatewayAddresses | Where-Object { $_.Address.AddressFamily -eq 'InterNetwork' -and "$($_.Address)" -ne '0.0.0.0' } | Select-Object -First 1; if ($ip -and $gw) { [pscustomobject]@{ Ip = "$($ip.Address)"; Gw = "$($gw.Address)"; Name = $_.Description } } }) }
function Test-Tcp([string]$from, [string]$to, [int]$ms = 2500) {
    $h, $port = $to -split ':'; $c = $null
    try { $c = New-Object Net.Sockets.TcpClient (New-Object Net.IPEndPoint ([Net.IPAddress]::Parse($from)), 0); $t = $c.ConnectAsync($h, [int]$port); return ($t.Wait($ms) -and $c.Connected) } catch { $x = $_.Exception; while ($x) { if ($x -is [Net.Sockets.SocketException]) { return ($x.SocketErrorCode -eq 'ConnectionRefused') }; $x = $x.InnerException }; return $false } finally { if ($c) { $c.Close() } }       # "refused" is an answer too
}
function Test-Gate([string]$from, [string]$gw) { foreach ($p in 80, 53, 443) { if (Test-Tcp $from "${gw}:$p" 1500) { return $true } }; $k = $script:Stuck; $o = Invoke-Limited "$env:SystemRoot\System32\ping.exe" "-n 2 -w 1200 -S $from $gw" 8; $script:Stuck = $k; return [bool]($o -match 'TTL=') }
# online = the internet answered | router = only the router answered | dead = nothing answered, whatever Windows shows
function Get-Real { $L = @(Get-Links); foreach ($l in $L) { foreach ($x in $Internet) { if (Test-Tcp $l.Ip $x) { return 'online' } } }; foreach ($l in $L) { if (Test-Gate $l.Ip $l.Gw) { return 'router' } }; return 'dead' }
function Wait-Real([int]$sec) { $end = (Get-Date).AddSeconds($sec); $good = 0; do { $r = Get-Real; if ($r -eq 'dead') { $good = 0 } else { $good++; if ($good -ge 2) { return $r } }; Start-Sleep -Seconds 4 } while ((Get-Date) -lt $end); return 'dead' }      # two good answers 4 s apart: on 28 Dec the card crashed again 17 s after it came back
function Test-Online([int]$sec) { (Wait-Real $sec) -ne 'dead' }
# ---- the card
function Get-Card {
    $o = Invoke-Ps "`$c=Get-PnpDevice -Class Net -EA SilentlyContinue|?{`$_.InstanceId -like '$Hw'}|select -First 1; if(`$c){`$p=(Get-PnpDeviceProperty -InstanceId `$c.InstanceId -KeyName DEVPKEY_Device_Parent -EA SilentlyContinue).Data; `$k=if(`$p){(Get-PnpDeviceProperty -InstanceId `$p -KeyName DEVPKEY_Device_Children -EA SilentlyContinue).Data}; [pscustomobject]@{Id=`$c.InstanceId;Status=[string]`$c.Status;Present=[bool]`$c.Present;Port=`$p;Kids=@(`$k)}|ConvertTo-Json -Compress}" 40
    if ($o) { try { return ($o | ConvertFrom-Json) } catch {} }; return $null
}
function Test-RadioOff { [bool]((Invoke-Limited "$env:SystemRoot\System32\netsh.exe" 'wlan show interfaces' 10) -match 'Software Off|Hardware Off') }
function Get-CrashAge { $e = Get-WinEvent -FilterHashtable @{ LogName = 'System'; ProviderName = 'mtkwlex'; Id = 5002 } -MaxEvents 1 -ErrorAction SilentlyContinue; if ($e) { ((Get-Date) - $e.TimeCreated).TotalMinutes } else { 1e9 } }
function Step-Offon($c) { [void](Invoke-Ps "Disable-PnpDevice -InstanceId '$($c.Id)' -Confirm:`$false -EA SilentlyContinue; sleep 3; Enable-PnpDevice -InstanceId '$($c.Id)' -Confirm:`$false -EA SilentlyContinue" 45) }
function Step-Port($c) { [void](Invoke-Limited 'pnputil.exe' "/restart-device `"$($c.Port)`"" 45); if (-not $script:Stuck) { [void](Invoke-Limited 'pnputil.exe' '/scan-devices' 30) } }
function Test-Cable { [bool](Get-NetAdapter -Physical -ErrorAction SilentlyContinue | Where-Object { $_.PnPDeviceID -notlike $Hw -and $_.Status -eq 'Up' }) }      # a LAN cable or another Wi-Fi stick
function Read-State { $s = @{}; try { $j = Get-Content $State -Raw -ErrorAction Stop | ConvertFrom-Json; foreach ($k in 'offon','port','hang') { $s["$k.ok"] = [int]$j."$k.ok"; $s["$k.no"] = [int]$j."$k.no" }; $s['cut'] = [string]$j.cut } catch {}; return $s }
function Save-State($s) { if (-not $DryRun) { try { $s | ConvertTo-Json | Set-Content $State -Encoding utf8 } catch {} } }
function Show-Box([string]$text, [switch]$Restart) {      # its own process, so the message stays when this script ends
    $q = $text -replace "'", "''"; $b = if ($Restart) { "if(`$r -eq 'OK'){shutdown.exe /r /t 0}" } else { '' }; $btn = if ($Restart) { 'OKCancel' } else { 'OK' }
    $code = "Add-Type -AssemblyName System.Windows.Forms; `$f=New-Object Windows.Forms.Form -Property @{TopMost=`$true}; `$r=[Windows.Forms.MessageBox]::Show(`$f,'$q','Wi-Fi fix','$btn','Warning'); $b"
    Start-Process powershell -WindowStyle Hidden -ArgumentList ('-NoProfile -EncodedCommand ' + [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($code)))
}
function Get-Power($guid) { $o = powercfg /qh SCHEME_CURRENT SUB_SLEEP $guid; $v = @($o | Select-String 'Current (AC|DC) Power Setting Index: 0x([0-9a-fA-F]+)' | ForEach-Object { [Convert]::ToInt32($_.Matches[0].Groups[2].Value, 16) }); if ($v.Count -ge 2) { return $v[0..1] } else { return @(0, 0) } }
function Set-Power($guid, $v) { powercfg /setacvalueindex SCHEME_CURRENT SUB_SLEEP $guid $v[0]; powercfg /setdcvalueindex SCHEME_CURRENT SUB_SLEEP $guid $v[1]; powercfg /setactive SCHEME_CURRENT }
function Cut-Power([int]$count) {
    # hibernate = the card loses its power; a timer wakes the PC; open programs stay open
    Say "The PC turns off for about 2 minutes and should wake by itself. If it stays off: press the power button. Nothing is lost."
    if ($DryRun) { Say 'dry run: no hibernation'; return $false }
    while ([Console]::KeyAvailable) { [void][Console]::ReadKey($true) }
    for ($i = $count; $i -gt 0; $i--) { Write-Host ("`r  off in {0,3} s  -  press any key to CANCEL " -f $i) -NoNewline; for ($k = 0; $k -lt 10; $k++) { Start-Sleep -Milliseconds 100; if ([Console]::KeyAvailable) { [void][Console]::ReadKey($true); Write-Host ''; Say 'cancelled by a key press'; $script:Cancelled = $true; return $false } } }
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
        Say ('awake again after {0:N0} s' -f ((Get-Date) - $t0).TotalSeconds); return (Test-Online 60)
    } finally { Set-Power $rtc $r0; Unregister-ScheduledTask -TaskName $WakeTask -Confirm:$false -ErrorAction SilentlyContinue; if (-not (Test-Path $Una)) { try { "$($u0[0]) $($u0[1])" | Set-Content $Una } catch {} } }      # the 2-minute sleep stays off, Auto fix OFF puts it back
}
function End-Stuck($s) {
    $s['hang.no'] = 1 + [int]$s['hang.no']; Save-State $s
    Say 'STUCK: the Wi-Fi driver does not answer any more. Only a restart of the PC helps (no hibernation now, it would freeze the PC).'
    if (-not $DryRun) { Show-Box "The Wi-Fi driver is stuck. Only a RESTART of the PC brings the Wi-Fi back.`n`nSave your work first, then press OK to restart now. Cancel = later.`n`nIf the screen stays black for more than 2 minutes: hold the power button for 10 seconds, then switch on. The printers go on printing." -Restart }
}
function Read-Key([int]$sec) { for ($i = 0; $i -lt $sec * 10; $i++) { if ([Console]::KeyAvailable) { return [Console]::ReadKey($true).KeyChar }; Start-Sleep -Milliseconds 100 }; return '' }
function Run-Fix([bool]$byHand) {
    $r = Wait-Real 14; $script:Stuck = $false
    if ($r -ne 'dead') {
        if ($r -eq 'online') { Say 'Wi-Fi really works: the internet answered twice.' } else { Say 'The PC reaches the router, but the router has NO INTERNET. Not the PC: restart the router.' }
        if (-not $byHand) { return }
        Write-Host '  Still not working for you? Press F within 20 s to repair the card anyway.'; if ("$(Read-Key 20)" -notmatch '[fF]') { return }; Say 'repair asked by hand'
    }
    if (-not $DryRun -and -not (Is-Admin)) { Say 'needs administrator rights'; return }
    if (Test-RadioOff) { Say 'Wi-Fi is switched off in Windows (flight mode or the Wi-Fi button). Switch it on.'; return }
    $script:Stuck = $false; $s = Read-State; $c = Get-Card
    if ($script:Stuck) { End-Stuck $s; return }
    $gone = -not $c -or -not $c.Present; $crash = Get-CrashAge
    Say ("Wi-Fi does NOT work (nothing answered). Card: {0}, present {1}, last crash {2}" -f $c.Status, [bool]$c.Present, $(if ($crash -lt 1440) { '{0:N0} min ago' -f $crash } else { 'more than a day ago' }))
    # What the log of 26-28 Dec showed: card still in the list -> off/on or the slot repaired it 4 times of 4. Card gone from the list -> slot 1 of 4 and once it hung: so the power cut comes first there.
    $portOk = $c -and $c.Port -and @($c.Kids | Where-Object { $_ -and $_ -notlike $Hw }).Count -eq 0
    $plan = if ($gone) { 'offon', 'cut', 'offon', 'port' } else { 'offon', 'port', 'cut', 'offon' }
    $name = @{ offon = 'switch the card off and on'; port = 'restart the slot of the card' }; $script:Cancelled = $false
    foreach ($k in $plan) {
        if ($k -eq 'cut') {
            if (Test-Cable) { Say 'a LAN cable or another Wi-Fi stick is connected, so the PC is online: no power cut'; return }
            if ($crash -gt 60 -and -not $byHand) { Say 'the card did not crash in the last hour: no power cut. Is the router on?'; return }
            $last = [datetime]::MinValue; if ($s['cut']) { [void][datetime]::TryParse($s['cut'], [ref]$last) }
            if (((Get-Date) - $last).TotalMinutes -lt 15) { Say 'the last power cut was less than 15 minutes ago: not again'; continue }
            $s['cut'] = (Get-Date).ToString('s'); Save-State $s
            if (Cut-Power 45) { Say 'FIXED by: power cut (hibernation)'; return }; if ($script:Cancelled) { return }
            $c = Get-Card; if ($script:Stuck) { End-Stuck $s; return }; continue
        }
        if (-not $c -or ($k -eq 'port' -and -not $portOk)) { continue }
        Say "trying: $($name[$k])"; if ($DryRun) { continue }
        if ($k -eq 'offon') { Step-Offon $c } else { Step-Port $c }
        if ($script:Stuck) { if (Test-Online 12) { Say "FIXED by: $($name[$k]) (slowly)"; return }; End-Stuck $s; return }
        if (Test-Online 25) { $s["$k.ok"] = 1 + [int]$s["$k.ok"]; Save-State $s; Say "FIXED by: $($name[$k])"; return }
        $s["$k.no"] = 1 + [int]$s["$k.no"]; Save-State $s
    }
    Say 'NOT fixed. Shut the PC down (not Restart), wait 10 s, start it again.'; if (-not $DryRun) { Show-Box "The Wi-Fi is still not working. Shut the PC down (not Restart), wait 10 seconds and start it again.`n`nIs the router on? The printers go on printing." }
}
function Install-Fix {
        New-Item -ItemType Directory -Path $Dir -Force | Out-Null; Copy-Item $PSCommandPath (Join-Path $Dir 'wifi_fix.ps1') -Force       # Program Files: only an administrator can change what the task runs
        $u = [Security.Principal.WindowsIdentity]::GetCurrent().Name; $f = Join-Path $Dir 'wifi_fix.ps1'
        $q = '<QueryList><Query Id="0" Path="System"><Select Path="System">*[System[Provider[@Name="mtkwlex"] and EventID=5002]]</Select><Select Path="System">*[System[Provider[@Name="Microsoft-Windows-NDIS"] and EventID=10317]]</Select></Query></QueryList>'
        $cl = Get-CimClass -ClassName MSFT_TaskEventTrigger -Namespace Root/Microsoft/Windows/TaskScheduler; $t = New-CimInstance -CimClass $cl -ClientOnly; $t.Enabled = $true; $t.Subscription = $q
        $p = New-ScheduledTaskPrincipal -UserId $u -LogonType Interactive -RunLevel Highest
        $s = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 30)
        $act = { param($m) New-ScheduledTaskAction -Execute "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$f`" -Mode $m" }
        Register-ScheduledTask -TaskName $Task -Action (& $act 'auto') -Trigger $t -Principal $p -Settings $s -Description 'Brings the Wi-Fi card back when it crashes' -Force -ErrorAction Stop | Out-Null
        Register-ScheduledTask -TaskName $NowTask -Action (& $act 'now') -Principal $p -Settings $s -Description 'Fix WiFi.bat: the same by hand' -Force -ErrorAction Stop | Out-Null
        Say "auto fix is ON, version 2026-12-28b (tasks $Task + $NowTask, script $f)"
}
# the card's Bluetooth half: newest driver of ASUS for FX506HCB (22 Jun 2026), the file lies next to this script; only the exact file ASUS publishes is started. The Wi-Fi half has nothing newer than 3.0.1.1338 (ASUS, Microsoft catalogue and Windows Update, 28 Dec 2026).
$BtFile = 'BT-driver-ASUS-1.3.17.169.exe'; $BtSha = '1A06CDACF8F350723AA9923530CC0268B59400E5CFE11ED8E8B5BEF9E144FF87'; $BtVer = [version]'1.3.17.169'
function Get-DriverVer([string]$like) { $d = Get-CimInstance Win32_PnPSignedDriver -Filter "DeviceName like '%$like%'" -ErrorAction SilentlyContinue | Select-Object -First 1; if ($d) { [version]$d.DriverVersion } }
function Test-BtFile([string]$f) { (Test-Path $f) -and (Get-FileHash $f -Algorithm SHA256).Hash -eq $BtSha -and (Get-AuthenticodeSignature $f).Status -eq 'Valid' }
function Update-Bt([string]$folder) {
    $v = Get-DriverVer 'MediaTek Bluetooth Adapter'; if (-not $v) { Say 'Bluetooth half of the card not found: driver left alone'; return }
    if ($v -ge $BtVer) { Say "Bluetooth driver is already the newest ($v)"; return }
    $f = Join-Path $folder $BtFile; if (-not (Test-BtFile $f)) { Say 'Bluetooth driver file is missing or not the one from ASUS: nothing started'; return }
    Say "Bluetooth driver $v -> ${BtVer}: the ASUS window opens, follow it. If it asks for a restart you can choose later."; if ($DryRun) { return }
    $p = Start-Process -FilePath $f -PassThru; if (-not $p.WaitForExit(600000)) { Say 'the ASUS window is still open, go on there'; return }
    Say "Bluetooth driver now: $(Get-DriverVer 'MediaTek Bluetooth Adapter')"
}
if ($Load) { return }
switch ($Mode) {
    'auto' { Run-Fix $false; if (-not $DryRun) { Start-Sleep -Seconds 6 } }
    'now' { Run-Fix $true; if (-not $DryRun) { Write-Host ''; Write-Host '  This window closes in 20 s.'; [void](Read-Key 20) } }
    'testwake' { if (-not (Is-Admin)) { Say 'needs administrator rights'; break }; if ((Wait-Real 14) -eq 'dead') { Say 'The Wi-Fi does not work now: use Fix WiFi.bat, not the test.'; Read-Host 'Enter closes this window'; break }; Say 'TEST of the power cut'; if (Cut-Power 10) { Say 'TEST OK: the PC slept, woke and the Wi-Fi works' } else { Say 'TEST ended without Wi-Fi or was cancelled' }; Read-Host 'Enter closes this window' }
    'install' { if (-not (Is-Admin)) { Say 'needs administrator rights'; break }; Install-Fix; Update-Bt $PSScriptRoot; Say "Wi-Fi driver: $(Get-DriverVer 'MT7921'), the newest there is for this laptop"; Say "check now: $(Wait-Real 20)"; Read-Host 'Done. Enter closes this window' }
    'remove' { if (-not (Is-Admin)) { Say 'needs administrator rights'; break }; foreach ($n in $Task, $NowTask, $WakeTask) { Unregister-ScheduledTask -TaskName $n -Confirm:$false -ErrorAction SilentlyContinue }; if (Test-Path $Una) { $v = @((Get-Content $Una -TotalCount 1) -split ' ' | ForEach-Object { [int]$_ }); if ($v.Count -eq 2) { Set-Power $UnaGuid $v }; Remove-Item $Una -Force }; Remove-Item (Join-Path $Dir 'wifi_fix.ps1') -Force -ErrorAction SilentlyContinue; Say 'auto fix is OFF'; Read-Host 'Enter closes this window' }
    'status' { $k = Get-ScheduledTask -TaskName $Task -ErrorAction SilentlyContinue; $c = Get-Card; "real check: $(Wait-Real 14)   cable or stick: $(Test-Cable)   card: $($c.Status), present $($c.Present)   auto fix: $(if ($k) { $k.State } else { 'not installed' })"; if (Test-Path $Log) { Get-Content $Log -Tail 12 } }
}
