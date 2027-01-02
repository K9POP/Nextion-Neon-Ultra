# Neon-Ultra 3.5" — manual setup (type the commands yourself)

The same as the K9POP Nextion Helper does, but every command in the open, if you prefer
not to run a script. Do it from a terminal on your computer, in the **`host/`** folder of
the theme (where `neon-ultra-install.sh` and `neon-ultra` are).

Replace `<HOTSPOT-IP>` with your hotspot's address. Login `pi-star`, password `raspberry`
unless you changed it. **On WPSD** replace `pi-star` in every command below with your own login
name (`wpsd`, or the one you chose at setup). `ssh -t` lets `sudo` ask for its password. The first three steps are
the same for WPSD and Pi-Star; the installer finds out which it is (or say it with
`--host wpsd` / `--host pistar`).

## 1. Copy the helper files to the hotspot

```
ssh pi-star@<HOTSPOT-IP> 'mkdir -p /tmp/neon-ultra'
scp neon-ultra neon-ultra-maps.json neon-ultra.conf neon-ultra-install.sh neon-ultra-*.service \
    neon-ultra-*.timer neon-ultra-taps \
    pi-star@<HOTSPOT-IP>:/tmp/neon-ultra/
```
(Some of these files may not exist in your copy — leave out what is not there. On Windows
use any SFTP/SCP tool, e.g. WinSCP, into `/tmp/neon-ultra`.)

## 2. Run the installer on the hotspot

```
ssh -t pi-star@<HOTSPOT-IP> 'cd /tmp/neon-ultra && sudo sh neon-ultra-install.sh'
```
It asks nothing if it recognises the hotspot (WPSD / Pi-Star). It installs:
- `/usr/local/sbin/neon-ultra`
- `/usr/local/share/neon-ultra-maps.json` (what is where on the maps, for the map of a caller)
- `/etc/neon-ultra.conf` (only if it is not there yet — existing settings stay)
- `/etc/systemd/system/neon-ultra-*.service` and `.timer`
and enables the units and timers, then runs `check`.

If it cannot tell what the hotspot runs: `sudo sh neon-ultra-install.sh --host wpsd` (or
`--host pistar`).

## 3. Check

```
ssh -t pi-star@<HOTSPOT-IP> 'sudo /usr/local/sbin/neon-ultra check'
```
Expect a line for the hotspot kind (`WPSD Palisade` / `WPSD` / `Pi-Star`), `links by`,
`answers go to` (`/dev/ttyNextionDriver` on Pi-Star, `mqtt://…` on WPSD Palisade), the
location of the hotspot (for the map of a caller) and the time zone.

## 4. WPSD only: the taps service (MMDVM-Display / Palisade)

WPSD Palisade's display driver does not run the screen's commands by itself; a small
service listens for them:

```
ssh -t pi-star@<HOTSPOT-IP> 'sudo install -m 755 /tmp/neon-ultra/neon-ultra-taps /usr/local/sbin/neon-ultra-taps &&
  sudo install -m 644 /tmp/neon-ultra/neon-ultra-taps.service /etc/systemd/system/neon-ultra-taps.service &&
  sudo systemctl daemon-reload && sudo systemctl enable neon-ultra-taps.service &&
  sudo systemctl restart neon-ultra-taps.service'
```
Do this again after an update: an older one does not know the tap on a caller, and the map
then says `NO ANSWER`.

If the screen says `LOGIN REFUSED`, the WPSD dashboard login goes into
`/etc/neon-ultra.conf`:

```
ssh -t pi-star@<HOTSPOT-IP> "sudo sh -c 'cat >> /etc/neon-ultra.conf'"
# add:
#   [api]
#   User=yourdashboarduser
#   Password=yourdashboardpassword
ssh -t pi-star@<HOTSPOT-IP> 'sudo chmod 600 /etc/neon-ultra.conf'
```

## 5. The hotspot's own settings

These are not done by the installer — set them in the hotspot's dashboard (see `SETUP.md`
step 2 for the full list): Display = Nextion, layout ON7LDS L3, modem hardware (Pi-Star),
modes enabled, D-Star module letter, Pi-Star `IdleBrightness=100`, the time zone. WPSD Palisade
keeps its system clock on UTC all the same, so the helper sets the system to the zone of the dashboard
after every start; to see what it did: `journalctl -t neon-ultra | grep 'time zone'`.

## 6. Test from the command line (optional)

On the hotspot:
```
sudo /usr/local/sbin/neon-ultra status dstar         # what is linked
sudo /usr/local/sbin/neon-ultra link m17 M17-M17 C   # link
sudo /usr/local/sbin/neon-ultra unlink m17           # unlink
sudo /usr/local/sbin/neon-ultra lastheard            # fill the last callers once
sudo /usr/local/sbin/neon-ultra caller 1             # what the map of the first caller shows, in words
sudo /usr/local/sbin/neon-ultra say HELLO            # write a text on the home page
```

## 7. Removing it again

```
ssh -t pi-star@<HOTSPOT-IP> 'sudo systemctl disable --now neon-ultra-host.service
  sudo systemctl disable --now neon-ultra-lastheard.timer neon-ultra-linked.timer neon-ultra-timezone.timer
  sudo systemctl disable --now neon-ultra-taps.service
  sudo rm -f /usr/local/sbin/neon-ultra /usr/local/sbin/neon-ultra-taps /etc/neon-ultra.conf
  sudo rm -f /usr/local/share/neon-ultra-maps.json
  sudo rm -f /etc/systemd/system/neon-ultra-*
  sudo systemctl daemon-reload'
```

## Notes

- **Pi-Star keeps its card read-only**: `neon-ultra-install.sh` remounts `/` read-write
  itself and back to read-only when it is done. Doing it by hand, `sudo mount -o remount,rw /`
  before and `sudo mount -o remount,ro /` after.
- **Pi-Star OS** (the Alpine beta) has no systemd and no Python — the helper does not run
  there yet.
- The helper's log: `journalctl -t neon-ultra -n 50`.
- Config reference: `/etc/neon-ultra.conf` (every setting is commented; the installer's
  copy is the same file as `host/neon-ultra.conf` in the theme).
