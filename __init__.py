# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2025 raspie10032

from .generators import NODE_CLASS_MAPPINGS as GENERATOR_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS as GENERATOR_DISPLAY_MAPPINGS
from .converters import CONVERTER_NODE_CLASS_MAPPINGS, CONVERTER_NODE_DISPLAY_NAME_MAPPINGS
from .diagnostics import node_notices
from .request_delay import node_request_delay
from .balance import register_balance
from .inset import NODE_CLASS_MAPPINGS as INSET_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS as INSET_DISPLAY_MAPPINGS
from .assets import NODE_CLASS_MAPPINGS as ASSET_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS as ASSET_DISPLAY_MAPPINGS

from .metadata_loader import NODE_CLASS_MAPPINGS as IMAGE_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS as IMAGE_DISPLAY_MAPPINGS
from .camera_control import RSCameraControl, NAICameraControl
from .detector_bundle import NAIDetectionCombineLoader
from .combined_detailer import NAIMultiCharacterDetailer

NODE_CLASS_MAPPINGS = {
    "RSCameraControl": RSCameraControl,
    "NAICameraControl": NAICameraControl,
    **GENERATOR_MAPPINGS,
    **CONVERTER_NODE_CLASS_MAPPINGS,
    **INSET_MAPPINGS,
    **ASSET_MAPPINGS,
    **IMAGE_MAPPINGS,
    "NAIDetectionCombineLoader": NAIDetectionCombineLoader,
    "NAIMultiCharacterDetailer": NAIMultiCharacterDetailer,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "RSCameraControl": "RS Camera Control",
    "NAICameraControl": "NAI Camera Control",
    **GENERATOR_DISPLAY_MAPPINGS,
    **CONVERTER_NODE_DISPLAY_NAME_MAPPINGS,
    **INSET_DISPLAY_MAPPINGS,
    **ASSET_DISPLAY_MAPPINGS,
    **IMAGE_DISPLAY_MAPPINGS,
    "NAIDetectionCombineLoader": "NAI Detection Combine Loader",
    "NAIMultiCharacterDetailer": "NAI Multi-Character Detailer",
}

for node_class in NODE_CLASS_MAPPINGS.values():
    node_notices(node_class)

for name in ("NovelAIGenerator", "NAIImg2ImgNode", "NAIInpaintNode",
             "NAIFaceDetailerNode", "NAIFaceDetailerSegmNode", "NAIReferenceInsetGenerate", "NAIMultiCharacterDetailer"):
    node_request_delay(NODE_CLASS_MAPPINGS[name])

# Hidden aliases keep saved API prompts and old frontend workflows loadable.
class NAICombinedFaceDetailerTest(NAIMultiCharacterDetailer):
    DEPRECATED = True
    RETURN_TYPES = NAIMultiCharacterDetailer.RETURN_TYPES[:3]
    RETURN_NAMES = NAIMultiCharacterDetailer.RETURN_NAMES[:3]

    @classmethod
    def INPUT_TYPES(cls):
        from .close_up import inputs
        schema = super().INPUT_TYPES()
        for key in inputs():
            schema["optional"].pop(key, None)
        return schema

    def detail(self, *args, **kwargs):
        kwargs["close_up_mode"] = "off"
        output = super().detail(*args, **kwargs)
        if isinstance(output, dict):
            return {**output, "result": output["result"][:3]}
        return output[:3]


class NAIDetectorCombineLoaderTest(NAIDetectionCombineLoader):
    DEPRECATED = True


NODE_CLASS_MAPPINGS.update({
    "NAICombinedFaceDetailerTest": NAICombinedFaceDetailerTest,
    "NAIDetectorCombineLoaderTest": NAIDetectorCombineLoaderTest,
})
NODE_DISPLAY_NAME_MAPPINGS.update({
    "NAICombinedFaceDetailerTest": "NAI Multi-Character Detailer",
    "NAIDetectorCombineLoaderTest": "NAI Detection Combine Loader",
})

register_balance()

WEB_DIRECTORY = "./web"

__all__ = ['NODE_CLASS_MAPPINGS', 'NODE_DISPLAY_NAME_MAPPINGS', 'WEB_DIRECTORY']
