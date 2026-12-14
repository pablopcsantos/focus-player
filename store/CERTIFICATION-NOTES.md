# Notes for Microsoft Store certification — Focus Player (draft)

This is a full-trust x64 Win32 desktop video player packaged as MSIX. The app does not modify Windows policies, register global keyboard hooks, block Task Manager, or alter the Windows shell.

**How to test:** Start Focus Player, select a local MP4/H.264 video with audio, choose an optional watched-time goal, and select Start. The window expands to fullscreen and remains above ordinary application windows. Play/pause, seek backwards, adjust playback rate and volume, select subtitles, and test normal video completion. The player returns to its compact launch window after the video ends.

**How to end early:** Select End or press Escape. The application displays a full confirmation sentence. Type exactly the displayed sentence in the box (pasting is intentionally disabled), then select End session. The full phrase is shown for each tester and can be changed in Settings before starting a session. The operation is voluntary and is not an OS restriction. Ctrl+Alt+Delete, the Windows security screen and normal system recovery remain accessible.

**Language test:** Open Settings (the sliders icon). Select Portuguese (Brazil), Spanish or English and Save. The UI and default confirmation phrase update. User-defined phrases remain unchanged when switching languages.

**Offline runtime:** The MSIX contains its own Qt and libVLC components. Installing the app must not require installing VLC or running a web-based bootstrapper. All media used for acceptance tests can be stored locally.

**Known limitation:** The always-on-top window is a visual focus aid, not an application-blocking feature. Other programs can run and system windows may appear above Focus Player. The Windows App Certification Kit and real Windows 11 Home playback/installation tests must pass before final submission.

**Other items:** The app does not collect usage telemetry or upload video contents. Persistent settings are local. All bundled third-party licenses, plugin/codec license compatibility, Store policy compliance and accessibility should be independently verified by the publisher before submitting.
