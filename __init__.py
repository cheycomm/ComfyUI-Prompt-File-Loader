"""
@author: Dr.Lt.Data (original Inspire Pack), extracted as standalone Prompt Pack
@title: Inspire Prompt Pack
@nickname: Prompt Pack
@description: Standalone prompt-from-file loader nodes extracted from ComfyUI-Inspire-Pack,
              with v2 extended fields (Latent size, IPAdapter, KSampler, FaceDetailer).
"""

import os
import logging

from .folder_paths_util import FOLDER_NAME, add_folder_path_and_extensions
from .prompt_nodes import NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS  # noqa: F401

# Register default prompts directory
_prompts_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "prompts")
add_folder_path_and_extensions(FOLDER_NAME, [_prompts_dir], {".txt"})

logging.info("[Prompt Pack] ComfyUI-Inspire-Prompt-Pack loaded")

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS"]
