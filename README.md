# Traktor Pro 4 mappings: Mixstream Pro Go + Xone:K3

Free Traktor Pro 4 mappings for the **Numark Mixstream Pro Go** and the **Allen & Heath Xone:K3** on macOS.
Use them together (that's how they were made) or on their own.

![Setup: Mixstream Pro Go and Xone:K3 on a Mac with Traktor Pro 4](docs/setup.svg)

| Controller | What you get | Details |
|---|---|---|
| **Numark Mixstream Pro Go** | Mixer, browser, platters with scratch, pitch, 4 pad modes × 2 banks, effects, LEDs. Not the touchscreen. | [README](mixstream-pro-go/README.md) · [controls](mixstream-pro-go/REFERENCE.md) |
| **Allen & Heath Xone:K3** | Red layer: stems. Blue layer: effects. Green layer: Deck C live input (drum machine, turntable). | [README](xone-k3/README.md) · [controls](xone-k3/REFERENCE.md) |

Each controller has an **interactive map** you can open online: [Mixstream Pro Go](https://arcanm.github.io/traktor-mixstream-xone-k3/mixstream-pro-go/docs/)
· [Xone:K3](https://arcanm.github.io/traktor-mixstream-xone-k3/xone-k3/docs/). Tap a control to see what it does
(English and Spanish).

## What you need

- A Mac (tested on Apple Silicon) with **Traktor Pro 4** (tested with 4.5.1 and 4.6), opened at least once.
- **Python 3.** If `python3` doesn't work in Terminal, run `xcode-select --install` first.
- The controllers connected by USB, straight to the Mac. The Mixstream must be in computer mode
  (on its screen, tap the computer icon in the top bar).

## Install

1. Download the [latest release](https://github.com/Arcanm/traktor-mixstream-xone-k3/releases/latest):
   **Source code (zip)**, and unzip it. Or `git clone` the repo.
2. Open Terminal in that folder and run:
   ```bash
   ./install.sh                 # both controllers
   ./install.sh mixstream       # only the Mixstream Pro Go
   ./install.sh xone-k3         # only the Xone:K3
   ```
   If Traktor is open, the installer asks you to quit it and waits.
   If macOS says "permission denied", run `bash install.sh` instead.
3. Open Traktor. Done.

The installer:

- puts two small helper programs in `~/Scripts/mixstream` and starts them at every login. Traktor can't read some
  of what these controllers send, so the helpers sit in between (see the setup picture);
- backs up your Traktor settings to `~/Scripts/mixstream/backup`;
- loads the mappings into Traktor, without duplicates and without touching your other controllers;
- for the Mixstream, offers to set Traktor's audio to the Mixstream (Master 1/2, headphones 3/4).
  `--keep-audio` skips that;
- for the K3, turns on 4 FX units in Traktor.

Run it again whenever you update the repo. `./install.sh --help` lists every option.

**Uninstall:** `./uninstall.sh`, then remove the devices in Traktor > Preferences > Controller Manager (or copy a
backup over your `Traktor Settings.tsi`).

## Something doesn't work?

- **Nothing happens when I touch a controller.** Check that the helpers run: `launchctl list | grep com.mixstream`
  shows `com.mixstream.translator` (Mixstream) and `com.mixstream.k3helper` (K3). Then quit Traktor and open it
  again: Traktor only finds the helpers' ports if they were running when it opened.
- **Buttons switch on and off by themselves, or the browser jumps two steps.** The mapping is loaded twice. Run
  `./install.sh` again, or delete the extra device in the Controller Manager.
- **The K3 isn't found.** Plug it straight into the Mac with a data cable, not into a hub or a monitor.
- Logs: `~/Scripts/mixstream/translator.log` and `~/Scripts/mixstream/k3/k3_helper.log`.

## Repository

| Path | What it is |
|---|---|
| `install.sh`, `uninstall.sh` | Installer and uninstaller (macOS). |
| `mixstream-pro-go/` | Mixstream mapping, its translator, docs and build tools. |
| `xone-k3/` | Xone:K3 mapping, its helper, docs and build tools. |
| `index.html`, `.nojekyll` | Home page of the online maps (GitHub Pages, served from `main`). |
| `docs/` | Images used by the READMEs and the home page. |
| [`CHANGELOG.md`](CHANGELOG.md) | Versions. Each mapping has its own number, shown in its file name and in Traktor. |
| [`AGENTS.md`](AGENTS.md) | Notes for AI coding agents (and developers) working on this repo. |
| `pyproject.toml`, `.github/` | Code style settings and the lint check that runs on every push. |

## License

[MIT](LICENSE). Numark, Mixstream and Engine DJ are trademarks of inMusic; Xone is a trademark of Allen & Heath;
Traktor is a trademark of Native Instruments. This project is not affiliated with or endorsed by any of them.
