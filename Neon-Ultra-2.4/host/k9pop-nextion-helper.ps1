# K9POP Nextion Helper — Windows (PowerShell) version
#
# Installs the helper files of the Neon-Ultra Nextion theme on a WPSD or Pi-Star hotspot.
# Put this file in the folder that holds the theme's helper files (*-install.sh and the
# files beside it) and run it on your Windows computer (Windows 10/11, built-in OpenSSH):
#
#   powershell -ExecutionPolicy Bypass -File .\k9pop-nextion-helper.ps1
#   powershell -ExecutionPolicy Bypass -File .\k9pop-nextion-helper.ps1 192.168.0.50
#
# The script finds out by itself whether the hotspot runs WPSD or Pi-Star and installs the
# right way.  It changes nothing on your computer.  The login is the one you use for SSH
# on the hotspot: pi-star / raspberry unless you changed it.
# Windows OpenSSH cannot reuse one login: it asks for the password for every connection, up
# to seven times.  On WPSD sudo may ask for it as well.
#
# Environment: $env:K9POP_USER = another SSH login name than pi-star.

$ErrorActionPreference = 'Stop'
$Here = Split-Path -Parent $MyInvocation.MyCommand.Path

$installer = Get-ChildItem -Path $Here -File -Filter '*-install.sh' | Select-Object -First 1
if (-not $installer) {
    Write-Host "No *-install.sh next to k9pop-nextion-helper.ps1."
    Write-Host "Put this script into the theme folder that has the helper files in it, and run it again."
    exit 1
}
if (-not (Get-Command ssh -ErrorAction SilentlyContinue)) {
    Write-Host "ssh was not found. Windows 10/11 has it built in: Settings > Apps > Optional features > OpenSSH Client."
    exit 1
}

$ip = $args[0]
if (-not $ip) { $ip = Read-Host 'Hotspot IP address' }
if (-not $ip) { Write-Host 'No hotspot IP address given.'; exit 1 }

$user = $env:K9POP_USER
if (-not $user) {
    $user = Read-Host 'SSH login name on the hotspot [pi-star]'
    if (-not $user) { $user = 'pi-star' }
}

Write-Host "Connecting to $user@$ip ... (password: raspberry unless you changed it)"
& ssh -o StrictHostKeyChecking=accept-new -o ConnectTimeout=10 "$user@$ip" 'echo ok'
if ($LASTEXITCODE -ne 0) {
    Write-Host "Could not log in to $ip as $user."
    Write-Host "Check the address and the SSH password (default pi-star / raspberry)."
    Write-Host "Another login name: `$env:K9POP_USER='myuser'; .\k9pop-nextion-helper.ps1 $ip"
    exit 1
}

$kind = (& ssh "$user@$ip" 'if [ -e /etc/pistar-os-release ]; then echo pistar-os; elif [ -e /etc/WPSD-release ] || [ -e /etc/wpsd-os-release ] || [ -e /usr/local/sbin/wpsd-version ]; then echo wpsd; elif [ -e /etc/pistar-release ]; then echo pistar; else echo unknown; fi' | Select-Object -Last 1).Trim()

switch ($kind) {
    'pistar-os' {
        Write-Host 'This hotspot runs Pi-Star OS: the helper does not run there yet. Nothing has been changed.'
        exit 1
    }
    'pistar' { Write-Host 'This hotspot runs Pi-Star.'; $flag = 'pistar' }
    'wpsd'   { Write-Host 'This hotspot runs WPSD.';   $flag = 'wpsd' }
    default {
        $answer = Read-Host 'What does the hotspot run? Type wpsd or pi-star'
        $flag = $answer.ToLower() -replace '[ -]', ''      # pi-star -> pistar
        if ($flag -notin @('wpsd', 'pistar')) { Write-Host 'Please answer wpsd or pi-star.'; exit 1 }
    }
}

$rdir = '/tmp/k9pop-nextion-helper'
& ssh "$user@$ip" "rm -rf $rdir && mkdir -p $rdir"
if ($LASTEXITCODE -ne 0) { Write-Host "Could not create $rdir on the hotspot."; exit 1 }

$names = Get-ChildItem -Path $Here -File |
    Where-Object { $_.Name -notmatch '\.md$' -and $_.Name -notmatch '^test_.*\.py$' -and
                   $_.Name -notin @('k9pop-nextion-helper.sh', 'k9pop-nextion-helper.ps1') } |
    ForEach-Object { $_.Name }

Write-Host 'Copying the helper files to the hotspot ...'
$paths = $names | ForEach-Object { Join-Path $Here $_ }
& scp @paths "$user@${ip}:$rdir/"
if ($LASTEXITCODE -ne 0) { Write-Host 'Could not copy the helper files.'; exit 1 }

Write-Host 'Installing ...'
& ssh -t "$user@$ip" "cd $rdir && sudo sh ./$($installer.Name) --host $flag"
$rc = $LASTEXITCODE
if ($rc -ne 0) { Write-Host "The installer stopped with an error (code $rc). See the lines above."; exit $rc }

if ($flag -eq 'pistar') {
    $display = (& ssh "$user@$ip" "sed -n '/^\[General\]/,/^\[/p' /etc/mmdvmhost 2>/dev/null | sed -n 's/^Display=//p' | head -1" | Select-Object -Last 1)
    $layout = (& ssh "$user@$ip" "sed -n '/^\[Nextion\]/,/^\[/p' /etc/mmdvmhost 2>/dev/null | sed -n 's/^ScreenLayout=//p' | head -1" | Select-Object -Last 1)
    if ($display.Trim() -ne 'Nextion') {
        Write-Host ''
        Write-Host "NOTE: the hotspot's Display is '$($display.Trim())', not Nextion. In the Pi-Star dashboard (Configuration) set Display Type to Nextion."
    }
    if ($layout.Trim() -ne '3') {
        Write-Host ''
        Write-Host "NOTE: the Nextion Display Type is '$($layout.Trim())'. This theme needs ON7LDS L3. In the Pi-Star dashboard -> Configuration -> Nextion Display Type: pick ON7LDS L3."
    }
}

if ($flag -eq 'wpsd') {
    $taps = "$(& ssh "$user@$ip" "ls $rdir | grep -E -- '-taps$' | head -1" | Select-Object -Last 1)".Trim()
    if ($taps) {
        Write-Host "WPSD (MMDVM-Display): installing $taps ..."
        # restart, not "enable --now": after an update the old one is still running, and does not know the new commands
        & ssh -t "$user@$ip" "sudo install -m 755 $rdir/$taps /usr/local/sbin/$taps && sudo install -m 644 $rdir/$taps.service /etc/systemd/system/$taps.service && sudo systemctl daemon-reload && sudo systemctl enable $taps.service && sudo systemctl restart $taps.service"
        if ($LASTEXITCODE -ne 0) { Write-Host "Could not install $taps (the screen's taps may not work on this WPSD)." }
    }
    Write-Host ''
    Write-Host 'WPSD: if the screen says LOGIN REFUSED (or the mode pages show nothing), the dashboard login belongs in /etc/neon-ultra.conf, section [api]: User= and Password= (then chmod 600).'
}

Write-Host ''
Write-Host "Done. On the hotspot: $rdir/$($installer.Name) was run as '--host $flag'."
Write-Host 'Check it any time on the hotspot with:  sudo /usr/local/sbin/neon-ultra check'
