"""ComfyUI nodes for the Prompt File Loader.

Provides v1 loaders (compatible with original Inspire Pack file format),
v2 loaders (with extended fields), plus Zip/Unzip/Bind utility nodes.
"""

import os
import hashlib
import logging

import folder_paths

from .folder_paths_util import FOLDER_NAME
from .prompt_parser import (
    split_prompt_blocks,
    parse_v1_block,
    parse_v2_block,
    V2_EXTRA_FIELDS,
    V2_FIELD_SPECS,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _list_prompt_dirs():
    """Return list of subdirectory names under the registered prompt paths."""
    try:
        prompt_dirs = []
        for base in folder_paths.get_folder_paths(FOLDER_NAME):
            if os.path.isdir(base):
                for d in sorted(os.listdir(base)):
                    if os.path.isdir(os.path.join(base, d)):
                        prompt_dirs.append(d)
        return prompt_dirs
    except Exception:
        return []


def _list_prompt_files():
    """Return list of relative .txt file paths under the registered prompt paths."""
    prompt_files = []
    try:
        for base in folder_paths.get_folder_paths(FOLDER_NAME):
            for root, _dirs, files in os.walk(base):
                for f in sorted(files):
                    if f.endswith(".txt"):
                        rel = os.path.relpath(os.path.join(root, f), base)
                        prompt_files.append(rel)
    except Exception:
        pass
    return prompt_files


def _collect_txt_files_in_dir(prompt_dir):
    """Collect sorted list of absolute .txt paths for a named prompt dir."""
    txt_files = []
    for base in folder_paths.get_folder_paths(FOLDER_NAME):
        candidate = os.path.join(base, prompt_dir)
        if os.path.isdir(candidate):
            for root, _dirs, files in os.walk(candidate):
                for f in files:
                    if f.endswith(".txt"):
                        txt_files.append(os.path.join(root, f))
    txt_files.sort()
    return txt_files


def _resolve_prompt_file(prompt_file):
    """Return the absolute path for a relative prompt file, or None."""
    for base in folder_paths.get_folder_paths(FOLDER_NAME):
        p = os.path.join(base, prompt_file)
        if os.path.exists(p):
            return p
    return None


def _md5_of_files(file_paths):
    """Compute a combined MD5 hex digest over a list of file paths."""
    md5 = hashlib.md5()
    for fp in file_paths:
        md5.update(fp.encode("utf-8"))
        try:
            with open(fp, "rb") as f:
                while True:
                    chunk = f.read(4096)
                    if not chunk:
                        break
                    md5.update(chunk)
        except Exception:
            pass
    return md5.hexdigest()


def _md5_of_file(file_path):
    """Compute MD5 hex digest of a single file."""
    md5 = hashlib.md5()
    try:
        with open(file_path, "rb") as f:
            while True:
                chunk = f.read(4096)
                if not chunk:
                    break
                md5.update(chunk)
    except Exception:
        pass
    return md5.hexdigest()


def _slice_prompts(prompts, start_index, load_cap):
    """Apply start_index / load_cap slicing.

    Returns (sliced_list, total_count, remaining_count).
    """
    total = len(prompts)
    prompts = prompts[start_index:]
    remaining = 0
    if load_cap > 0:
        remaining = max(0, len(prompts) - load_cap)
        prompts = prompts[:load_cap]
    return prompts, total, remaining


# ======================================================================
# V1 NODES  (compatible with original Inspire Pack prompt format)
# ======================================================================

class LoadPromptsFromDir:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt_dir": (_list_prompt_dirs(),),
            },
            "optional": {
                "reload": ("BOOLEAN", {
                    "default": False,
                    "label_on": "if file changed",
                    "label_off": "if value changed",
                }),
                "load_cap": ("INT", {
                    "default": 0, "min": 0, "step": 1, "advanced": True,
                    "tooltip": "0: load all, N: load N prompts",
                }),
                "start_index": ("INT", {
                    "default": 0, "min": -1, "step": 1,
                    "max": 0xffffffffffffffff, "advanced": True,
                    "tooltip": "-1: last prompt, 0+: from that index",
                }),
            },
        }

    RETURN_TYPES = ("ZIPPED_PROMPT", "INT", "INT")
    RETURN_NAMES = ("zipped_prompt", "count", "remaining_count")
    OUTPUT_IS_LIST = (True, False, False)
    FUNCTION = "doit"
    CATEGORY = "PromptFileLoader/Prompt"

    @staticmethod
    def IS_CHANGED(prompt_dir, reload=False, load_cap=0, start_index=-1):
        if not reload:
            return prompt_dir, load_cap, start_index
        return _md5_of_files(_collect_txt_files_in_dir(prompt_dir)), load_cap, start_index

    @staticmethod
    def doit(prompt_dir, reload=False, load_cap=0, start_index=-1):
        prompts = []
        for fp in _collect_txt_files_in_dir(prompt_dir):
            try:
                with open(fp, "r", encoding="utf-8") as fh:
                    blocks = split_prompt_blocks(fh.read())
                for block in blocks:
                    parsed = parse_v1_block(block, default_name=fp)
                    if parsed:
                        prompts.append(parsed)
                    else:
                        logging.warning(
                            f"[Prompt File Loader] LoadPromptsFromDir: invalid prompt format in '{fp}'"
                        )
            except Exception as e:
                logging.error(
                    f"[Prompt File Loader] LoadPromptsFromDir: error processing '{fp}': {e}"
                )

        prompts, total, remaining = _slice_prompts(prompts, start_index, load_cap)
        return prompts, total, remaining


