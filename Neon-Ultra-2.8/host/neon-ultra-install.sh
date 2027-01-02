#!/bin/sh
# Installs neon-ultra on the hotspot, WPSD or Pi-Star.  Run it on the hotspot, in the folder with the other files:
#
#   sudo sh neon-ultra-install.sh                    finds out what the hotspot runs, and asks only if it cannot
#   sudo sh neon-ultra-install.sh --host pistar      says it: wpsd or pistar
#
# It puts the helper into /usr/local/sbin, its units into /etc/systemd/system and its settings into /etc/neon-ultra.conf, and
# starts it.  Settings that are there already stay as they are.  It does not touch any settings of the hotspot itself.  On
# WPSD the screen must still be allowed to start commands, step 4 in INSTALL.md; this says so at the end.
#
# One thing follows what the hotspot runs: WPSD Palisade keeps its system on UTC, so there the helper sets the system to the
# time zone of the dashboard, now and after every start.  On Pi-Star the system has it already.  See "Time zone" in INSTALL.md.
#
# --root DIR is for the tests: everything goes below that folder, and nothing is started.
set -eu

here=$(cd "$(dirname "$0")" && pwd)
units="neon-ultra-host.service neon-ultra-lastheard.service neon-ultra-lastheard.timer neon-ultra-linked.service
neon-ultra-linked.timer neon-ultra-timezone.service neon-ultra-timezone.timer"
root="" kind="" said=""

stop() {
    echo "neon-ultra-install.sh: $*" >&2
    exit 1
}

# What people may answer -> the name neon-ultra uses; nothing for anything else.
name_of() {
    case $(printf %s "$1" | tr '[:upper:]' '[:lower:]') in
        wpsd | w) echo "WPSD" ;;
        pistar | pi-star | p) echo "Pi-Star" ;;
    esac
}

while [ $# -gt 0 ]; do
    case $1 in
        --host | --root)
            [ $# -ge 2 ] || stop "$1 needs a value"
            if [ "$1" = --root ]; then
                root=${2%/}
            else
                said=$(name_of "$2")
                [ -n "$said" ] || stop "--host takes wpsd or pistar"
            fi
            shift 2 ;;
        *) stop "$1 is not known; see the beginning of this file" ;;
    esac
done

# ---- what the hotspot runs: the same files, in the same order, as MARKS in neon-ultra ----
if [ -e "$root/etc/pistar-os-release" ]; then
    kind="Pi-Star OS"
elif [ -e "$root/etc/wpsd-os-release" ] || [ -e "$root/etc/WPSD-release" ] || [ -e "$root/usr/local/sbin/wpsd-version" ]; then
    kind="WPSD"
elif [ -e "$root/etc/pistar-release" ]; then
    kind="Pi-Star"
fi
if [ "$kind" = "Pi-Star OS" ]; then
    stop "this is Pi-Star OS. neon-ultra does not run there yet: it has no Python and no systemd, and forgets on a
update what is installed. The screen works without it, but for the selectors, the lights of linked modes and the
last callers. Nothing has been changed."
fi
write_kind=""
if [ -n "$said" ]; then
    [ "$said" = "$kind" ] || write_kind=$said
    kind=$said
fi
while [ -z "$kind" ]; do
    printf 'Are you running WPSD or Pi-Star? '
    read -r answer || stop "no answer; say it with --host wpsd or --host pistar. Nothing has been changed."
    kind=$(name_of "$answer") write_kind=$kind
done
echo "This hotspot runs $kind."

# ---- whether it can work, before anything is changed ----
for file in neon-ultra neon-ultra.conf $units; do
    [ -f "$here/$file" ] || stop "$file is missing next to neon-ultra-install.sh"
done
if [ -z "$root" ]; then
    [ "$(id -u)" = 0 ] || stop "it must run as root: sudo sh neon-ultra-install.sh"
    command -v systemctl >/dev/null || stop "there is no systemd here"
fi
python3 -c 'import sys; sys.exit(sys.version_info < (3, 7))' 2>/dev/null || stop "it needs Python 3.7 or newer"

# ---- Pi-Star keeps its card read-only: open it, and close it again however this ends ----
if [ -z "$root" ] && awk '$2 == "/" { o = $4 } END { exit (o !~ /^ro(,|$)/) }' /proc/mounts; then
    mount -o remount,rw /
    trap 'sync; mount -o remount,ro / || echo "neon-ultra-install.sh: / is still writable; a restart puts that right" >&2' EXIT
fi

# ---- the files ----
mkdir -p "$root/usr/local/sbin" "$root/etc/systemd/system" "$root/usr/local/share"
install -m 755 "$here/neon-ultra" "$root/usr/local/sbin/neon-ultra"
if [ -f "$here/neon-ultra-maps.json" ]; then
    install -m 644 "$here/neon-ultra-maps.json" "$root/usr/local/share/neon-ultra-maps.json"
else
    echo "neon-ultra-install.sh: neon-ultra-maps.json is missing here; the globe screen will say NO MAPS."
fi
for file in $units; do
    install -m 644 "$here/$file" "$root/etc/systemd/system/$file"
done
conf=$root/etc/neon-ultra.conf
if [ -e "$conf" ]; then
    echo "Your settings in /etc/neon-ultra.conf stay as they are."
    if [ -n "$write_kind" ]; then
        echo "PLEASE ADD to them, in the section [host]:  Kind=$write_kind"
    fi
else
    # with the fields Neon-Ultra has for the last callers, in place of those of LCARS Ultra
    install -m 600 "$here/neon-ultra.conf" "$conf"
    sed -i 's/^#   \([a-z]*=\)/\1/' "$conf"
    [ -z "$write_kind" ] || sed -i "s/^#Kind=\$/Kind=$write_kind/" "$conf"
fi

# ---- start it ----
if [ -z "$root" ]; then
    systemctl daemon-reload
    systemctl enable neon-ultra-host.service
    systemctl enable --now neon-ultra-lastheard.timer neon-ultra-linked.timer neon-ultra-timezone.timer
    systemctl restart neon-ultra-host.service
    systemctl try-restart neon-ultra-lastheard.service neon-ultra-linked.service neon-ultra-timezone.service
    /usr/local/sbin/neon-ultra check || true
fi
echo
if [ "$kind" = "Pi-Star" ]; then
    echo "Installed. Pi-Star needs nothing more. If the screen says NO ANSWER, see step 4 in INSTALL.md."
else
    echo "Installed. On WPSD the screen must also be allowed to start neon-ultra: k9pop-nextion-helper installs the taps"
    echo "service for that now. If you run this installer by hand, see step 4 in INSTALL.md."
fi
