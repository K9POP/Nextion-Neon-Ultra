# Neon-Ultra rename phase 1 — notes for whoever reads this next (Kai, 2026-12-31 ~10:25 MST)

Commits on branch `neon-ultra-screens` (HEAD f795844):
- 92baa61 chunk 1 screen fixes
- 02b7127 WIP globe (tools/fb2_earth.py, partial)
- a168653 CHECKLIST update
- **f795844 rename phase 1** (this file describes that change)

## What Claude did before it hit its 5-hour limit (partway)

- `git mv` of host files: `fb2-panel` → `neon-ultra`, `install.sh` →
  `neon-ultra-install.sh`, `fb2-panel-*.service/.timer` → `neon-ultra-*.service/.timer`,
  `fb2-panel-taps` → `neon-ultra-taps`, `fb2-panel.conf` → `neon-ultra.conf`,
  `fb2-panel.service` → `neon-ultra.service`.
- content edits inside those 13 host files: `fb2-panel` → `neon-ultra`, `/etc/fb2-panel.conf` →
  `/etc/neon-ultra.conf`, `/run/fb2-panel-*.pid` → `/run/neon-ultra-*.pid`,
  proxy Port default `/dev/ttyFB2Panel` → `/dev/ttyNeonUltra`, journal tag `neon-ultra`, etc.
- **not done by Claude** (Kai did it right after, same branch):
  - `sed -i 's/fb2-panel/neon-ultra/g' host/test_fb2_panel.py host/test_fb2_host.py
    host/INSTALL.md tools/*.py`
  - `sed -i 's/ttyFB2Panel/ttyNeonUltra/g' host/test_fb2_panel.py host/INSTALL.md`
  - `perl -pi -e 's/(?<!neon-ultra-)install\.sh/neon-ultra-install.sh/g' host/test_fb2_host.py
    host/INSTALL.md` (installer refs; the lookbehind stops double-prefixing)
  - the tap prefix: `tools/fb2_select.py` `COMMAND = "sudo neon-ultra tap "`; tests
    (`tools/test_select.py` `frame()`/line ~337) via the same sed
  - build + tests + compile (below)

## Verification done (all green)

- `python3 tools/build.py` (wrote render), `rsync -a ~/downloads/nextion/render/fb2-3.5/ source/`
- `run_tests.py`: **436 passed, 0 failed** (382 s)
- `host/test_fb2_panel.py` 67/67 OK, `host/test_fb2_host.py` 20/20 OK
- `nxwright check source`: 0 errors, 0 warnings
- `nxwright compile source tft/fb2-3.5.tft --overwrite --no-lock` →
  **tft 18,973,264 B sha256 2bd6b8d4…** (was 18,973,240 / 7ca78cb3 in 92baa61; only the
  command string changed)

## Left intentionally unchanged (phase 2, NOT this pass)

- theme folder names: `fb2-3.5 … fb2-7.0` (and README/theme table still say fb2)
- tools module names: `fb2_plate.py`, `fb2_select.py`, `fb2_fx.py`, … (internal)
- test file names: `test_fb2_panel.py`, `test_fb2_host.py` (internal)
- historical/scratch: `tools/out/**` (old probe scripts), `tools/notes_fb2.md`,
  `LCARS-Ultra-3.5/tools/notes_lcars-ultra.md` still mention `fb2-panel` — they are notes /
  old generated output; don't chase them in a build/test (not in the gates)
- existing hotspots still have the OLD install (`/etc/fb2-panel.conf`, `fb2-panel*` units).
  After the rename, re-installing creates `neon-ultra` names; remove old ones by hand if needed
  (the probe in the earlier deploy used /tmp/fb2inst with old names). We reinstall later.

## Gotchas for the next pass

- The tests read `fb2-3.5/source/` (NOT the render) — after any build run the rsync step.
- Tests compare helper-vs-tools names: `panel.CALL == b"\x2a\xf1" + fb2_select.COMMAND.encode()`
  — if you change COMMAND again, rebuild the source too.
- `host/neon-ultra-install.sh` writes the unit names list; those must match the renamed unit
  files (neon-ultra-*.service/.timer) — the host tests check this.
- Claude CLI: prompt must come BEFORE the flags (`claude -p "<prompt>" --effort ... --allowedTools …`),
  otherwise exit 1 instantly.
- 5-hour limit hit at 17:08Z; resets 13:00 America/Denver. Weekly usage was ~88% after chunk 1.
- Flash: chunk-1 tft (7ca78cb3) was uploading when the rename landed (upload already had the
  file in memory, so it is safe). The rename tft (2bd6b8d4) has NOT been flashed.
- Globe WIP: `tools/fb2_earth.py` (565 lines) references a `tools/maps/` dir (`.pn2`, `.jpg`)
  that does not exist yet — see its module docstring + `maps/SOURCES.md` (to be created).
  Natural Earth data (admin-0 / admin-1 US+Canada) is the plan. Don't wire it in until ready.