class LoadPromptsFromFile:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt_file": (_list_prompt_files(),),
            },
            "optional": {
                "text_data_opt": ("STRING", {"defaultInput": True}),
                "reload": ("BOOLEAN", {
                    "default": False,
                    "label_on": "if file changed",
                    "label_off": "if value changed",
                }),
                "load_cap": ("INT", {
                    "default": 0, "min": 0, "step": 1, "advanced": True,
                    "tooltip": "0: load all, N: load N prompts",
                }),
                "start_index": ("INT", {
                    "default": 0, "min": -1, "max": 0xffffffffffffffff,
                    "step": 1, "advanced": True,
                    "tooltip": "-1: last prompt, 0+: from that index",
                }),
            },
        }

    RETURN_TYPES = ("ZIPPED_PROMPT", "INT", "INT")
    RETURN_NAMES = ("zipped_prompt", "count", "remaining_count")
    OUTPUT_IS_LIST = (True, False, False)
    FUNCTION = "doit"
    CATEGORY = "PromptFileLoader/Prompt"

    @staticmethod
    def IS_CHANGED(prompt_file, text_data_opt=None, reload=False, load_cap=0, start_index=-1):
        if text_data_opt is not None:
            md5 = hashlib.md5()
            md5.update(text_data_opt.encode("utf-8"))
            return md5.hexdigest(), load_cap, start_index
        if not reload:
            return prompt_file, load_cap, start_index
        resolved = _resolve_prompt_file(prompt_file)
        if resolved is None:
            return float("NaN")
        return _md5_of_file(resolved), load_cap, start_index

    @staticmethod
    def doit(prompt_file, text_data_opt=None, reload=False, load_cap=0, start_index=-1):
        resolved = _resolve_prompt_file(prompt_file)
        if resolved:
            logging.info(f"[Prompt File Loader] LoadPromptsFromFile: found '{prompt_file}'")
        else:
            logging.warning(f"[Prompt File Loader] LoadPromptsFromFile: not found '{prompt_file}'")

        prompts = []
        try:
            if text_data_opt:
                text = text_data_opt
            else:
                with open(resolved, "r", encoding="utf-8") as fh:
                    text = fh.read()
            for block in split_prompt_blocks(text):
                parsed = parse_v1_block(block, default_name=prompt_file)
                if parsed:
                    prompts.append(parsed)
                else:
                    logging.warning(
                        f"[Prompt File Loader] LoadPromptsFromFile: invalid prompt in '{prompt_file}'"
                    )
        except Exception as e:
            logging.error(
                f"[Prompt File Loader] LoadPromptsFromFile: error processing '{prompt_file}': {e}"
            )

        prompts, total, remaining = _slice_prompts(prompts, start_index, load_cap)
        return prompts, total, remaining


