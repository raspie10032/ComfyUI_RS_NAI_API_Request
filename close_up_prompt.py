# SPDX-License-Identifier: GPL-3.0-only
"""Adapt a matched NovelAI positive prompt to a single face crop."""
import re

from .camera_prompt import _normalize, _PROTECTED_QUOTE, _QUOTED
from .camera_tags import _native_tags
from .camera_visibility import (
    _BODY_FRAMING, _FRAMING_PHRASE, _HEAD_FRAMING, _SPECIAL_CROP, _WIDE_FRAMING,
)
from .local_bridge import _TOKENS


_PREFIX = "close-up, face focus"
_FRAMING = (_HEAD_FRAMING | _BODY_FRAMING | _WIDE_FRAMING | _SPECIAL_CROP) - {
    "head and shoulders", "shoulder up", "eye focus", "eyes focus", "eyes only", "mouth focus",
    "body out of frame",
} | {
    "full length", "full length portrait", "head to toe", "establishing shot",
    "scenery", "landscape", "panorama", "expansive view",
    "group photo", "group portrait", "group shot", "crowd", "duo", "trio",
}
_OFF_FACE_FOCUS = re.compile(
    r"(?:(?:the|her|his|their) )?(?:hands?|feet|legs?|knees?|torso|back|whole body|full body)"
)
_COUNT = re.compile(
    r"(\d+\+?|one|two|three|four|five|six|seven|eight|nine|ten|multiple|several|many)"
    r" ?(?:adult )?(girls?|boys?|others?|people|persons?|characters?|women|woman|men|man)"
)
_NECKLINE = {
    "bare neck", "cleavage", "collarbone", "collarbones", "covered neck", "open collar",
    "turtleneck", "low neckline", "high neckline",
}
_SHOULDERS = {
    "bare shoulders", "off shoulder", "off shoulders", "shoulder cutout", "head and shoulders", "shoulder up",
    "upper back", "back visible", "visible back", "near shoulder visible", "backs of shoulders",
    "back of shoulders", "backs of the shoulders", "tops of shoulders", "tops of the shoulders",
    "top of near shoulder", "shoulders from above", "front of torso", "front of the torso",
    "side of torso", "side of the torso", "back of torso", "back of the torso",
}
_TORSO = {
    "bare back", "bust", "flat chest", "large breasts", "medium breasts", "small breasts",
    "sideboob", "underboob", "midriff", "bare midriff", "navel", "open clothes",
    "arms crossed", "crossed arms", "arms at sides", "arms behind back", "hands on hips",
    "hand on hip", "t pose", "a pose", "foreshortened body outline",
}
_LOWER_BODY = {
    "bent knees", "crossed legs", "spread legs", "legs apart", "thigh gap", "bare legs",
    "squatting", "kneeling", "standing", "sitting", "walking", "running", "jumping",
    "standing on one leg", "leaning forward", "leaning back",
}
_FEET = {"bare feet", "tiptoes", "standing on tiptoes", "toes", "soles"}
_SCENERY = {
    "outdoors", "indoors", "inside", "outside", "sky", "clouds", "cloudy sky", "night sky",
    "blue sky", "ocean", "sea", "water", "waves", "beach", "forest", "trees", "mountains",
    "bedroom", "classroom", "living room", "garden", "cafe", "cityscape", "buildings", "street", "horizon",
    "harbor", "lighthouse", "distant lighthouse", "lighthouse distant", "lush greenery",
    "on bed", "on ground", "on the ground", "field of flowers",
}
_BACKDROP = {
    "simple background", "plain background", "blurry background", "blurred background",
    "out of focus background", "white background", "black background", "solid background",
    "transparent background", "gradient background", "colored background",
}
_NECKWEAR = re.compile(r"(?:[\w'-]+ )*(?:choker|necklace|pendant|scarf|neckerchief|necktie|bowtie|bow tie|neckline|collar)")
_TOPS = re.compile(r"(?:[\w'-]+ )*(?:shirt|t shirt|blouse|tank top|lace top|crop top|sweater|vest|hoodie|jacket|coat|dress|sleeves)")
_LEGWEAR = re.compile(r"(?:[\w'-]+ )*(?:pants|trousers|jeans|shorts|skirt|leggings|pantyhose|stockings|thighs|knees)")
_FOOTWEAR = re.compile(r"(?:[\w'-]+ )*(?:socks|shoes|boots|sneakers|sandals|heels|feet)")


