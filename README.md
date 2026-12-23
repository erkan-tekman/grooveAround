# grooveAround

Manual vinyl listening companion for the jukeAround family. Stride 01 · 2026-12-23.

Run the synthetic local web prototype with Python 3.10+ (no dependencies):
```sh
python demo.py
```
Open http://127.0.0.1:8765. No audio is generated and no external listening events are sent.
Test: `python -m unittest discover -s tests -v`.

## Product requirements and boundaries
- crateAround owns album, edition and copy identities, artwork, sides and tracks. Groove it! opens the selected owned vinyl copy.
- Explicit sides (A/B/C/D...) with track IDs, durations and track-level artists. Missing sides must be entered/confirmed in crateAround, never guessed from medium numbers. Missing duration permits manual track selection only.
- Play starts tracking; Stop terminates the current listening attempt and freezes the cursor; Play resumes from that cursor as a new attempt. Selecting a track starts a new attempt. Seek adjusts the cursor without crediting skipped time. Between tracks on the same side, wait 2.5 seconds without accruing listening time or emitting Now Playing; Stop cancels the gap. At the end of a side wait for the user to flip and press the same Play button; final side finishes. Timing is an estimate of physical playback.
- Emit Now Playing on track start, scrobble once per attempt when actual tracked listening meets discAround's existing threshold (duration >30 s, at least half or four minutes). Short/unknown-duration tracks are not scrobbled automatically. Crate history uses one stable UUID per attempt, recording actual tracked seconds. Stop cannot create future scrobbles; earned scrobbles may still be delivered.
- Server owns the timer for multiple web/native clients, independent of browser foreground. Production must serialize mutations, persist session and event outbox atomically and explicitly handle process restart and unknown gaps. No credentials in clients. Retry history idempotently; Last.fm transport ambiguity and reconciliation must be tested.
- Canonical visual system: byte-for-byte discAround static/around.css (blob 76d537b6e7f201d69c241ed3d94f2b8f40de2a2e). Common main-screen layout rules from discAround templates/index.html (blob 3cb5e1af74f34955eece610eb3dbfd56cfee5b0b) are reused verbatim in web/player.css; vinyl-specific overrides follow. Keep title, artist, progress, cover, album metadata and track list in the same order and matching landscape layout.
- Proposed deployment: separate runtime from crateAround; infrastructure and production activation require owner approval.

## Stride 01 status
Implemented deterministic player engine, synthetic web preview and fourteen tests, including the gap and Stop during the gap. The demo is intentionally non-persistent and discards emitted events. Actual crateAround launch, vinyl side metadata, artwork, history delivery, Last.fm delivery, native client, production and physical acceptance remain open. See Issues for implementation and acceptance evidence.
