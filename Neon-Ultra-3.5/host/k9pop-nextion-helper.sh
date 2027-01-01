#!/usr/bin/env bash
# K9POP Nextion Helper
#
# Installs the helper files of a Nextion screen theme on a WPSD or Pi-Star hotspot.
# Run it on your computer (Linux, macOS or WSL) from the folder that holds the theme's
# helper files (the ones with *-install.sh in them).
#
#   bash k9pop-nextion-helper.sh                asks for the hotspot's IP address
#   bash k9pop-nextion-helper.sh 192.168.0.50   or give the address on the command line
#
# The script finds out by itself whether the hotspot runs WPSD or Pi-Star and installs the
# right way.  It changes nothing on your computer.  The login on the hotspot is the one you
# use for SSH (default: pi-star / raspberry).
#
# Environment: K9POP_USER = the SSH login name if it is not pi-star.

set -u

say() { printf '%s\n' "$*"; }
die() { printf '\n%s\n' "$*" >&2; exit 1; }

HERE=$(cd "$(dirname "$0")" && pwd) || exit 1

# which installer / helper files are in this folder
INSTALLER=""
for f in "$HERE"/*-install.sh "$HERE"/install.sh; do
    [ -f "$f" ] && INSTALLER=$(basename "$f") && break
done
HELPER=${INSTALLER%-install.sh}
[ -n "$INSTALLER" ] || die "No *-install.sh found next to k9pop-nextion-helper.sh.
Put this script into the theme folder that has the helper files in it, and run it again."

FILES=()
for f in "$HERE"/*; do
    b=$(basename "$f")
    case "$b" in
        k9pop-nextion-helper.sh|*.md|test_*.py|__pycache__|*.pyc) continue ;;
    esac
    [ -f "$f" ] && FILES+=("$b")
done

# ---- the hotspot ---------------------------------------------------------
IP="${1:-}"
if [ -z "$IP" ]; then
    printf 'Hotspot IP address: '
    read -r IP
fi
[ -n "$IP" ] || die "No hotspot IP address given."
case "$IP" in
    *[!0-9.]*)
        case "$IP" in
            *.*) ;;                      # a hostname such as wpsd.local is fine too
            *) die "That is not an IP address: $IP" ;;
        esac ;;
esac

USERID="${K9POP_USER:-}"
if [ -z "$USERID" ]; then
    printf 'SSH login name on the hotspot [pi-star]: '
    read -r USERID || USERID=""
    [ -n "$USERID" ] || USERID=pi-star
fi

# ---- the SSH password -----------------------------------------------------
# Pi-Star's default is pi-star / raspberry.  WPSD makes you change both at first setup.
SSHPW="${K9POP_PASSWORD:-}"
if [ -z "$SSHPW" ]; then
    answer=n
    if [ "$USERID" = pi-star ]; then
        printf 'Does the hotspot still have the default SSH password (raspberry)? [Y/n] '
        read -r answer || answer=""
    fi
    case "$answer" in
        [nN]*)
            printf 'SSH password for %s@%s: ' "$USERID" "$IP"
            stty -echo 2>/dev/null || true
            read -r SSHPW || SSHPW=""
            stty echo 2>/dev/null || true
            printf '\n' ;;
        *) SSHPW=raspberry ;;
    esac
fi
[ -n "$SSHPW" ] || die "No password given."

# ssh gets the password from this little helper, so the script can hand it over itself.
ASKPASS="${TMPDIR:-/tmp}/k9pop-askpass-$$.sh"
printf '#!/bin/sh\nprintf "%%s\\n" "$K9POP_ASKPASS_PW"\n' > "$ASKPASS"
chmod 700 "$ASKPASS"
export SSH_ASKPASS="$ASKPASS" SSH_ASKPASS_REQUIRE=force K9POP_ASKPASS_PW="$SSHPW"

# One connection for everything: the password is given once, the rest reuses the connection.
CTL="${TMPDIR:-/tmp}/k9pop-nextion-helper-$$.sock"
SSHO=(-o StrictHostKeyChecking=accept-new -o ConnectTimeout=10 -o PubkeyAuthentication=no -o PreferredAuthentications=password,keyboard-interactive -o ControlMaster=auto -o "ControlPath=$CTL" -o ControlPersist=120)
ssh_exit() { ssh -S "$CTL" -O exit "$USERID@$IP" >/dev/null 2>&1; rm -f "$CTL" "$ASKPASS"; }
trap ssh_exit EXIT

say "Connecting to $USERID@$IP ..."
tries=0
until ssh "${SSHO[@]}" "$USERID@$IP" true 2>/dev/null; do
    tries=$((tries + 1))
    [ $tries -lt 3 ] || die "Could not log in to $IP as $USERID.
Check the address and the SSH password of the hotspot.
Another login name? run:  K9POP_USER=myuser bash $0 $IP"
    printf '\nLogin failed.  SSH password for %s@%s (blank = default raspberry): ' "$USERID" "$IP"
    stty -echo 2>/dev/null || true
    read -r SSHPW || SSHPW=""
    stty echo 2>/dev/null || true
    printf '\n'
    [ -n "$SSHPW" ] || SSHPW=raspberry
    export K9POP_ASKPASS_PW="$SSHPW"
done

KIND=$(ssh "${SSHO[@]}" "$USERID@$IP" '
    if [ -e /etc/pistar-os-release ]; then echo pistar-os
    elif [ -e /etc/WPSD-release ] || [ -e /etc/wpsd-os-release ] || [ -e /usr/local/sbin/wpsd-version ]; then echo wpsd
    elif [ -e /etc/pistar-release ]; then echo pistar
    else echo unknown; fi' 2>/dev/null)

case "$KIND" in
    pistar-os)
        die "This hotspot runs Pi-Star OS (beta). The theme works there, but the helper
does not run on Pi-Star OS yet (no systemd, no Python).  Nothing has been changed." ;;
    pistar) say "This hotspot runs Pi-Star." ; HOSTFLAG=pistar ;;
    wpsd)   say "This hotspot runs WPSD."     ; HOSTFLAG=wpsd ;;
    unknown)
        printf 'What does the hotspot run? Type wpsd or pi-star: '
        read -r answer
        HOSTFLAG=$(printf %s "$answer" | tr '[:upper:]' '[:lower:]' | tr -d ' -')
        [ "$HOSTFLAG" = pistar ] || [ "$HOSTFLAG" = wpsd ] || die "Please answer wpsd or pi-star."
        KIND=$HOSTFLAG ;;
    *)
        die "Could not find out what the hotspot runs.  Nothing has been changed." ;;
esac

# ---- copy the files and run the installer --------------------------------
RDIR=/tmp/k9pop-nextion-helper
say "Copying the helper files to the hotspot ..."
ssh "${SSHO[@]}" "$USERID@$IP" "rm -rf $RDIR && mkdir -p $RDIR" || die "Could not create $RDIR on the hotspot."
( cd "$HERE" && scp "${SSHO[@]}" "${FILES[@]}" "$USERID@$IP:$RDIR/" ) || die "Could not copy the helper files."

# WPSD wants a password for sudo, Pi-Star does not: sudo -S takes it from the same password as ssh.  With NOPASSWD it is not read.
sudo_run() { printf '%s\n' "$SSHPW" | ssh "${SSHO[@]}" "$USERID@$IP" "sudo -S -p '' $1"; }

say "Installing ..."
sudo_run "sh -c 'cd $RDIR && sh ./$INSTALLER --host $HOSTFLAG'"
RC=$?
[ $RC -eq 0 ] || die "The installer stopped with an error (code $RC). See the lines above."

# ---- what is left to check ------------------------------------------------
if [ "$KIND" = pistar ]; then
    LAYOUT=$(ssh "${SSHO[@]}" "$USERID@$IP" "sed -n '/^\[Nextion\]/,/^\[/p' /etc/mmdvmhost 2>/dev/null | sed -n 's/^ScreenLayout=//p' | head -1 | tr -d ' \r'")
    DISPLAY=$(ssh "${SSHO[@]}" "$USERID@$IP" "sed -n '/^\[General\]/,/^\[/p' /etc/mmdvmhost 2>/dev/null | sed -n 's/^Display=//p' | head -1 | tr -d ' \r'")
    [ "$DISPLAY" = Nextion ] || say "
NOTE: the hotspot's Display is '${DISPLAY:-?}', not Nextion.  In the Pi-Star dashboard
(Configuration) set Display Type to Nextion."
    [ "$LAYOUT" = 3 ] || say "
NOTE: the Nextion Display Type is '${LAYOUT:-?}'.  This theme needs ON7LDS L3.
In the Pi-Star dashboard -> Configuration -> Nextion Display Type: pick ON7LDS L3."
fi

if [ "$KIND" = wpsd ]; then
    TAPSNAME=$(ssh "${SSHO[@]}" "$USERID@$IP" "ls $RDIR | grep -E -- '-taps$' | head -1" 2>/dev/null | tr -d '\r')
    if [ -n "$TAPSNAME" ]; then
        say "WPSD (MMDVM-Display): installing $TAPSNAME ..."
        # restart, not "enable --now": after an update the old one is still running, and does not know the new commands
        sudo_run "sh -c 'install -m 755 $RDIR/$TAPSNAME /usr/local/sbin/$TAPSNAME && install -m 644 $RDIR/$TAPSNAME.service /etc/systemd/system/$TAPSNAME.service && systemctl daemon-reload && systemctl enable $TAPSNAME.service && systemctl restart $TAPSNAME.service'" || say "Could not install $TAPSNAME (the screen's taps may not work on this WPSD)."
    fi
    say "
WPSD: if the screen says LOGIN REFUSED (or the mode pages show nothing), the dashboard login
belongs in /etc/$HELPER.conf, section [api]: User= and Password= (then chmod 600)."
fi

say "
Done.  On the hotspot: $RDIR/$INSTALLER was run as '--host $HOSTFLAG'.
Check it any time on the hotspot with:  sudo /usr/local/sbin/$HELPER check"
