# FocusPlayer

*Other languages: [Português](README.md) · [Español](README-es.md)*

---

Local video player for Windows 10/11 x64, with a dark Qt/PySide6 interface and libVLC. During a session, playback fills the screen and stays above ordinary windows to reduce distractions.

**Official repository:** [pablopcsantos/focus-player](https://github.com/pablopcsantos/focus-player). Development and builds use GitHub and GitHub Actions. The Microsoft Store product identity remains unchanged.

## Test the application

Open [Actions](https://github.com/pablopcsantos/focus-player/actions/workflows/store.yml), select a completed run on the `main` branch and download the desired artifact (GitHub sign-in is required). Extract the outer ZIP before using its files.

| Artifact | Purpose |
| --- | --- |
| `FocusPlayer-MSIX-LOCAL-TEST` | Install on your test PC. Includes signed MSIX, temporary public certificate, instructions and SHA-256. |
| `FocusPlayer-MSIX-STORE` | Submit to Partner Center. Unsigned MSIX; not directly installable. |
| `FocusPlayer-Store-Art` | 300×300 icon, Full HD/4K 16:9 hero artwork and vector sources for the listing. |
| `FocusPlayer-Source-Preview` | Source preview with launcher and interface capture; requires Python 3.11+ x64 and VLC 3.x x64. |

For MSIX testing, follow `LEIA-ME-TESTE-LOCAL.txt` in the artifact. Trust the public certificate only in **Trusted People (Local Computer)** on the test PC. Do not submit the test package for publication. Both MSIX packages include VLC and the Python/Qt runtime, without separate dependency installation. Error 0x800B010A is expected when opening the Store MSIX before trusted signing.

## Features

- Compact launcher with Open video, Duration, Start and Settings; no mode selector or history.
- Fullscreen, always-on-top playback; returns to the compact window when the session ends.
- Duration (0–240 minutes) is a watched-time goal only; pauses do not count. Zero disables the goal, and reaching it does not end playback.
- Pause confirmation and exact manual transcription of a configurable 40–500-character phrase for early exit, without pasting.
- Settings → Playback controls rewind for the button and Left arrow (1–3600 s, default 10 s) and opening the window at Windows sign-in (MSIX). Use − and + for 0.05× steps.
- Review of watched sections, 0.25–4x speed, 0–200% volume, mute, audio tracks, external subtitles, aspect ratio and frame capture.
- Brazilian Portuguese, Spanish and English. Preferences are stored locally; custom phrases are preserved.

Always-on-top is a visual aid, not a Windows lock. Other applications can run, and security screens or other priority windows may appear above the player. Ctrl+Alt+Del and system recovery remain available.

## Build and publication

The [FocusPlayer - Microsoft Store](.github/workflows/store.yml) workflow runs domain and manifest tests, offscreen Qt interface tests, Windows x64 packaging with PyInstaller onedir and MakeAppx, and signature verification for the test package. It runs on pushes to main or manually via Actions > Run workflow. The production MSIX is preserved before signing a separate copy. No private key is distributed.

The official identity and candidate version `1.0.3.0` are in [store/identity.json](store/identity.json). The app owner confirmed the reserved name `FocusPlayer` (no space), used in both MSIX DisplayName fields and the interface. Only Windows 10/11 Desktop x64 is supported.

**Status:** automated tests and Windows packaging in the visual-identity workflow succeeded. The author reported a successful local Windows test (without specifying every scenario or whether VLC was separately installed). **Publication remains pending:** confirmation of playback without separate VLC, Qt/libVLC and plugin license review, WACK, real screenshots, privacy and Partner Center submission. CI artifacts do not constitute Microsoft approval. See [the publication and testing guide](store/README.md).

## Structure

`modern/` (Qt player, translations and focus rules), `assets/` (icon), `scripts/` (packaging/tests), `store/` (MSIX, identity, listing and local signing), `tests/` and `.github/workflows/` (CI). Former Win32 isolation mechanisms and blocking policies are not part of this implementation. Git history has been preserved.

Documentation (some guides are in Portuguese): [interface](docs/GUI-FOCUS-DARK.md), [Qt code](modern/README.md), [licenses](docs/LICENCAS-E-DISTRIBUICAO.md), [privacy policy](docs/PRIVACIDADE.md).

## Microsoft Store artwork

The executable and MSIX icon use the updated graphite/lime finish. The `FocusPlayer-Store-Art` artifact contains listing PNGs and SVG sources. See [the artwork and screenshot guide](store/ARTES.md). Real screenshots of the installed application are still needed; do not use promotional images as screenshots.


## Certification preparation

[Public privacy policy](https://github.com/pablopcsantos/focus-player/blob/main/docs/PRIVACIDADE.md) · [License review](docs/LICENCAS-E-DISTRIBUICAO.md) · [Certification notes](store/CERTIFICATION-NOTES.md) · [WACK](store/WACK.md). The workflow collects inventory and notices in `FocusPlayer-License-Audit` and attempts optional WACK checks in `FocusPlayer-WACK`. WACK is deprecated; inspect actual reports. Technical review does not authorize redistribution: resolve licensing blockers before submission.

## 👤 Authorship and development

Desktop video playback application independently developed by Pablo Phillipe Cândido dos Santos to support study sessions with fewer distractions through fullscreen playback and early-exit confirmation.

Generative artificial intelligence tools were used to assist development, with the author retaining responsibility for the project's conception, implementation, integration and verification.

Lattes CV: [http://lattes.cnpq.br/9500873674712528](http://lattes.cnpq.br/9500873674712528)
