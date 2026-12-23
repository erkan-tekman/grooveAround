import unittest
from player import Player, Track


class Clock:
    t = 0
    def monotonic(self): return self.t
    def wall(self): return 1_800_000_000 + self.t


class VinylTest(unittest.TestCase):
    def setUp(self):
        self.c = Clock()
        self.p = Player([Track("1", "A", "One", "Artist", 100),
                         Track("2", "A", "Two", "Artist", 40),
                         Track("3", "B", "Three", "Artist", 60),
                         Track("4", "C", "Four", "Artist", None)],
                        edition_id="ed", copy_id="copy",
                        clock=self.c.monotonic, wall=self.c.wall)
    def advance(self, t):
        self.c.t += t
        return self.p.status()
    def kinds(self):
        return [e["kind"] for e in self.p.drain()]
    def test_stop_before_threshold(self):
        self.p.play()
        self.advance(49)
        self.p.stop()
        self.advance(300)
        self.assertEqual(self.kinds(), ["now_playing", "history"])
    def test_stop_after_threshold_no_duplicate(self):
        self.p.play()
        self.advance(50)
        self.advance(10)
        self.p.stop()
        self.advance(300)
        self.assertEqual(self.kinds(), ["now_playing", "scrobble", "history"])
    def test_side_end_waits_for_flip(self):
        self.p.play()
        s = self.advance(400)
        self.assertEqual((s["state"], s["side"], s["position"]), ("flip", "B", 0))
        self.assertEqual(s["play_label"], "Play Side B")
        self.assertEqual(self.kinds(), ["now_playing", "scrobble", "history",
                                        "now_playing", "scrobble", "history"])
        self.advance(100)
        self.p.play()
        self.assertEqual(self.advance(1)["position"], 1)
    def test_track_selection_terminates_old_attempt(self):
        self.p.play()
        self.advance(10)
        self.p.select("3")
        self.assertEqual(self.advance(1)["track_id"], "3")
        self.assertEqual(self.kinds(), ["now_playing", "history", "now_playing"])
    def test_seek_does_not_credit_skipped_time(self):
        self.p.play()
        self.p.seek(95)
        self.assertEqual(self.advance(5)["track_id"], "2")
        self.assertEqual(self.kinds(), ["now_playing", "history"])
        self.assertEqual(self.advance(2.5)["state"], "playing")
        self.assertEqual(self.kinds(), ["now_playing"])
    def test_gap_excludes_listening_and_delays_now_playing(self):
        self.p.play()
        s=self.advance(100)
        self.assertEqual((s["state"],s["track_id"],s["gap_remaining"]),("gap","2",2.5))
        self.assertEqual(self.kinds(),["now_playing","scrobble","history"])
        self.assertEqual(self.advance(2)["state"],"gap")
        self.assertEqual(self.kinds(),[])
        self.assertEqual(self.advance(1)["position"],0.5)
        self.assertEqual(self.kinds(),["now_playing"])
        self.advance(19)
        self.assertEqual(self.kinds(),[])
        self.advance(0.5)
        self.assertEqual(self.kinds(),["scrobble"])

    def test_stop_during_gap_prevents_next_track(self):
        self.p.play()
        self.advance(101)
        self.p.stop()
        self.assertEqual(self.advance(100)["state"],"stopped")
        self.assertEqual(self.kinds(),["now_playing","scrobble","history"])
        self.p.play()
        self.assertEqual(self.p.status()["track_id"],"2")
        self.assertEqual(self.kinds(),["now_playing"])

    def test_unknown_duration_waits_for_manual_selection(self):
        self.p.select("4")
        self.assertEqual(self.advance(1000)["track_id"], "4")
        self.p.stop()
        self.assertEqual(self.kinds(), ["now_playing", "history"])
    def test_repeated_play_is_noop(self):
        self.p.play()
        self.p.play()
        self.assertEqual(self.kinds(), ["now_playing"])
    def test_multiple_side_transitions_require_play(self):
        self.p.select("3")
        self.assertEqual(self.advance(70)["play_label"], "Play Side C")
        self.p.play()
        self.assertEqual(self.advance(1)["track_id"], "4")
    def test_short_track_not_scrobbled(self):
        p = Player([Track("s","A","Short","Artist",30)],edition_id="e",copy_id="c",
                   clock=self.c.monotonic,wall=self.c.wall)
        p.play(); self.c.t += 30; p.tick()
        self.assertEqual([e["kind"] for e in p.drain()], ["now_playing", "history"])
    def test_final_side_finishes_and_replays(self):
        p = Player([Track("s","A","One","Artist",40)],edition_id="e",copy_id="c",
                   clock=self.c.monotonic,wall=self.c.wall)
        p.play(); self.c.t += 40
        self.assertEqual(p.status()["state"], "finished")
        p.play()
        self.assertEqual(p.status()["position"], 0)


if __name__ == "__main__":
    unittest.main()
