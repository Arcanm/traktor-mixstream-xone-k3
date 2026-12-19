# AGENTS.md

Notes for AI coding agents (and humans) working on this repo. Read this before changing anything.

## What this is

Traktor Pro 4 controller mappings for two controllers, macOS only:

| Folder | Controller | Background helper | Virtual MIDI port | LaunchAgent |
|---|---|---|---|---|
| `mixstream-pro-go/` | Numark Mixstream Pro Go (hardware port `MIXSTREAM PRO GO`) | `translator/translator.py` | `Mixstream Traktor` | `com.mixstream.translator` |
| `xone-k3/` | Allen & Heath Xone:K3 (hardware port `XONE:K3`) | `helper/k3_helper.py` | `Xone K3 Traktor` | `com.mixstream.k3helper` |

Traktor never talks to the hardware directly: each helper opens the hardware port, creates the virtual port and
sits in between. Each mapping (`<folder>/mapping/*.tsi`) is one Generic MIDI device whose In/Out ports are the
helper's virtual port.

Installed layout on the Mac (made by `install.sh`): `~/Scripts/mixstream/` holds `.venv/`, `translator.py`,
`k3/k3_helper.py`, `k3/k3_map_colors.json`, logs and `backup/`. LaunchAgents go in `~/Library/LaunchAgents/`.
Traktor's settings: `~/Documents/Native Instruments/Traktor 4.x.x/Traktor Settings.tsi`.

## Install, test, uninstall

- `./install.sh [mixstream] [xone-k3] [--keep-audio] [--no-traktor] [--replace-old]`, `./uninstall.sh`.
- The installer is plain bash 3.2 (macOS default): no associative arrays, no `${var,,}`.
- To test it off a Mac, put stub `uname` (prints `Darwin`), `launchctl` and `pgrep` (exit 1) first in `PATH`, use a
  fake `HOME` with `Documents/Native Instruments/Traktor 4.5.1/Traktor Settings.tsi` and a ready `.venv` (python-rtmidi
  doesn't build on Linux without ALSA headers). Then check the output of `list_devices.py`.
- Quick checks: `ruff check . && ruff format --check .` and `shellcheck install.sh uninstall.sh */tools/*.sh`
  (the same checks run on GitHub Actions, `.github/workflows/lint.yml`, for every push and pull request).

## Code style

- Python: [ruff](https://docs.astral.sh/ruff/) for lint and format, settings in `pyproject.toml` (line length 120,
  single quotes). Every script has a module docstring with its usage, a `main()` and an `if __name__ == '__main__'`
  guard; functions have docstrings; files are opened with `with`.
- Everything that runs on the user's Mac (helpers, installer tools) must work on **Python 3.9**, the macOS system
  Python: use `from __future__ import annotations` for type hints, no `match`, no `X | Y` outside annotations.
  `build_tsi.py` is the exception: its library (py-ni-traktor-tsi) needs a newer Python, and only developers run it.
- `tsitools.py` exists in both `mixstream-pro-go/tools` and `xone-k3/tools` so each folder works on its own.
  Keep the two copies identical.
- Shell: bash 3.2 compatible, `set -euo pipefail`, quote every expansion, clean under `shellcheck`.
- The two helpers keep their proven structure (module-level state and one main loop) on purpose: they run on stage.
  Refactor them only with a before/after replay that shows identical output (feed the same MIDI through fake ports
  and a fake clock, compare every message sent and every log line).

## Rules

1. **Never edit a `.tsi` by hand.** Mappings are built by `mixstream-pro-go/tools/build_tsi.py` and
   `xone-k3/tools/build_k3.py`, which clone entries from Traktor factory templates. The templates belong to Native
   Instruments and others and are not in the repo; you need them to rebuild. Small metadata changes (labels,
   device name, ports) can be done by re-serializing the TLV blob with `xone-k3/tools/tsitools.py`; then prove that
   every entry (MIDI name, command, head, tail) is unchanged.
2. **Write `Traktor Settings.tsi` only while Traktor is closed.** Traktor rewrites the file when it quits, so a change
   made while it runs is lost. Back it up first. Quit Traktor normally (Cmd+Q), never kill it.
3. **One device per controller.** `update_settings.py` replaces every device whose name starts with
   `Mixstream Pro Go`, `install_k3.py` every one starting with `Xone K3`. A duplicate makes every message arrive twice.
4. **Start helpers before Traktor.** Traktor only sees virtual ports that exist when it opens. Restarting a helper
   while Traktor runs makes Traktor lose the port until it is reopened.
5. **Don't send unknown SysEx to the K3.** It can factory-reset the K3 and leave it in update mode. Only replay
   messages captured from Xone Controller Editor (see `xone-k3/docs/midi-table.md`).
6. **Traktor modifiers are global** across controllers. Mixstream: M1 (Shift), M4, M5, M7. K3: M1 (shared Shift),
   M2/M3 (FX destination A/B), M6/M8 (acapella state A/B). All eight are in use; a new feature needs another approach
   (e.g. a separate MIDI channel handled by the helper, which is how the K3's layers work).
7. **K3 MIDI channels into Traktor:** 15 red layer and shared controls, 14 blue layer, 13 green layer, 1–12 effect
   selectors (channel 1 + unit × 3 + slot), 16 state reported back to the helper. Details in
   `xone-k3/docs/midi-table.md`.
8. **Keep the helpers' behaviour stable.** They run live on stage. Change one thing at a time and keep logs readable.
9. **No AI attribution** in commits, PR descriptions or files (no `Co-Authored-By`, no "Generated with ..." lines).
   The owner wants to be the only author shown.

## Versions

Each mapping has its own version, starting at v1. A version lives in four places; change them together:

- the file name `<folder>/mapping/<Name>-vN.tsi` (keep only the current one; `install.sh` expects exactly one);
- the device name inside it (`Mixstream Pro Go vN`, `Xone K3 vN`): the `DDIC` string in `build_tsi.py`, the
  `<version>` argument of `build_k3.py`;
- the eyebrow of the interactive map (`mixstream-pro-go/docs/build_docs.py`, `xone-k3/docs/index.html`) and links in
  the READMEs;
- `CHANGELOG.md`.

## Docs

- Keep the top `README.md` short: what it is, install, troubleshooting. Per-controller detail goes in
  `<folder>/README.md`; every control goes in `<folder>/REFERENCE.md`.
- `mixstream-pro-go/docs/index.html` and `mixstream-pro-go.svg` are **generated** by
  `mixstream-pro-go/docs/build_docs.py`: edit the script, then run it. `xone-k3/docs/index.html` is hand-written.
- The screenshots in `docs/images/` come from the two interactive maps (Playwright, 1280×900 viewport,
  deviceScaleFactor 2). Retake them when a map changes.
- Control names on the Mixstream come from Numark's *User Guide v3.3.0* (Top Panel numbers 1–35). Don't invent
  controls; check the manual and Native Instruments' Traktor documentation.
- The maps are online through GitHub Pages (branch `main`, folder `/`): the root `index.html` is the home page and
  links to `<folder>/docs/`. `.nojekyll` makes Pages serve the files as they are. Keep links relative.
- All docs are in English. The interactive maps have an English / Spanish switch; keep both languages in sync.

## Testing without the hardware

- Mixstream: `mixstream-pro-go/tools/send_test.py` sends MIDI into the translator's test port `Mixstream Test`;
  `verify.py` logs what reaches Traktor.
- K3: write hex lines to `~/Scripts/mixstream/k3/inject.txt` (see the docstring of `k3_helper.py`); create a file
  named `pause` there to stop LED painting.
