"""Extract the JSON answer from model output that may include reasoning first."""

import json
import re

_FENCE = re.compile(r"```(?:json)?\s*(\[.*\])\s*```\s*$", re.DOTALL)


def final_json_array(text: str, object_pairs_hook=None) -> object:
    """Parse ``text``, or the JSON array (bare or fenced) that ends it.

    Raises json.JSONDecodeError when neither the whole text nor a closing array parses.
    """
    if not isinstance(text, str):
        raise json.JSONDecodeError("model output is not text", "", 0)
    decoder = json.JSONDecoder(object_pairs_hook=object_pairs_hook)
    try:
        return decoder.decode(text)
    except json.JSONDecodeError:
        pass
    body = text.strip()
    fence = _FENCE.search(body)
    if fence:
        return decoder.decode(fence.group(1))
    for start in reversed([i for i, char in enumerate(body) if char == "["]):
        try:
            payload, end = decoder.raw_decode(body, start)
        except json.JSONDecodeError:
            continue
        if end == len(body):
            return payload
    raise json.JSONDecodeError("no final JSON array in model output", body, 0)
