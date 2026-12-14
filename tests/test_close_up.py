# SPDX-License-Identifier: GPL-3.0-only
"""Offline portrait selection, output routing and NovelAI payload tests."""
import base64
import io
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest import mock

from PIL import Image
import torch

import test_detailer as fixtures
from ComfyUI_RS_NAI_API_Request import detailer, nai_api
from ComfyUI_RS_NAI_API_Request.combined_detailer import NAIMultiCharacterDetailer
from ComfyUI_RS_NAI_API_Request.detector_bundle import DetectionBundle
from ComfyUI_RS_NAI_API_Request.metadata import inspect_metadata


def decode_image(encoded):
    return Image.open(io.BytesIO(base64.b64decode(encoded)))


class CloseUpTests(unittest.TestCase):
    def setUp(self):
        self.pipeline = fixtures.PipelineTests()
        self.pipeline.setUp()
        self.addCleanup(self.pipeline.doCleanups)
        self.post = self.pipeline.post
        self.payloads = self.pipeline.payloads
        self.detector = self.pipeline.detector
        self.right, self.left = self.pipeline.segs  # Detector intentionally returns right first.
        self.right.confidence, self.left.confidence = .95, .73
        self.image = self.pipeline.image
        self.image[:, :, :64, 0] = 1
        self.image[:, :, 64:, 1] = 1
        self.original = self.image.clone()
        self.blocker = mock.Mock(return_value=object())
        mock.patch.dict(sys.modules, {
            "comfy_execution.graph": SimpleNamespace(ExecutionBlocker=self.blocker)
        }).start()
        mock.patch.object(nai_api._session, "request", side_effect=AssertionError("unexpected HTTP")).start()

    def run_node(self, **overrides):
        options = dict(image=self.image, detectors=DetectionBundle(bbox_detector=self.detector),
                       prompt="2girls, full body, smile", negative_prompt="bad quality",
                       model="NAI Diffusion V5 Full", seed=42, strength=.35,
                       close_up_mode="highest_confidence", close_up_width=512, close_up_height=640,
                       crop_factor=1.5, limit_opus_free=False)
        options.update(overrides)
        image, mask, report, portraits = NAIMultiCharacterDetailer().detail(**options)
        if options["close_up_mode"] != "off":
            self.assertTrue(torch.equal(image, self.original))
            self.assertEqual(mask.shape, self.original.shape)
            self.assertEqual(torch.count_nonzero(mask).item(), 0)
        return json.loads(report), portraits

    def test_schema_appends_optional_close_up_and_preserves_default_correction(self):
        self.assertEqual(NAIMultiCharacterDetailer.RETURN_NAMES,
                         ("image", "mask_visualization", "matching_report", "close_up"))
        self.assertEqual(NAIMultiCharacterDetailer.RETURN_TYPES, ("IMAGE", "IMAGE", "STRING", "IMAGE"))
        fields = NAIMultiCharacterDetailer.INPUT_TYPES()["optional"]
        self.assertEqual(set(fields["close_up_mode"][0]), {"off", "highest_confidence", "all"})
        self.assertEqual(fields["close_up_mode"][1]["default"], "off")
        self.assertTrue(fields["close_up_refine_prompt"][1]["default"])
        self.assertEqual(fields["noise"][1]["default"], 0)
        for key in ("close_up_width", "close_up_height"):
            self.assertEqual((fields[key][1]["default"], fields[key][1]["step"]), (1024, 64))
        report, portraits = self.run_node(close_up_mode="off", detail_mode="first")
        self.assertEqual(report[0]["status"], "edited")
        self.assertEqual(self.payloads[0]["action"], "infill")
        self.blocker.assert_called_once_with(None)
        self.assertIs(portraits, self.blocker.return_value)

    def test_highest_scans_beyond_region_limit_and_sends_only_winning_crop(self):
        self.pipeline.segs.reverse()  # Winner now last in detector order and spatial order.
        report, portraits = self.run_node(max_regions=1, bbox_threshold=.62, noise=.18, steps=33)
        self.assertEqual(self.detector.detect.call_args.args[1], .62)
        self.assertEqual([item["status"] for item in report], ["skipped", "close_up"])
        self.assertEqual([item["detector_confidence"] for item in report], [.73, .95])
        self.assertEqual(report[1]["close_up_index"], 1)
        self.assertEqual(tuple(portraits.shape), (1, 640, 512, 3))
        self.post.assert_called_once()
        self.assertFalse(self.post.call_args.kwargs["limit_opus_free"])
        payload, = self.payloads
        self.assertEqual((payload["action"], payload["model"]), ("img2img", "nai-diffusion-5-full"))
        self.assertEqual(payload["input"], "close-up, face focus, smile")
        params = payload["parameters"]
        self.assertNotIn("mask", params)
        self.assertNotIn("inpaintImg2ImgStrength", params)
        self.assertEqual((params["seed"], params["extra_noise_seed"]), (42, 42))
        self.assertEqual((params["strength"], params["noise"], params["steps"]), (.35, .18, 33))
        with decode_image(params["image"]) as crop:
            self.assertEqual(crop.size, (512, 640))
            self.assertEqual(crop.getpixel((256, 320))[:3], (0, 255, 0))

    def test_ties_choose_left_and_refinement_can_be_disabled(self):
        self.left.confidence = self.right.confidence
        report, _ = self.run_node(close_up_refine_prompt=False)
        self.assertEqual([item["status"] for item in report], ["close_up", "skipped"])
        self.assertEqual(self.payloads[0]["input"], "2girls, full body, smile")
        self.post.assert_called_once()

    def test_wide_face_at_edge_keeps_aspect_and_excludes_neighbor(self):
        # Square crop at the right edge needs padding for a 1:2 portrait.
        self.right.bbox = (64, 0, 128, 64)
        self.image[:, 20:44, 84:108, 2] = 1
        self.original = self.image.clone()
        self.run_node(close_up_width=256, close_up_height=512)
        with decode_image(self.payloads[0]["parameters"]["image"]) as crop:
            self.assertEqual(crop.getchannel("R").getextrema(), (0, 0))
            marker = crop.getchannel("B").point(lambda x: 255 if x > 127 else 0)
            left, top, right, bottom = marker.getbbox()
            self.assertEqual((right - left, bottom - top), (96, 96))

    def test_highest_requires_confidence_and_ignores_invalid_scores(self):
        del self.left.confidence, self.right.confidence
        with self.assertRaisesRegex(ValueError, "(?i)confidence"):
            self.run_node()
        self.post.assert_not_called()
        self.right.confidence = float("nan")
        self.left.confidence = .69
        report, _ = self.run_node()
        selected, = [r for r in report if r["status"] == "close_up"]
        self.assertEqual(selected["bbox"], list(self.left.bbox))
        self.assertEqual(selected["detector_confidence"], .69)
        self.post.assert_called_once()

    def test_all_is_spatial_even_with_detail_mode_first_and_caps_requests(self):
        report, portraits = self.run_node(close_up_mode="all", detail_mode="first", max_regions=1)
        self.assertEqual([r["status"] for r in report], ["close_up", "skipped"])
        self.assertEqual(report[0]["bbox"], list(self.left.bbox))
        self.assertEqual(portraits.shape[0], 1)
        self.post.assert_called_once()

    def test_all_rejects_invalid_confidence_before_spending_requests(self):
        self.left.confidence = float("nan")
        self.right.confidence = 1.1
        with self.assertRaisesRegex(ValueError, "confidence"):
            self.run_node(close_up_mode="all")
        self.post.assert_not_called()
        self.right.confidence = .8
        report, portraits = self.run_node(close_up_mode="all")
        self.assertEqual([r["detector_confidence"] for r in report], [.8])
        self.assertEqual(portraits.shape[0], 1)
        self.post.assert_called_once()

    def test_segm_boxes_ignore_masks_and_filter_invalid_and_low_confidence_detections(self):
        self.pipeline.segs.append(SimpleNamespace(bbox=(10, 3, 10, 25), confidence=.99))
        self.right.confidence = torch.tensor([.95])
        unused = SimpleNamespace(detect=mock.Mock(side_effect=AssertionError("secondary detection")))
        bundle = DetectionBundle(self.detector, unused, object(), unused)
        with mock.patch.object(fixtures.FakeSAM, "__init__", side_effect=AssertionError("SAM")):
            report, portraits = self.run_node(detectors=bundle, close_up_mode="all", bbox_threshold=.8)
        self.assertEqual([r["bbox"] for r in report], [list(self.right.bbox)])
        self.assertEqual(portraits.shape[0], 1)
        self.post.assert_called_once()
        unused.detect.assert_not_called()

    def test_matched_count_and_weights_survive_group_count_cleanup(self):
        characters = fixtures.characters()
        characters[0].prompt = "1girl, blonde hair"
        characters[1].prompt = "1.2::1boy, black hair::"
        tagger = SimpleNamespace(score=mock.Mock(return_value=[
            {"blonde_hair": .99}, {"black_hair": .99}]))
        self.run_node(close_up_mode="all", matching_mode="wd14", tagger=tagger,
                      characterPrompts=characters, prompt="2girls, 1boy, wide shot, smile")
        self.assertEqual([p["input"] for p in self.payloads], [
            "close-up, face focus, smile, 1girl, blonde hair",
            "close-up, face focus, smile, 1.2::1boy, black hair::",
        ])

    def test_all_omits_ambiguous_faces_from_output_batch(self):
        tagger = SimpleNamespace(score=mock.Mock(side_effect=[
            [{"blonde_hair": .8, "black_hair": .8}, {"black_hair": .99}], [{}]]))
        report, portraits = self.run_node(close_up_mode="all", matching_mode="wd14",
                                          characterPrompts=fixtures.characters(), tagger=tagger)
        self.assertEqual([r["status"] for r in report], ["skipped", "close_up"])
        self.assertEqual(report[1]["close_up_index"], 1)
        self.assertEqual(portraits.shape[0], 1)
        self.assertIn("bob (series_b)", self.payloads[0]["input"])
        self.post.assert_called_once()

    def test_all_matches_each_face_once_and_saves_portraits_in_batch_order(self):
        tagger = SimpleNamespace(score=mock.Mock(return_value=[
            {"blonde_hair": .99, "invented_tag": 1}, {"black_hair": .85, "invented_tag": 1}]))
        characters = fixtures.characters()
        report, portraits = self.run_node(close_up_mode="all", detail_mode="first",
                                          matching_mode="wd14", characterPrompts=characters, tagger=tagger)
        tagger.score.assert_called_once()
        self.assertEqual([r["status"] for r in report], ["close_up", "close_up"])
        self.assertEqual([r["close_up_index"] for r in report], [1, 2])
        self.assertEqual([r["score"] for r in report], [.99, .85])
        self.assertEqual([r["detector_confidence"] for r in report], [.73, .95])
        self.assertEqual(tuple(portraits.shape), (2, 640, 512, 3))
        self.assertEqual(portraits[:, 0, 0].tolist(), [[1, 0, 0], [0, 0, 1]])
        self.assertEqual(self.post.call_count, 2)
        self.assertEqual([p["parameters"]["seed"] for p in self.payloads], [42, 43])
        for payload, character in zip(self.payloads, characters):
            self.assertEqual(payload["input"], "close-up, face focus, smile, " + character.prompt)
            self.assertEqual(payload["parameters"]["negative_prompt"], "bad quality, " + character.uc)
            self.assertNotIn("invented_tag", json.dumps(payload))
        files = list(Path(self.pipeline.temp.name).rglob("*.png"))
        self.assertEqual(len(files), 2)
        saved_indices = []
        for path in files:
            self.assertEqual(path.parts[-3:-1], ("NAI_autosave", "close_up"))
            with Image.open(path) as saved:
                self.assertEqual(saved.size, (512, 640))
                record = inspect_metadata(saved)["record"]
            index = record["close_up"]["close_up_index"]
            saved_indices.append(index)
            request = record["request"]
            self.assertEqual(request["action"], "img2img")
            self.assertNotIn("image", request["parameters"])
            self.assertEqual(request["input"], self.payloads[index - 1]["input"])
        self.assertCountEqual(saved_indices, [1, 2])

    def test_highest_ambiguous_does_not_fall_back_to_another_face(self):
        def score(images):
            self.assertEqual(len(images), 1)
            image, = images
            self.assertEqual(image.getpixel((image.width // 2, image.height // 2))[:3], (0, 255, 0))
            return [{"blonde_hair": .9, "black_hair": .9}]

        tagger = SimpleNamespace(score=mock.Mock(side_effect=score))
        with mock.patch.object(detailer, "get_nai_token", side_effect=AssertionError("token")):
            report, portraits = self.run_node(matching_mode="wd14", characterPrompts=fixtures.characters(),
                                              tagger=tagger)
        self.assertEqual([r["status"] for r in report], ["skipped", "skipped"])
        self.assertTrue(report[1]["tight_crop_retried"])
        self.assertEqual(tagger.score.call_count, 2)
        self.post.assert_not_called()
        self.assertIs(portraits, self.blocker.return_value)

    def test_no_detections_blocks_portraits_without_reading_token(self):
        self.detector.detect.return_value = ((64, 128), [])
        with mock.patch.object(detailer, "get_nai_token", side_effect=AssertionError("token")):
            for mode in ("highest_confidence", "all"):
                report, portraits = self.run_node(close_up_mode=mode)
                self.assertEqual(report["status"], "no_detections")
                self.assertIs(portraits, self.blocker.return_value)
        self.post.assert_not_called()

    def test_protected_uses_focused_infill_with_full_resolution_white_mask(self):
        report, portraits = self.run_node(limit_opus_free=True, steps=50, noise=.65, close_up_height=1024)
        self.post.assert_called_once()
        self.assertTrue(self.post.call_args.kwargs["limit_opus_free"])
        self.assertTrue(self.post.call_args.kwargs["allow_opus_focused_inpaint"])
        payload, = self.payloads
        self.assertEqual((payload["action"], payload["model"]), ("infill", "nai-diffusion-5-full-inpainting"))
        nai_api.validate_opus_free_request(payload, allow_opus_focused_inpaint=True)
        params = payload["parameters"]
        self.assertEqual((params["steps"], params["noise"], params["inpaintImg2ImgStrength"]), (28, 0, .35))
        self.assertEqual(params["img2img"], {"strength": .35, "color_correct": True})
        self.assertEqual(tuple(portraits.shape), (1, 1024, 512, 3))
        self.assertEqual(report[1]["mask_source"], "full_crop")
        self.assertEqual(report[1]["action"], "infill")
        self.assertEqual(report[1]["seed"], params["seed"])
        self.assertEqual(report[1]["sample_size"], [512, 1024])
        with decode_image(params["mask"]) as mask:
            self.assertEqual(mask.size, (512, 1024))
            self.assertEqual(mask.mode, "L")
            self.assertEqual(mask.getextrema(), (255, 255))

    def test_protected_blocks_full_image_oversized_sides_and_references_before_post(self):
        with mock.patch.object(detailer, "get_nai_token", side_effect=AssertionError("token")):
            for options in (dict(references=[object()]), dict(vibes=[object()]),
                            dict(close_up_width=1088), dict(close_up_height=1088)):
                with self.subTest(options=options), self.assertRaises((RuntimeError, ValueError)):
                    self.run_node(limit_opus_free=True, **options)
            self.right.bbox = self.right.crop_region = (0, 0, 128, 64)
            with self.assertRaises(RuntimeError):
                # The invalid second region must also block the first request.
                self.run_node(limit_opus_free=True, close_up_width=1024, close_up_height=512,
                              close_up_mode="all")
        self.post.assert_not_called()

    def test_failed_opus_check_never_retries_as_ordinary_img2img(self):
        self.post.side_effect = RuntimeError("Opus allowance exhausted")
        with self.assertRaisesRegex(RuntimeError, "Opus allowance"):
            self.run_node(limit_opus_free=True)
        self.post.assert_called_once()
        self.assertEqual(self.post.call_args.args[1]["action"], "infill")

    def test_v5_precise_reference_follows_the_close_up_request_type(self):
        from ComfyUI_RS_NAI_API_Request.references import NAIPreciseReference
        refs, = NAIPreciseReference().build(self.image, reference_type="outfit")
        with mock.patch.object(detailer, "get_nai_token", side_effect=AssertionError("token")):
            with self.assertRaises(RuntimeError):
                self.run_node(references=refs, limit_opus_free=True)
            with self.assertRaises(ValueError):
                self.run_node(references=refs, close_up_mode="off")
        self.post.assert_not_called()
        self.run_node(references=refs, limit_opus_free=False)
        payload, = self.payloads
        self.assertEqual(payload["action"], "img2img")
        description, = payload["parameters"]["director_reference_descriptions"]
        self.assertEqual(description["caption"]["base_caption"], "costume")

    def test_invalid_options_fail_before_any_request(self):
        for options in (dict(close_up_mode="first"), dict(close_up_width=513), dict(close_up_height=0),
                        dict(max_regions=0), dict(noise=float("nan")), dict(strength=1.1)):
            with self.subTest(options=options), self.assertRaises(ValueError):
                self.run_node(**options)
        self.post.assert_not_called()


if __name__ == "__main__":
    unittest.main()
