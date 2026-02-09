"""Prompt file parser for ComfyUI-Inspire-Prompt-Pack.

Provides both v1-compatible (positive/negative/name regex) and
v2 (extended key:value) parsing of prompt text blocks.
"""

import re
import logging


# ---------------------------------------------------------------------------
# Block splitting (shared by v1 and v2)
# ---------------------------------------------------------------------------

def split_prompt_blocks(text):
    """Split prompt text into blocks separated by lines of dashes."""
    return re.split(r'\n\s*-+\s*\n', text)


# ---------------------------------------------------------------------------
# V1 parser (regex-based, matches original Inspire Pack behaviour)
# ---------------------------------------------------------------------------

_V1_PATTERN = re.compile(
    r"^(?:(?:positive:(?P<positive>.*?)|negative:(?P<negative>.*?)|name:(?P<name>.*?))\n*)+$",
    re.DOTALL | re.IGNORECASE,
)


def parse_v1_block(block_text, default_name=""):
    """Parse a single prompt block using the original v1 regex.

    Returns a tuple ``(positive, negative, name)`` or *None* if the block
    does not match the expected format.
    """
    m = _V1_PATTERN.search(block_text)
    if m:
        positive = (m.group("positive") or "").strip()
        negative = (m.group("negative") or "").strip()
        name = (m.group("name") or "").strip() or default_name
        return (positive, negative, name)
    return None


# ---------------------------------------------------------------------------
# V2 parser (line-oriented key:value with multi-line support)
# ---------------------------------------------------------------------------

# Canonical key names recognised by v2
KNOWN_KEYS = {
    "positive", "negative", "name",
    "width", "height",
    "ipadapter_weight", "ipadapter_start_at", "ipadapter_end_at",
    "ksampler_steps", "ksampler_cfg", "ksampler_denoise", "ksampler_seed",
    "facedetailer_steps", "facedetailer_cfg", "facedetailer_denoise", "facedetailer_feather",
}

# Alternative spellings -> canonical name
KEY_ALIASES = {
    "latent_width": "width",
    "latent_height": "height",
}

# Specs for v2 extended fields: canonical_key -> (python_type, default_value)
V2_FIELD_SPECS = {
    "width":                (int,   512),
    "height":               (int,   512),
    "ipadapter_weight":     (float, 1.0),
    "ipadapter_start_at":   (float, 0.0),
    "ipadapter_end_at":     (float, 1.0),
    "ksampler_steps":       (int,   20),
    "ksampler_cfg":         (float, 7.0),
    "ksampler_denoise":     (float, 1.0),
    "ksampler_seed":        (int,   0),
    "facedetailer_steps":   (int,   20),
    "facedetailer_cfg":     (float, 7.0),
    "facedetailer_denoise": (float, 0.5),
    "facedetailer_feather": (int,   5),
}

# Ordered list of v2 extra field canonical names (for consistent output ordering)
V2_EXTRA_FIELDS = list(V2_FIELD_SPECS.keys())

_KEY_LINE_RE = re.compile(r"^([a-zA-Z_]\w*)\s*:\s*(.*)", re.DOTALL)


def parse_v2_block(block_text, default_name="", defaults=None):
    """Parse a prompt block with extended key:value pairs.

    *defaults* is an optional dict mapping canonical field names to override
    default values (otherwise ``V2_FIELD_SPECS`` defaults are used).

    Returns ``None`` if neither ``positive`` nor ``negative`` are found.
    Otherwise returns a dict with at least ``positive``, ``negative``, and
    ``name``, plus all v2 extra fields (using defaults for any that are
    missing).
    """
    raw = {}
    current_key = None
    current_lines = []

    for line in block_text.split("\n"):
        m = _KEY_LINE_RE.match(line)
        if m:
            candidate = m.group(1).lower()
            canonical = KEY_ALIASES.get(candidate, candidate)
            if canonical in KNOWN_KEYS:
                # flush previous key
                if current_key is not None:
                    raw[current_key] = "\n".join(current_lines).strip()
                current_key = canonical
                current_lines = [m.group(2)]
                continue

        # continuation of current value (or leading junk before first key)
        if current_key is not None:
            current_lines.append(line)

    # flush last key
    if current_key is not None:
        raw[current_key] = "\n".join(current_lines).strip()

    # Must have at least positive or negative to be a valid prompt block
    if "positive" not in raw and "negative" not in raw:
        return None

    result = {
        "positive": raw.get("positive", "").strip(),
        "negative": raw.get("negative", "").strip(),
        "name": raw.get("name", "").strip() or default_name,
    }

    # Apply v2 extra fields with type conversion
    for field, (typ, builtin_default) in V2_FIELD_SPECS.items():
        # Allow caller-supplied defaults to override built-in defaults
        default_val = builtin_default
        if defaults and field in defaults:
            default_val = defaults[field]

        if field in raw:
            try:
                result[field] = typ(raw[field])
            except (ValueError, TypeError):
                logging.warning(
                    f"[Prompt File Loader] Could not convert '{field}' value "
                    f"'{raw[field]}' to {typ.__name__}, using default {default_val}"
                )
                result[field] = default_val
        else:
            result[field] = default_val

    return result
