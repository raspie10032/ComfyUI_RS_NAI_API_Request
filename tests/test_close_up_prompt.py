# SPDX-License-Identifier: GPL-3.0-only
"""Offline tests for the single-face NovelAI prompt."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from ComfyUI_RS_NAI_API_Request.camera_tags import iter_prompt_tags
from ComfyUI_RS_NAI_API_Request.close_up_prompt import refine_close_up_prompt


FACE = (100, 100, 140, 140)


class CloseUpPromptTests(unittest.TestCase):
    def test_uses_single_prefix_without_inventing_a_subject(self):
        for prompt in ("", "close-up, face_focus", "2girls, wide shot", "1girl, 1boy",
                       "3boys, 1other", "multiple_girls, crowd", "two adult women",
                       "6+girls, group photo", "1girl, 1 boy, 1other"):
            with self.subTest(prompt=prompt):
                self.assertEqual(refine_close_up_prompt(prompt, FACE, FACE), "close-up, face focus")

    def test_preserves_single_count_and_identity(self):
        for subject in ("1girl", "1boy", "1other", "1 person", "solo"):
            with self.subTest(subject=subject):
                prompt = f"{subject}, alice (series_a), blue eyes, looking back, artist:example"
                self.assertEqual(refine_close_up_prompt(prompt, FACE, FACE), "close-up, face focus, " + prompt)

    def test_positive_counts_ignore_quotes_and_nonpositive_emphasis(self):
        prompt = '1girl, -1::1boy, full body::, 0::2girls::, "hello, 1boy, sky", “2girls, wide shot”'
        self.assertEqual(refine_close_up_prompt(prompt, FACE, FACE), "close-up, face focus, " + prompt)

    def test_prunes_tags_inside_numeric_and_legacy_groups_without_changing_weights(self):
        prompt = "1.25::1girl, full_body, {brown hair, pants}, blue eyes::, [1boy, grin], -2::glasses::"
        result = refine_close_up_prompt(prompt, FACE, FACE)
        self.assertEqual(list(iter_prompt_tags(result, "NovelAI")), [
            ("close-up", 1.), ("face focus", 1.), ("brown hair", 1.25 * 1.05),
            ("blue eyes", 1.25), ("grin", 1 / 1.05), ("glasses", -2.),
        ])

    def test_drops_empty_groups_and_rebalances_delimiters_on_retained_tags(self):
        prompt = "1.2::2girls, wide shot::, {sky}, [forest], 1.3::pants, blue eyes, shoes::, smile"
        self.assertEqual(refine_close_up_prompt(prompt, FACE, FACE),
                         "close-up, face focus, 1.3::blue eyes::, smile")

    def test_crop_margins_determine_visible_details(self):
        keep = 'eye focus, close-up of her smiling face, soft lighting, white background, "sign, sky, shoes"'
        prompt = f"wide shot, head to toe, close-up of his hands, {keep}, sky, necklace, jacket, pants, shoes"
        for crop, details in (
            (FACE, ""),
            ((100, 100, 140, 156), ", necklace"),
            ((100, 100, 140, 180), ", necklace, jacket"),
            ((50, 100, 160, 260), ", sky, necklace, jacket, pants"),
            ((50, 100, 160, 400), ", sky, necklace, jacket, pants, shoes"),
        ):
            with self.subTest(crop=crop):
                self.assertEqual(refine_close_up_prompt(prompt, FACE, crop), f"close-up, face focus, {keep}{details}")


if __name__ == "__main__":
    unittest.main()