class LoadSinglePromptFromFile:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt_file": (_list_prompt_files(),),
                "index": ("INT", {"default": 0, "min": 0, "max": 0xffffffffffffffff}),
            },
            "optional": {
                "text_data_opt": ("STRING", {"defaultInput": True}),
            },
        }

    RETURN_TYPES = ("ZIPPED_PROMPT",)
    OUTPUT_IS_LIST = (True,)
    FUNCTION = "doit"
    CATEGORY = "PromptFileLoader/Prompt"

    @staticmethod
    def doit(prompt_file, index, text_data_opt=None):
        resolved = _resolve_prompt_file(prompt_file)
        prompts = []
        try:
            if text_data_opt:
                text = text_data_opt
            else:
                with open(resolved, "r", encoding="utf-8") as fh:
                    text = fh.read()
            blocks = split_prompt_blocks(text)
            try:
                block = blocks[index]
            except (IndexError, TypeError):
                block = blocks[-1]
            parsed = parse_v1_block(block, default_name=prompt_file)
            if parsed:
                prompts.append(parsed)
            else:
                logging.warning(
                    f"[Prompt File Loader] LoadSinglePromptFromFile: invalid format in '{prompt_file}'"
                )
        except Exception as e:
            logging.error(
                f"[Prompt File Loader] LoadSinglePromptFromFile: error processing '{prompt_file}': {e}"
            )
        return (prompts,)


# ======================================================================
# V2 NODES  (extended fields for Latent/IPAdapter/KSampler/FaceDetailer)
# ======================================================================

# --- Return type / name tuples shared across v2 loaders -----------------

_V2_RETURN_TYPES = (
    "ZIPPED_PROMPT",
    "INT", "INT",                       # latent width, height
    "FLOAT", "FLOAT", "FLOAT",          # ipadapter weight, start_at, end_at
    "INT", "FLOAT", "FLOAT", "INT",     # ksampler steps, cfg, denoise, seed
    "INT", "FLOAT", "FLOAT", "INT",     # facedetailer steps, cfg, denoise, feather
    "INT", "INT",                        # count, remaining_count
)

_V2_RETURN_NAMES = (
    "zipped_prompt",
    "latent_width", "latent_height",
    "ipadapter_weight", "ipadapter_start_at", "ipadapter_end_at",
    "ksampler_steps", "ksampler_cfg", "ksampler_denoise", "ksampler_seed",
    "facedetailer_steps", "facedetailer_cfg", "facedetailer_denoise", "facedetailer_feather",
    "count", "remaining_count",
)

_V2_OUTPUT_IS_LIST = (
    True,
    True, True,
    True, True, True,
    True, True, True, True,
    True, True, True, True,
    False, False,
)

# Same but without count/remaining_count (for LoadSingle)
_V2_SINGLE_RETURN_TYPES = _V2_RETURN_TYPES[:-2]
_V2_SINGLE_RETURN_NAMES = _V2_RETURN_NAMES[:-2]
_V2_SINGLE_OUTPUT_IS_LIST = _V2_OUTPUT_IS_LIST[:-2]


def _v2_default_inputs():
    """Return the ``optional`` dict entries for v2 default-value overrides."""
    return {
        "default_width": ("INT", {
            "default": 512, "min": 64, "max": 8192, "step": 8, "advanced": True,
        }),
        "default_height": ("INT", {
            "default": 512, "min": 64, "max": 8192, "step": 8, "advanced": True,
        }),
        "default_ipadapter_weight": ("FLOAT", {
            "default": 1.0, "min": 0.0, "max": 3.0, "step": 0.01, "advanced": True,
        }),
        "default_ipadapter_start_at": ("FLOAT", {
            "default": 0.0, "min": 0.0, "max": 1.0, "step": 0.01, "advanced": True,
        }),
        "default_ipadapter_end_at": ("FLOAT", {
            "default": 1.0, "min": 0.0, "max": 1.0, "step": 0.01, "advanced": True,
        }),
        "default_ksampler_steps": ("INT", {
            "default": 20, "min": 1, "max": 10000, "step": 1, "advanced": True,
        }),
        "default_ksampler_cfg": ("FLOAT", {
            "default": 7.0, "min": 0.0, "max": 100.0, "step": 0.1, "advanced": True,
        }),
        "default_ksampler_denoise": ("FLOAT", {
            "default": 1.0, "min": 0.0, "max": 1.0, "step": 0.01, "advanced": True,
        }),
        "default_ksampler_seed": ("INT", {
            "default": 0, "min": 0, "max": 0xffffffffffffffff, "advanced": True,
        }),
        "default_facedetailer_steps": ("INT", {
            "default": 20, "min": 1, "max": 10000, "step": 1, "advanced": True,
        }),
        "default_facedetailer_cfg": ("FLOAT", {
            "default": 7.0, "min": 0.0, "max": 100.0, "step": 0.1, "advanced": True,
        }),
        "default_facedetailer_denoise": ("FLOAT", {
            "default": 0.5, "min": 0.0, "max": 1.0, "step": 0.01, "advanced": True,
        }),
        "default_facedetailer_feather": ("INT", {
            "default": 5, "min": 0, "max": 100, "step": 1, "advanced": True,
        }),
    }


