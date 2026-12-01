"""Decoding of ``embedded_js`` endpoints: JavaScript files that declare data as constants.

meteo.gov.ua serves e.g. ``const HYDRO_POSTS = {...};`` — a JSON literal assigned to a
variable. Every ``const|let|var NAME = <JSON literal>`` declaration becomes one key of
the returned mapping, so a spec addresses the data as ``$.HYDRO_POSTS.*``.
Declarations whose value is not a JSON literal (functions, expressions) are skipped.
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any

from gis_collector.exceptions import DecodeError

_DECLARATION = re.compile(r"\b(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*")
_DECODER = json.JSONDecoder()

logger = logging.getLogger(__name__)


def parse_js_constants(text: str) -> dict[str, Any]:
    """Return ``{name: value}`` for every top-level JSON-literal declaration in *text*."""
    constants: dict[str, Any] = {}
    pos = 0
    while (match := _DECLARATION.search(text, pos)) is not None:
        try:
            value, end = _DECODER.raw_decode(text, match.end())
        except ValueError as exc:
            if text[match.end() : match.end() + 1] in ("{", "["):
                # Looks like data but is not strict JSON (trailing comma, unquoted keys,
                # comments): say so instead of silently yielding zero records later.
                logger.warning("JS constant %s is not a JSON literal: %s", match.group(1), exc)
            pos = match.end()
            continue
        constants[match.group(1)] = value
        pos = end
    return constants


def decode_js_constants(content: bytes, url: str) -> dict[str, Any]:
    """Like :func:`parse_js_constants` for a response body; fails when nothing is found."""
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise DecodeError(f"Invalid JavaScript from {url}: {exc}") from exc
    constants = parse_js_constants(text)
    if not constants:
        raise DecodeError(f"No JSON-literal constants found in {url}")
    return constants
