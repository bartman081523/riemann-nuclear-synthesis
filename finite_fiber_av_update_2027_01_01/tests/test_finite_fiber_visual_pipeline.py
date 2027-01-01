"""Visual pipeline regression checks; no device work or music rendering."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import importlib.util
import numpy as np
from render_finite_fiber import build_master_overlays as hud
from render_finite_fiber import build_fast_loops as loops

if importlib.util.find_spec("moderngl"):
    from render_finite_fiber import render_finite_fiber_proto as render
else:
    render = None


class TestGeometry(unittest.TestCase):
    @unittest.skipIf(render is None, "optional moderngl renderer not installed")
    def test_projector_modes_are_stable_and_exact(self):
        for q in (3, 5, 7, 11, 13):
            basis = render._act3_modes(q)
            self.assertTrue(np.allclose(basis.T @ basis, np.eye(q)))
            u, w = render.build_weil_operators(q)
            for a in (0., .1, .5, .99, 1.):
                m = (1-a)*u + a*w
                expected = np.array([1., 1.] + [1-a]*(q-2))
                self.assertTrue(np.allclose(np.linalg.svd(m, compute_uv=False), expected))
                self.assertTrue(np.allclose(basis.T @ m @ m.conj().T @ basis, np.diag(expected**2)))
        self.assertEqual(len(render.build_act3_geometry(13,1.)), 2 * 511)

    @unittest.skipIf(render is None, "optional moderngl renderer not installed")
    def test_raw_qpe_counts_and_manifest_provenance(self):
        for chip in ("fez","kingston"):
            d = render.load_qpu_backend_data(None,chip)
            self.assertIn("input_sha256",d)
            self.assertAlmostEqual(d["bins_base"].sum(),1)
            self.assertAlmostEqual(d["bins_mit"].sum(),1)
            self.assertIn("illustrative",d["markov_source"])
            self.assertAlmostEqual(sum(d["bins_markov"][i] for i in render.QPE31_PEAK_BINS),d["markov_exact5"])

    @unittest.skipIf(render is None, "optional moderngl renderer not installed")
    def test_invalid_data_rejected(self):
        for counts in ({}, {"00000":-1}, {"111111":1}, {"0":float("nan")}):
            with self.assertRaises(ValueError):
                render._counts_to_32bins(counts)
        with TemporaryDirectory() as td:
            p = Path(td)/"invalid.json"
            p.write_text("{}")
            with self.assertRaises(ValueError):
                render.load_qpu_backend_data(str(p),"fez")

    @unittest.skipIf(render is None, "optional moderngl renderer not installed")
    def test_portable_rgb_and_cached_path(self):
        raw = np.array([0.,.5,1.,2.,-1.,np.nan],dtype=np.float16).tobytes()
        got = np.frombuffer(render._rgbf16_to_rgb48(raw),dtype="<u2").tolist()
        self.assertEqual(got,[0,32768,65535,65535,0,0])
        path = render._act5_partial_sums(53)
        self.assertIs(path,render._act5_partial_sums(53))
        self.assertLessEqual(np.abs(path[:,-1]).max(),1.+1e-12)


class TestVisualOutputContracts(unittest.TestCase):
    def test_hud_uses_correct_probability_and_register_labels(self):
        h = "\n".join(hud.build_act_beats(6))
        self.assertIn("N = 31",h)
        self.assertIn("5/32",h)
        self.assertNotIn("31 Qubits",h)
        self.assertNotIn("31 qubits",h)
        h5 = "\n".join(hud.build_act_beats(5))
        self.assertIn("bound 1",h5)

    def test_malformed_subtitles_fail(self):
        with TemporaryDirectory() as td:
            p=Path(td)/"bad.srt"
            p.write_text("1\n00:00:02,000 --> 00:00:01,000\nInvalid")
            with self.assertRaises(ValueError):
                hud.parse_srt(p)

    def test_audio_crossfade_offsets_are_sample_accurate(self):
        filters=[]
        self.assertEqual(loops._aligned_audio_mix(filters,[1.,1.,1.],.2),"[amix]")
        self.assertIn("adelay=38400S:all=1",filters[1])
        self.assertIn("adelay=76800S:all=1",filters[2])
        self.assertIn("normalize=0",filters[-1])

class TestIntegratedExperience(unittest.TestCase):
    @unittest.skipIf(render is None, "optional moderngl renderer not installed")
    def test_audio_and_visual_use_same_measured_counts(self):
        from render_finite_fiber import synth_finite_fiber_audio as audio
        from render_finite_fiber.exp089_counts import decode_counts
        for chip in ("fez", "kingston"):
            audio_data = audio.load_qpu_audio_data(None, chip)
            visual_data = render.load_qpu_backend_data(None, chip)
            self.assertEqual(audio_data["input_sha256"], visual_data["input_sha256"])
            self.assertEqual(audio_data["markov_exact5"], visual_data["markov_exact5"])
            for suffix in ("base", "mit"):
                self.assertEqual(audio_data[f"{suffix}_exact5"], visual_data[f"raw_{suffix}_exact5"])
                self.assertAlmostEqual(audio_data[f"{suffix}_exact5"],
                    sum(visual_data[f"bins_{suffix}"][i] for i in render.QPE31_PEAK_BINS))
        self.assertEqual(decode_counts({"10": 3, "00110": 1}, 5)[10],3)
        with self.assertRaises(ValueError):
            decode_counts({"6": 3, "00110": 1}, 5)

    def test_master_editorial_captions_keep_evidence_scope(self):
        p = Path(hud.BASE_DIR)
        opening = (p / "overlays_acts1_2_en.srt").read_text()
        later = (p / "overlays_acts3_6_verified_en.srt").read_text()
        german = (p / "overlays_acts3_6_verified.srt").read_text()
        self.assertIn("RH conjectures all nontrivial zeros", opening)
        self.assertIn("298 tracked assumptions", opening)
        self.assertIn("5/32", later)
        self.assertNotIn("Uniform 1/32", later)
        self.assertNotIn("über 1/32", german)
        self.assertIn("0.7103 → 0.6080", german)
        from render_finite_fiber import build_unified_lesson_video as lesson
        side = "\n".join(lesson.write_side_scale_events(4, 40, 4, 95))
        self.assertIn("EXP 063", side)
        self.assertIn("q=31 QPU", side)
