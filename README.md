# ComfyUI-Inspire-Prompt-Pack

A standalone, minimal ComfyUI custom-nodes extension for loading prompts from text files. Extracted from [ComfyUI-Inspire-Pack](https://github.com/ltdrdata/ComfyUI-Inspire-Pack) with new **v2 extended fields** for per-prompt Latent size, IPAdapter, KSampler, and FaceDetailer parameters.

## Features

- **v1 prompt loaders** -- fully compatible with the original Inspire Pack file format
- **v2 prompt loaders** -- same file format plus optional per-prompt fields for:
  - **Latent Image**: `width`, `height`
  - **IPAdapter**: `ipadapter_weight`, `ipadapter_start_at`, `ipadapter_end_at`
  - **KSampler**: `ksampler_steps`, `ksampler_cfg`, `ksampler_denoise`, `ksampler_seed`
  - **FaceDetailer**: `facedetailer_steps`, `facedetailer_cfg`, `facedetailer_denoise`, `facedetailer_feather`
- **Utility nodes**: Zip Prompt, Unzip Prompt, Bind [ImageList, PromptList]
- **Zero heavy dependencies** -- only uses Python stdlib + ComfyUI's `folder_paths`
- **No name collisions** -- can be installed alongside the original Inspire Pack

## Installation

Copy or clone this folder into your `ComfyUI/custom_nodes/` directory:

```
ComfyUI/custom_nodes/ComfyUI-Inspire-Prompt-Pack/
```

No additional `pip install` is required (no dependencies beyond ComfyUI itself).

## Nodes

All nodes appear under the **PromptPack/Prompt** category in ComfyUI.

### v1 Loaders (original format)

| Node | Description |
|------|-------------|
| **Load Prompts From Dir (Prompt Pack)** | Loads all `.txt` files from a directory |
| **Load Prompts From File (Prompt Pack)** | Loads prompts from a single `.txt` file |
| **Load Single Prompt From File (Prompt Pack)** | Loads one prompt by index |

### v2 Loaders (extended fields)

| Node | Description |
|------|-------------|
| **Load Prompts From Dir (Prompt Pack v2)** | Like v1, plus outputs for all extended fields |
| **Load Prompts From File (Prompt Pack v2)** | Like v1, plus outputs for all extended fields |
| **Load Single Prompt From File (Prompt Pack v2)** | Like v1, plus outputs for all extended fields |

v2 nodes provide individual output slots for each extended field as aligned lists. Any field omitted from a prompt block uses a configurable default (set via the node's advanced widgets).

### Utility Nodes

| Node | Description |
|------|-------------|
| **Unzip Prompt (Prompt Pack)** | Split `ZIPPED_PROMPT` into `positive`, `negative`, `name` |
| **Zip Prompt (Prompt Pack)** | Combine `positive`, `negative`, `name` into `ZIPPED_PROMPT` |
| **Bind [ImageList, PromptList] (Prompt Pack)** | Pair an image list with a prompt list |

## Prompt File Format

### v1 Format (basic)

Each prompt block contains `positive:` and `negative:` fields. An optional `name:` field can be added. Multiple prompts are separated by a line of dashes (`---` or more).

```
positive:beautiful scenery nature glass bottle landscape, purple galaxy bottle,
negative:text, watermark
-----------------
positive:1girl is walking through street,
raincoat, yellow umbrella

negative:text, watermark
```

- Values can span **multiple lines** (everything until the next key or block separator).
- Files must be **UTF-8 encoded**.

### v2 Format (extended)

The v2 format is a superset of v1. Add any of the extended fields as `key:value` lines:

```
positive:1girl is walking through street,
raincoat, yellow umbrella
negative:text, watermark
width:768
height:1024
ipadapter_weight:0.8
ipadapter_start_at:0.0
ipadapter_end_at:0.9
ksampler_steps:30
ksampler_cfg:7.5
ksampler_denoise:0.85
ksampler_seed:42
facedetailer_steps:25
facedetailer_cfg:6.0
facedetailer_denoise:0.4
facedetailer_feather:10
-----------------
positive:museum, people are looking paintings, abstract
negative:text, watermark, blurry
width:1024
height:768
ksampler_steps:25
ksampler_cfg:8.0
----
positive:battle ground of space ships
negative:text, watermark
```

- The third block above omits all extended fields -- they will use the defaults configured on the node.
- Keys are **case-insensitive**.
- `latent_width` / `latent_height` are accepted as aliases for `width` / `height`.

### Recognised v2 Keys

| Key | Type | Default | Description |
|-----|------|---------|-------------|
| `width` | int | 512 | Latent image width |
| `height` | int | 512 | Latent image height |
| `ipadapter_weight` | float | 1.0 | IPAdapter weight |
| `ipadapter_start_at` | float | 0.0 | IPAdapter start_at |
| `ipadapter_end_at` | float | 1.0 | IPAdapter end_at |
| `ksampler_steps` | int | 20 | KSampler steps |
| `ksampler_cfg` | float | 7.0 | KSampler CFG |
| `ksampler_denoise` | float | 1.0 | KSampler denoise |
| `ksampler_seed` | int | 0 | KSampler seed |
| `facedetailer_steps` | int | 20 | FaceDetailer steps |
| `facedetailer_cfg` | float | 7.0 | FaceDetailer CFG |
| `facedetailer_denoise` | float | 0.5 | FaceDetailer denoise |
| `facedetailer_feather` | int | 5 | FaceDetailer feather |

## Prompt File Location

By default, prompt files are loaded from the `prompts/` directory inside this extension. You can register additional directories by adding `promptpack_prompts` to your `extra_model_paths.yaml`:

```yaml
promptpack_prompts:
  base_path: /path/to/your/prompts
```

## Advanced Options (v1 and v2)

- **load_cap**: Limit how many prompts to load (0 = all).
- **start_index**: Start loading from a specific index (-1 = last prompt).
- **reload**: Re-read from disk when file contents change (uses MD5).
- **text_data_opt**: Pass prompt text directly as a string input (overrides file).

## Credits

- [ComfyUI-Inspire-Pack](https://github.com/ltdrdata/ComfyUI-Inspire-Pack) by Dr.Lt.Data -- original prompt loader implementation.
- [ComfyUI](https://github.com/comfyanonymous/ComfyUI) -- A powerful and modular stable diffusion GUI.

## License

GPL-3.0 (same as ComfyUI-Inspire-Pack).