def _build_defaults_dict(**kwargs):
    """Extract ``default_xxx`` kwargs into a ``{field: value}`` dict for the parser."""
    defaults = {}
    for k, v in kwargs.items():
        if k.startswith("default_"):
            field = k[len("default_"):]
            defaults[field] = v
    return defaults


def _v2_unpack(parsed_list):
    """Convert list of v2 parsed dicts into aligned per-field lists + zipped_prompt list."""
    zipped = []
    field_lists = {f: [] for f in V2_EXTRA_FIELDS}

    for p in parsed_list:
        zipped.append((p["positive"], p["negative"], p["name"]))
        for f in V2_EXTRA_FIELDS:
            field_lists[f].append(p[f])

    return zipped, field_lists


def _v2_return_tuple(zipped, fields, total=None, remaining=None):
    """Build the return tuple for v2 nodes (with or without count/remaining)."""
    base = (
        zipped,
        fields["width"], fields["height"],
        fields["ipadapter_weight"], fields["ipadapter_start_at"], fields["ipadapter_end_at"],
        fields["ksampler_steps"], fields["ksampler_cfg"],
        fields["ksampler_denoise"], fields["ksampler_seed"],
        fields["facedetailer_steps"], fields["facedetailer_cfg"],
        fields["facedetailer_denoise"], fields["facedetailer_feather"],
    )
    if total is not None:
        return base + (total, remaining)
    return base


class LoadPromptsFromDirV2:
    @classmethod
    def INPUT_TYPES(cls):
        optional = {
            "reload": ("BOOLEAN", {
                "default": False,
                "label_on": "if file changed",
                "label_off": "if value changed",
            }),
            "load_cap": ("INT", {
                "default": 0, "min": 0, "step": 1, "advanced": True,
                "tooltip": "0: load all, N: load N prompts",
            }),
            "start_index": ("INT", {
                "default": 0, "min": -1, "step": 1,
                "max": 0xffffffffffffffff, "advanced": True,
                "tooltip": "-1: last prompt, 0+: from that index",
            }),
        }
        optional.update(_v2_default_inputs())
        return {
            "required": {"prompt_dir": (_list_prompt_dirs(),)},
            "optional": optional,
        }

    RETURN_TYPES = _V2_RETURN_TYPES
    RETURN_NAMES = _V2_RETURN_NAMES
    OUTPUT_IS_LIST = _V2_OUTPUT_IS_LIST
    FUNCTION = "doit"
    CATEGORY = "PromptFileLoader/Prompt"

    @staticmethod
    def IS_CHANGED(prompt_dir, reload=False, load_cap=0, start_index=-1, **kwargs):
        if not reload:
            return prompt_dir, load_cap, start_index
        return _md5_of_files(_collect_txt_files_in_dir(prompt_dir)), load_cap, start_index

    @staticmethod
    def doit(prompt_dir, reload=False, load_cap=0, start_index=-1, **kwargs):
        defaults = _build_defaults_dict(**kwargs)
        parsed_all = []
        for fp in _collect_txt_files_in_dir(prompt_dir):
            try:
                with open(fp, "r", encoding="utf-8") as fh:
                    for block in split_prompt_blocks(fh.read()):
                        p = parse_v2_block(block, default_name=fp, defaults=defaults)
                        if p:
                            parsed_all.append(p)
                        else:
                            logging.warning(
                                f"[Prompt File Loader] LoadPromptsFromDirV2: invalid block in '{fp}'"
                            )
            except Exception as e:
                logging.error(
                    f"[Prompt File Loader] LoadPromptsFromDirV2: error processing '{fp}': {e}"
                )

        parsed_all, total, remaining = _slice_prompts(parsed_all, start_index, load_cap)
        zipped, fields = _v2_unpack(parsed_all)
        return _v2_return_tuple(zipped, fields, total, remaining)


