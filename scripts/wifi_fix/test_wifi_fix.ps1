# test_wifi_fix.ps1 : the decisions of wifi_fix.ps1 on every crash seen 26-28 Dec 2026 + real sockets.  No admin, touches no device.  powershell -ExecutionPolicy Bypass -File test_wifi_fix.ps1
. (Join-Path $PSScriptRoot 'wifi_fix.ps1') -Load
$ok = 0; $bad = 0
function Check($name, $cond, $info) { if ($cond) { $script:ok++; Write-Output "  ok    $name  $info" } else { $script:bad++; Write-Output "  FAIL  $name  $info" } }
# --- real sockets, before anything is replaced
$real = Get-Real; $links = @(Get-Links); Check 'real check now: online' ($real -eq 'online') "$real, $($links.Count) connection(s)"
$ip = if ($links.Count) { $links[0].Ip } else { '127.0.0.1' }; $gw = if ($links.Count) { $links[0].Gw } else { '' }
Check 'the router answers by itself' (Test-Gate $ip $gw) ''
$t0 = Get-Date; $save = $Internet; $Internet = @('10.255.255.1:443', '10.255.255.2:443'); $keep = ${function:Get-Links}; ${function:Get-Links} = { @([pscustomobject]@{ Ip = $ip; Gw = '10.255.255.3'; Name = 'adapter Windows calls Up' }) }
Check 'Windows says Up but nothing answers -> dead (28 Dec 19:24)' ((Get-Real) -eq 'dead') ('{0:N0} s' -f ((Get-Date) - $t0).TotalSeconds)
${function:Get-Links} = { @([pscustomobject]@{ Ip = $ip; Gw = $gw; Name = 'router without internet' }) }; Check 'router without internet -> router' ((Get-Real) -eq 'router') ''
${function:Get-Links} = { @() }; Check 'no connection -> dead' ((Get-Real) -eq 'dead') ''
$Internet = $save; ${function:Get-Links} = $keep
$t0 = Get-Date; $script:Stuck = $false; $o = Invoke-Limited 'ping.exe' '-n 60 127.0.0.1' 3; Check 'a step that hangs is stopped' ($script:Stuck -and $null -eq $o) ('{0:N0} s' -f ((Get-Date) - $t0).TotalSeconds)
$script:Stuck = $false; $card = Get-Card; Check 'card read in its own process' ($card -and $card.Present -and -not $script:Stuck) "$($card.Status), slot found $([bool]$card.Port), other devices on the slot $(@($card.Kids | Where-Object { $_ -and $_ -notlike $Hw }).Count)"
Check 'radio on' (-not (Test-RadioOff)) ''; Check 'last crash found in the Windows log' ((Get-CrashAge) -lt 1e9) ('{0:N0} min ago' -f (Get-CrashAge))
$bt = [Environment]::GetFolderPath('Desktop') + '\WiFi Fix\' + $BtFile; Check 'ASUS file: right hash and signature' (Test-BtFile $bt) ''; $tmp = [IO.Path]::GetTempFileName(); Check 'another file is refused' (-not (Test-BtFile $tmp)) ''; Remove-Item $tmp
$wv = Get-DriverVer 'MT7921'; $bv = Get-DriverVer 'MediaTek Bluetooth Adapter'; Check 'driver versions read' ($wv -and $bv) "Wi-Fi $wv, Bluetooth $bv"
# --- the decisions, with a made-up card
function Is-Admin { $true }; function Say($t) { $script:out += $t }; function Save-State($s) {}; function Read-State { $W.state }; function Test-Cable { $W.cable }; function Get-CrashAge { $W.crash }; function Test-RadioOff { $W.off }; function Read-Key($s) { $W.key }
function Show-Box($text, [switch]$Restart) { $script:did += $(if ($Restart) { 'box-restart' } else { 'box' }) }; function Write-Host {}
function Get-Card { if ($W.hangRead) { $script:Stuck = $true; return $null }; [pscustomobject]@{ Id = 'x'; Status = 'OK'; Present = $W.present; Port = 'p'; Kids = @('PCI\VEN_14C3&DEV_7961&x') } }
function Wait-Real($s) { if ($W.alive) { $W.alive } else { 'dead' } }
function Do-Step($k) { $script:did += $k; $r = $W.steps[$k]; if ($r -is [array]) { $r, $W.steps[$k] = $r[0], $r[1] }; if ("$r" -eq 'hang') { $script:Stuck = $true } elseif ($r) { $W.alive = 'online' } }
function Step-Offon($c) { Do-Step 'offon' }; function Step-Port($c) { Do-Step 'port' }; function Cut-Power($n) { Do-Step 'cut'; [bool]$W.alive }
function Play($name, $set, $want, $word, $hand = $false) { $script:W = @{ alive = $null; present = $true; cable = $false; crash = 1; off = $false; key = ''; hangRead = $false; steps = @{}; state = @{} }; foreach ($k in $set.Keys) { $W[$k] = $set[$k] }; $script:did = @(); $script:out = @(); $script:Stuck = $false; Run-Fix $hand; $d = $did -join '>'; Check $name ($d -eq $want -and ($out -join ' ') -match $word) "[$d] $($out[-1])" }
Play 'works: nothing touched' @{ alive = 'online' } '' 'really works'
Play 'router has no internet: card not touched' @{ alive = 'router' } '' 'NO INTERNET'
Play 'by hand, works, F pressed: repairs anyway' @{ alive = 'online'; key = 'f'; steps = @{ offon = $true } } 'offon' 'FIXED' $true
Play '26 Dec 03:44: card listed, slot helps' @{ steps = @{ port = $true } } 'offon>port' 'FIXED by: restart the slot'
Play '28 Dec 15:09: off/on helps' @{ steps = @{ offon = $true } } 'offon' 'FIXED by: switch'
Play '27 Dec 20:59: card gone, power cut helps' @{ present = $false; steps = @{ cut = $true } } 'offon>cut' 'FIXED by: power cut'
Play '28 Dec 01:28: power cut, then off/on helps' @{ present = $false; steps = @{ offon = @($false, $true) } } 'offon>cut>offon' 'FIXED by: switch'
Play '28 Dec 18:22: the slot hangs -> no hibernation, restart box' @{ steps = @{ port = 'hang' } } 'offon>port>box-restart' 'STUCK'
Play 'card cannot even be read -> restart box' @{ hangRead = $true } 'box-restart' 'STUCK'
Play 'nothing helps -> told so' @{ present = $false } 'offon>cut>offon>port>box' 'NOT fixed'
Play 'power cut 5 min ago -> not again' @{ present = $false; state = @{ cut = (Get-Date).AddMinutes(-5).ToString('s') }; steps = @{ port = $true } } 'offon>offon>port' 'FIXED'
Play 'no crash, router off -> no power cut by itself' @{ crash = 500 } 'offon>port' 'Is the router on'
Play 'LAN cable in -> no power cut' @{ cable = $true } 'offon>port' 'no power cut'
Play 'Wi-Fi switched off by hand -> left alone' @{ off = $true } '' 'switched off'
$DryRun = $true; $script:out = @(); Update-Bt (Join-Path ([Environment]::GetFolderPath('Desktop')) 'WiFi Fix'); Check 'Bluetooth update would start' (($out -join ' ') -match '-> 1.3.17.169|already the newest') $out[-1]; $script:out = @(); Update-Bt $env:TEMP; Check 'no file: nothing started' (($out -join ' ') -match 'missing|already') ''
Write-Output "$ok passed, $bad failed"; exit $bad
