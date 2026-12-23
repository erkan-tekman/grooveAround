"""Independent vinyl session state machine. No hardware or network I/O."""
from dataclasses import dataclass
from math import isfinite
from time import monotonic, time
from uuid import uuid4


@dataclass(frozen=True)
class Track:
    id: str
    side: str
    title: str
    artist: str
    duration: float | None

    def __post_init__(self):
        if not self.id or not self.side or not self.title:
            raise ValueError("Track ID, side and title are required")
        if self.duration is not None and (not isfinite(self.duration) or self.duration <= 0):
            raise ValueError("Duration must be positive or unknown")


class Player:
    TRACK_GAP = 2.5

    def __init__(self, tracks, *, edition_id, copy_id, clock=monotonic, wall=time):
        self.tracks = tuple(tracks)
        if not self.tracks or len({t.id for t in self.tracks}) != len(self.tracks):
            raise ValueError("Nonempty track list with unique IDs required")
        seen = set()
        previous = None
        for track in self.tracks:
            if track.side != previous:
                if track.side in seen:
                    raise ValueError("Each side must be contiguous")
                seen.add(track.side)
                previous = track.side
        self.edition_id, self.copy_id = edition_id, copy_id
        self.clock, self.wall = clock, wall
        self.index, self.position = 0, 0.0
        self.state = "stopped"
        self.events = []
        self.anchor = None
        self.attempt = None
        self.gap_remaining = 0.0

    @property
    def track(self):
        return self.tracks[self.index]

    def _event(self, kind, **extra):
        self.events.append(dict(kind=kind, edition_id=self.edition_id,
                                copy_id=self.copy_id, track_id=self.track.id,
                                side=self.track.side, title=self.track.title,
                                artist=self.track.artist, duration=self.track.duration,
                                play_id=self.attempt["id"], **extra))

    def _start(self, at, wall):
        self.anchor = at
        self.state = "playing"
        self.gap_remaining = 0.0
        self.attempt = dict(id=str(uuid4()), listened=0.0, started_at=wall, scrobbled=False)
        self._event("now_playing", started_at=wall)

    def _credit(self, seconds):
        self.attempt["listened"] += seconds
        d = self.track.duration
        if d is not None and d > 30 and not self.attempt["scrobbled"]:
            if self.attempt["listened"] >= min(d / 2, 240):
                self.attempt["scrobbled"] = True
                self._event("scrobble", started_at=self.attempt["started_at"])

    def _end(self, wall):
        if self.attempt["listened"] > 0:
            self._event("history", started_at=self.attempt["started_at"],
                        ended_at=max(wall, self.attempt["started_at"]),
                        elapsed_ms=round(self.attempt["listened"] * 1000))
        self.attempt = None
        self.anchor = None

    def tick(self):
        if self.state not in ("playing", "gap"):
            return
        now, wall_now = self.clock(), self.wall()
        delta = max(0.0, now - self.anchor)
        while self.state in ("playing", "gap"):
            if self.state == "gap":
                used = min(delta, self.gap_remaining)
                self.gap_remaining -= used
                delta -= used
                self.anchor = now
                if self.gap_remaining > 0:
                    break
                self._start(now - delta, wall_now - delta)
                if delta == 0:
                    break
            d = self.track.duration
            remaining = float("inf") if d is None else max(0.0, d - self.position)
            used = min(delta, remaining)
            self.position += used
            self._credit(used)
            delta -= used
            if d is None or self.position < d:
                self.anchor = now
                break
            boundary = wall_now - delta
            self._end(boundary)
            if self.index + 1 == len(self.tracks):
                self.state = "finished"
                break
            side = self.track.side
            self.index += 1
            self.position = 0.0
            if self.track.side != side:
                self.state = "flip"
                break  # No elapsed time is carried into the next side.
            self.state = "gap"
            self.gap_remaining = self.TRACK_GAP
            self.anchor = now - delta
            if delta == 0:
                break

    def play(self):
        self.tick()
        if self.state in ("playing", "gap"):
            return
        if self.state == "finished":
            self.index, self.position = 0, 0.0
        self._start(self.clock(), self.wall())

    def stop(self):
        self.tick()
        if self.state == "playing":
            self._end(self.wall())
            self.state = "stopped"
        elif self.state == "gap":
            self.state = "stopped"
            self.gap_remaining = 0.0
            self.anchor = None

    def select(self, track_id):
        index = next((i for i, t in enumerate(self.tracks) if t.id == track_id), None)
        if index is None:
            raise ValueError("Unknown track")
        self.stop()
        self.index, self.position = index, 0.0
        self._start(self.clock(), self.wall())

    def seek(self, position):
        if not isfinite(position) or position < 0:
            raise ValueError("Invalid position")
        self.tick()
        if self.state not in ("playing", "stopped"):
            raise ValueError("Select a track or start the side first")
        d = self.track.duration
        if d is None or position >= d:
            raise ValueError("Position must be within a track of known duration")
        self.position = position  # Do not credit skipped seconds as listened.
        if self.state == "playing":
            self.anchor = self.clock()

    def status(self):
        self.tick()
        return dict(state=self.state, track_id=self.track.id, side=self.track.side,
                    position=self.position, duration=self.track.duration, gap_remaining=self.gap_remaining,
                    play_label="Play Side " + self.track.side if self.state == "flip" else
                    "Play Again" if self.state == "finished" else "Play")

    def drain(self):
        """Caller must persist returned events before acknowledging them in production."""
        events, self.events = self.events, []
        return events