class LoadPromptsFromFileV2:
    @classmethod
    def INPUT_TYPES(cls):
        optional = {
            "text_data_opt": ("STRING", {"defaultInput": True}),
            "reload": ("BOOLEAN", {
                "default": False,
                "label_on": "if file changed",
                "label_off": "if value changed",
            }),
            "load_cap": ("INT", {
                "default": 0, "min": 0, "step": 1, "advanced": True,
                "tooltip": "0: load all, N: load N prompts",
            }),
            "start_index": ("INT", {
                "default": 0, "min": -1, "max": 0xffffffffffffffff,
                "step": 1, "advanced": True,
                "tooltip": "-1: last prompt, 0+: from that index",
            }),
        }
        optional.update(_v2_default_inputs())
        return {
            "required": {"prompt_file": (_list_prompt_files(),)},
            "optional": optional,
        }

    RETURN_TYPES = _V2_RETURN_TYPES
    RETURN_NAMES = _V2_RETURN_NAMES
    OUTPUT_IS_LIST = _V2_OUTPUT_IS_LIST
    FUNCTION = "doit"
    CATEGORY = "PromptFileLoader/Prompt"

    @staticmethod
    def IS_CHANGED(prompt_file, text_data_opt=None, reload=False, load_cap=0, start_index=-1, **kwargs):
        if text_data_opt is not None:
            md5 = hashlib.md5()
            md5.update(text_data_opt.encode("utf-8"))
            return md5.hexdigest(), load_cap, start_index
        if not reload:
            return prompt_file, load_cap, start_index
        resolved = _resolve_prompt_file(prompt_file)
        if resolved is None:
            return float("NaN")
        return _md5_of_file(resolved), load_cap, start_index

    @staticmethod
    def doit(prompt_file, text_data_opt=None, reload=False, load_cap=0, start_index=-1, **kwargs):
        defaults = _build_defaults_dict(**kwargs)
        resolved = _resolve_prompt_file(prompt_file)
        if resolved:
            logging.info(f"[Prompt File Loader] LoadPromptsFromFileV2: found '{prompt_file}'")
        else:
            logging.warning(f"[Prompt File Loader] LoadPromptsFromFileV2: not found '{prompt_file}'")

        parsed_all = []
        try:
            if text_data_opt:
                text = text_data_opt
            else:
                with open(resolved, "r", encoding="utf-8") as fh:
                    text = fh.read()
            for block in split_prompt_blocks(text):
                p = parse_v2_block(block, default_name=prompt_file, defaults=defaults)
                if p:
                    parsed_all.append(p)
                else:
                    logging.warning(
                        f"[Prompt File Loader] LoadPromptsFromFileV2: invalid block in '{prompt_file}'"
                    )
        except Exception as e:
            logging.error(
                f"[Prompt File Loader] LoadPromptsFromFileV2: error processing '{prompt_file}': {e}"
            )

        parsed_all, total, remaining = _slice_prompts(parsed_all, start_index, load_cap)
        zipped, fields = _v2_unpack(parsed_all)
        return _v2_return_tuple(zipped, fields, total, remaining)


class LoadSinglePromptFromFileV2:
    @classmethod
    def INPUT_TYPES(cls):
        optional = {
            "text_data_opt": ("STRING", {"defaultInput": True}),
        }
        optional.update(_v2_default_inputs())
        return {
            "required": {
                "prompt_file": (_list_prompt_files(),),
                "index": ("INT", {"default": 0, "min": 0, "max": 0xffffffffffffffff}),
            },
            "optional": optional,
        }

    RETURN_TYPES = _V2_SINGLE_RETURN_TYPES
    RETURN_NAMES = _V2_SINGLE_RETURN_NAMES
    OUTPUT_IS_LIST = _V2_SINGLE_OUTPUT_IS_LIST
    FUNCTION = "doit"
    CATEGORY = "PromptFileLoader/Prompt"

    @staticmethod
    def doit(prompt_file, index, text_data_opt=None, **kwargs):
        defaults = _build_defaults_dict(**kwargs)
        resolved = _resolve_prompt_file(prompt_file)
        parsed_all = []
        try:
            if text_data_opt:
                text = text_data_opt
            else:
                with open(resolved, "r", encoding="utf-8") as fh:
                    text = fh.read()
            blocks = split_prompt_blocks(text)
            try:
                block = blocks[index]
            except (IndexError, TypeError):
                block = blocks[-1]
            p = parse_v2_block(block, default_name=prompt_file, defaults=defaults)
            if p:
                parsed_all.append(p)
            else:
                logging.warning(
                    f"[Prompt File Loader] LoadSinglePromptFromFileV2: invalid format in '{prompt_file}'"
                )
        except Exception as e:
            logging.error(
                f"[Prompt File Loader] LoadSinglePromptFromFileV2: error processing '{prompt_file}': {e}"
            )

        zipped, fields = _v2_unpack(parsed_all)
        return _v2_return_tuple(zipped, fields)


