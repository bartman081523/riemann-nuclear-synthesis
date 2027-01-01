"""Finite Fiber editorial/data contract checks, no audio or music synthesis."""
from pathlib import Path
import math
import tempfile
import unittest
import subprocess
import shutil
import numpy as np
from render_finite_fiber import synth_finite_fiber_audio as audio
from render_finite_fiber import build_unified_lesson_video as lesson


class ExperienceContracts(unittest.TestCase):
    def test_exact_five_archived_counts(self):
        for backend, expected in (("fez", (.17075, .192)), ("kingston", (.2085, .25975))):
            d = audio.load_qpu_audio_data(None, backend)
            self.assertEqual((d["base_exact5"], d["mit_exact5"]), expected)
            self.assertGreater(d["mit_exact5"], 5 / 32)
        self.assertAlmostEqual(audio._counts_to_exact5({"00110": 3, "10": 1}), .75)

    def test_invalid_archive_never_silent_fallback(self):
        with self.assertRaises(FileNotFoundError):
            audio.load_qpu_audio_data("/nonexistent/exp089.json", "fez")
        for counts in ({}, {"33": 2}, {"00000": -1}, {"00000": float("nan")}):
            with self.assertRaises(ValueError):
                audio._counts_to_exact5(counts)

    def test_narration_scope_and_beat_schedules(self):
        lesson.audit_no_camera_language()
        text = lesson.review_script()
        self.assertNotIn("thirty-one-qubit", text)
        self.assertIn("two hundred ninety-eight tracked assumptions", text)
        self.assertIn("synthetic hiss", text.lower())
        for act in lesson.ACTS:
            starts = [beat["start"] for beat in act["master_beats"]]
            self.assertEqual(starts, sorted(set(starts)))
            self.assertLess(starts[-1], audio.ACT_FULL_DURATIONS[act["n"]])

    def test_tts_budget_fails_closed(self):
        self.assertEqual(lesson.checked_tts_duration(2.0, 3.0, Path("sample")), 2.0)
        for actual in [4.0, math.nan, 0]:
            with self.assertRaises(ValueError):
                lesson.checked_tts_duration(actual, 3.0, Path("sample"))

    def test_cues_remain_inside_speech(self):
        cues = lesson.make_cues_narr("short line one two three four five six", 1.0, 0.12, max_chars=8)
        self.assertGreater(len(cues), 1)
        self.assertAlmostEqual(cues[0]["start"], 1.)
        self.assertAlmostEqual(cues[-1]["end"], 1.12)
        for i, cue in enumerate(cues):
            self.assertGreater(cue["end"], cue["start"])
            if i:
                self.assertGreaterEqual(cue["start"], cues[i-1]["end"])

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg unavailable")
    def test_read_ffmpeg_extensible_float_wav(self):
        with tempfile.TemporaryDirectory() as work:
            wav = Path(work) / "silent.wav"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                            "anullsrc=r=48000:cl=stereo", "-t", "0.05",
                            "-c:a", "pcm_f32le", str(wav)], check=True)
            sr, samples = lesson.read_wav_f32(wav)
            self.assertEqual(sr, 48000)
            self.assertEqual(samples.shape, (2400, 2))
            self.assertTrue(np.all(samples == 0))
