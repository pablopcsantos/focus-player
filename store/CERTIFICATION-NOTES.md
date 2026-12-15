# Notes for Microsoft Store certification (copy into Partner Center)

Focus Player is a packaged classic desktop video player for x64 Windows 10 build 19041 or newer and Windows 11. No login, subscription, activation, separate VLC installation or web bootstrapper is required. The restricted runFullTrust capability is used for the classic Python/PySide6 executable and native libVLC libraries. The app does not request administrator privileges, install services, change Windows policies or intercept global keyboard input.

Test with a short local MP4 video containing audio (e.g. a self-created clip). No credentials are required.

1. Launch Focus Player. Open a local video, set Duration to 0 (no goal) or 1 minute, and select Start.
2. Playback opens fullscreen above ordinary windows. Test audio, volume, mute, speed, backwards seeking and return to viewed material. Skipping ahead of viewed content is intentionally limited. Pause requests confirmation; pauses do not count toward the goal. Reaching the goal does not end playback.
3. Select End or press Escape. The confirmation sentence is displayed in full; type it manually, as paste is intentionally disabled. Confirm exit and observe the compact launcher. Let a short video finish naturally: no phrase is required.
4. In Settings select English, Spanish or Brazilian Portuguese and save. Interface and default phrase change; a custom phrase is retained. Restart and check local preferences.
5. With suitable media, test audio/subtitle tracks, a local SRT file, aspect ratio and snapshot (saved to Pictures/FocusPlayer).
6. Test offline with no separately installed VLC; the runtime is bundled.

Always-on-top is a voluntary visual focus aid, not an OS lock. Other programs keep running; security screens and system recovery remain available. Ctrl+Alt+Delete is not intercepted. No efficacy claims or first-party telemetry are implemented.

Privacy policy: https://github.com/pablopcsantos/focus-player/blob/main/docs/PRIVACIDADE.md