# ======================================================================
# UTILITY NODES  (Zip, Unzip, Bind)
# ======================================================================

class UnzipPrompt:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"zipped_prompt": ("ZIPPED_PROMPT",)}}

    RETURN_TYPES = ("STRING", "STRING", "STRING")
    RETURN_NAMES = ("positive", "negative", "name")
    FUNCTION = "doit"
    CATEGORY = "PromptFileLoader/Prompt"

    def doit(self, zipped_prompt):
        return zipped_prompt


class ZipPrompt:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "positive": ("STRING", {"forceInput": True, "multiline": True}),
                "negative": ("STRING", {"forceInput": True, "multiline": True}),
            },
            "optional": {
                "name_opt": ("STRING", {"forceInput": True, "multiline": False}),
            },
        }

    RETURN_TYPES = ("ZIPPED_PROMPT",)
    FUNCTION = "doit"
    CATEGORY = "PromptFileLoader/Prompt"

    def doit(self, positive, negative, name_opt=""):
        return ((positive, negative, name_opt),)


class BindImageListPromptList:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "images": ("IMAGE",),
                "zipped_prompts": ("ZIPPED_PROMPT",),
                "default_positive": ("STRING", {"multiline": True, "placeholder": "default positive"}),
                "default_negative": ("STRING", {"multiline": True, "placeholder": "default negative"}),
            },
        }

    INPUT_IS_LIST = True
    RETURN_TYPES = ("IMAGE", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("image", "positive", "negative", "prompt_label")
    OUTPUT_IS_LIST = (True, True, True, True)
    FUNCTION = "doit"
    CATEGORY = "PromptFileLoader/Prompt"

    def doit(self, images, zipped_prompts, default_positive, default_negative):
        positives = []
        negatives = []
        prompt_labels = []

        if len(images) < len(zipped_prompts):
            zipped_prompts = zipped_prompts[:len(images)]
        elif len(images) > len(zipped_prompts):
            lack = len(images) - len(zipped_prompts)
            default_prompt = (default_positive[0], default_negative[0], "default")
            zipped_prompts = list(zipped_prompts)
            for _ in range(lack):
                zipped_prompts.append(default_prompt)

        for a, b, c in zipped_prompts:
            positives.append(a)
            negatives.append(b)
            prompt_labels.append(c)

        return (images, positives, negatives, prompt_labels)


# ======================================================================
# NODE REGISTRATION
# ======================================================================

NODE_CLASS_MAPPINGS = {
    # v1
    "LoadPromptsFromDir //PromptPack": LoadPromptsFromDir,
    "LoadPromptsFromFile //PromptPack": LoadPromptsFromFile,
    "LoadSinglePromptFromFile //PromptPack": LoadSinglePromptFromFile,
    # v2
    "LoadPromptsFromDirV2 //PromptPack": LoadPromptsFromDirV2,
    "LoadPromptsFromFileV2 //PromptPack": LoadPromptsFromFileV2,
    "LoadSinglePromptFromFileV2 //PromptPack": LoadSinglePromptFromFileV2,
    # utilities
    "UnzipPrompt //PromptPack": UnzipPrompt,
    "ZipPrompt //PromptPack": ZipPrompt,
    "BindImageListPromptList //PromptPack": BindImageListPromptList,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    # v1
    "LoadPromptsFromDir //PromptPack": "Load Prompts From Dir (Prompt File Loader)",
    "LoadPromptsFromFile //PromptPack": "Load Prompts From File (Prompt File Loader)",
    "LoadSinglePromptFromFile //PromptPack": "Load Single Prompt From File (Prompt File Loader)",
    # v2
    "LoadPromptsFromDirV2 //PromptPack": "Load Prompts From Dir (Prompt Pack v2)",
    "LoadPromptsFromFileV2 //PromptPack": "Load Prompts From File (Prompt Pack v2)",
    "LoadSinglePromptFromFileV2 //PromptPack": "Load Single Prompt From File (Prompt Pack v2)",
    # utilities
    "UnzipPrompt //PromptPack": "Unzip Prompt (Prompt File Loader)",
    "ZipPrompt //PromptPack": "Zip Prompt (Prompt File Loader)",
    "BindImageListPromptList //PromptPack": "Bind [ImageList, PromptList] (Prompt File Loader)",
}