def _label(tag):
    return re.sub(r"^(?:a|an|the) ", "", _normalize(tag)).removesuffix(" is in view")


def _filter_tags(tags, remove):
    """Keep weighted groups around surviving tags and drop empty groups."""
    kept, pending = [], []
    for raw, tag, weight, markup in tags:
        if weight > 0 and remove(tag):
            # Only move delimiters from removed tags. A group that opens and
            # closes entirely inside discarded tags would emit an empty weight.
            for token in _TOKENS.findall(markup):
                if token == "::":
                    # A numeric terminator also ends nested legacy emphasis.
                    while pending and pending[-1] in ("{", "["):
                        pending.pop()
                if token not in ("}", "]", "::"):
                    pending.append(token)
                elif pending:
                    pending.pop()
                elif kept:
                    kept[-1] += token
            continue
        if pending:
            raw = (" " if kept else "") + "".join(pending) + raw.lstrip()
            pending.clear()
        kept.append(raw)
    return ",".join(kept).strip(" ,\n\t")


def refine_close_up_prompt(prompt, bbox, crop, *, character_prompt=''):
    """Use source coordinates for both boxes, excluding any sampling padding."""
    left, top, right, bottom = bbox
    x0, y0, x1, y1 = crop
    face_width, face_height = right - left, bottom - top
    if face_width <= 0 or face_height <= 0:
        return prompt

    # y clearance separates the neckline, shoulder line and lower body. The
    # horizontal and top margins estimate how much of the setting can be seen.
    below = (y1 - bottom) / face_height
    surroundings = max((left - x0) / face_width, (x1 - right) / face_width, (top - y0) / face_height)

    # Keep printed text intact even if it contains tags, commas or weight syntax.
    quotes = []

    def protect_quote(match):
        quotes.append(match[0])
        return f"\x00{len(quotes) - 1}\x00"

    def parse(text):
        tags = list(_native_tags(_QUOTED.sub(protect_quote, text or "")))
        counts = {
            match.groups() for _, tag, weight, _ in tags
            if weight > 0 and (match := _COUNT.fullmatch(_label(tag)))
        }
        return tags, counts

    # A scene count such as "1girl, 1boy" cannot identify the selected face.
    # A count in the matched slot applies to that character and takes priority.
    scene, scene_counts = parse(prompt)
    character, character_counts = parse(character_prompt)

    def outside_crop(tag, allow_single):
        tag = _label(tag)
        count = _COUNT.fullmatch(tag)
        if count:
            return not allow_single or count[1] not in ("1", "one")
        if tag in _FRAMING:
            return True
        focus = _FRAMING_PHRASE.fullmatch(tag)
        if focus and _OFF_FACE_FOCUS.fullmatch(focus[1]):
            return True
        if below < .30 and (tag in _NECKLINE or _NECKWEAR.fullmatch(tag)):
            return True
        if below < .65 and (tag in _SHOULDERS or _TOPS.fullmatch(tag)):
            return True
        if below < 1.50 and tag in _TORSO:
            return True
        if below < 2.75 and (tag in _LOWER_BODY or _LEGWEAR.fullmatch(tag)):
            return True
        if below < 5.50 and (tag in _FEET or _FOOTWEAR.fullmatch(tag)):
            return True
        return surroundings < .55 and (
            tag in _SCENERY or (tag.endswith(" background") and tag not in _BACKDROP)
        )

    def clean(tags, allow_single):
        return _filter_tags(tags, lambda tag: outside_crop(tag, allow_single))

    parts = (clean(scene, not character_counts and len(scene_counts) == 1),
             clean(character, len(character_counts) == 1))
    cleaned = ", ".join(filter(None, parts))
    if quotes:
        cleaned = _PROTECTED_QUOTE.sub(lambda match: quotes[int(match[1])], cleaned)
    return f"{_PREFIX}, {cleaned}" if cleaned else _PREFIX
