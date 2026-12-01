from __future__ import annotations

import pytest

from gis_collector.exceptions import DecodeError
from gis_collector.js_constants import decode_js_constants, parse_js_constants


def test_parses_every_json_literal_declaration() -> None:
    text = (
        "// header\n"
        'const A = {"1": {"x": "50.1"}};\n'
        "var fn = function () { return 1; };\n"
        "let B = [1, 2];\r\n"
        'var C="s"'
    )
    assert parse_js_constants(text) == {"A": {"1": {"x": "50.1"}}, "B": [1, 2], "C": "s"}


def test_declarations_inside_values_are_not_rescanned() -> None:
    assert parse_js_constants('const A = {"t": "const B = 1"};') == {"A": {"t": "const B = 1"}}


def test_decode_handles_bom_and_rejects_empty() -> None:
    assert decode_js_constants("﻿const A = 1;".encode(), "u") == {"A": 1}
    with pytest.raises(DecodeError):
        decode_js_constants(b"function f() {}", "u")
    with pytest.raises(DecodeError):
        decode_js_constants(b"\xff\xd8\xff", "u")  # e.g. a JPEG


def test_non_json_literal_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    from gis_collector import js_constants

    warnings: list[tuple[object, ...]] = []
    monkeypatch.setattr(js_constants.logger, "warning", lambda *a: warnings.append(a))
    assert parse_js_constants('const A = {"a": 1,};\nconst B = 2;') == {"B": 2}
    assert [w[1] for w in warnings] == ["A"]  # B = 2 is fine; only the broken literal warns
