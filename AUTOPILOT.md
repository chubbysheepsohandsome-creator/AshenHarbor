# Nightly autopilot · 影刃 / 灰烬港区 / 星垣守卫

The scheduled task "多游戏夜间优化" runs every night, hourly from 22:47 to 05:47 Brisbane time (UTC+10), until 2027-01-27. Each run works on **one** game, picked from the table below by the current Brisbane hour. Each run is a fresh session. Brisbane GTA has its own autopilot (see ShadowBlade/brisbane-src/AUTOPILOT.md); do not touch it.

| Hour | Game | Repo / source | Build | Deploy |
|---|---|---|---|---|
| 22, 01, 04 | 影刃 ShadowBlade | ShadowBlade `blade-src/` | `npm ci && python3 build.py` → `dist/index.html` | copy to repo root `index.html`; bump `sw.js` `shadowblade-vN` |
| 23, 02, 05 | 灰烬港区 AshenHarbor | AshenHarbor `index.html` (single file is the source) | none | edit in place; bump `sw.js` `ashen-vN` |
| 00, 03 | 星垣守卫 tower defense | fulu-yexing `shouwei-src/` | `python3 build.py` → `dist/index.html` | copy to `shouwei/index.html`; bump `shouwei/sw.js` `xingyuan-vN` |

## What to improve (the owner's priorities)
- Phone first: it must feel good on an iPhone in landscape. Big enough touch targets, nothing overlapping, no flashing/strobing screens, steady frame rate, low battery drain.
- High quality: more realistic visuals, satisfying hit feel, clear goals, soft (not harsh) sound.
- 影刃: open-world mode (world.js) content, boss depth, schools (流派), story.
- 灰烬港区: FPS on phones, readability, enemy AI, maps, guns.
- 星垣守卫: deployment UX on touch, readability of the battlefield, balance so every stage can be finished.
Pick ONE clear improvement per run (or a few small bug fixes). Read the last ~10 entries of that game's `AUTOPILOT_LOG.md` first so you don't repeat or undo work.

## Gates (all must pass, otherwise do not deploy; only write the log)
1. The build succeeds; `node --check` on the extracted inline script passes.
2. That game's tests pass with no `pageerror`:
   - 影刃: `tests/sbfull.py` (3 phone sizes, all modes; no button overlap), `tests/sbprog.py` (full open-world progression), `tests/sbfix.py`.
   - 灰烬港区: serve the folder with `python3 -m http.server 8765` in the background, then `tests/ah.py` (landscape + portrait), `tests/ah4.py` (draw calls / triangles must not rise > 15%).
   - 星垣守卫: `tests/t.py` (a full stage must end), `tests/tdtouch.py` + `tests/tdtap.py` (touch drag and tap-to-deploy on 3 phone sizes).
3. Take screenshots at phone size and look at them yourself with Read; the change must visibly look better or work better.
Tests use `/usr/bin/google-chrome` (if missing: `pip install playwright --break-system-packages && python3 -m playwright install chromium` and change executable_path).

## Rules
- Only GitHub and npm/pip are reachable. Do not try to get around blocked sites. Do not add GitHub Actions workflows.
- New assets only with a clear licence (CC0 / CC-BY / MIT / OFL / public domain); credit CC-BY in the game's credits.
- Never force-push. `git pull --rebase` before pushing; if it conflicts, abort and only log.
- Append one entry to that game's `AUTOPILOT_LOG.md`: time, change (or why nothing shipped), sw version.
