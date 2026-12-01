"""A tiny, dependency-free JSONPath subset.

The specifications only use a handful of constructs, so a full JSONPath engine
is unnecessary. Supported syntax:

* optional leading ``$``
* ``.name`` and ``['name']`` member access
* ``[*]`` / ``.*`` wildcard over list elements *and* object values
* ``[n]`` / ``[-n]`` list index
* ``[?(@.name OP literal)]`` filter over list elements / object values, where OP is
  one of ``== != < <= > >=`` and literal is a quoted string, a number,
  ``true``, ``false`` or ``null``

Anything after a space outside brackets (e.g. ``coordinates[0] (longitude, string)``
in a spec description) is ignored.
"""

from __future__ import annotations

import json
import operator
import re
from collections.abc import Callable
from dataclasses import dataclass
from functools import lru_cache
from typing import Any, Literal

from gis_collector.exceptions import SpecError

_TOKEN = re.compile(
    r"""
    \.?(?P<name>[A-Za-z_][\w\-]*)      # .name or name
    | (?:\[\*\]|\.\*)                   # [*] or .*
    | \[(?P<index>-?\d+)\]              # [0] / [-1]
    | \[['"](?P<quoted>[^'"]+)['"]\]    # ['name']
    | \[\?\(\s*@\.(?P<fkey>[A-Za-z_][\w\-]*)\s*
        (?P<op>==|!=|<=|>=|<|>)\s*
        (?P<literal>'[^']*'|"[^"]*"|-?(?:0|[1-9]\d*)(?:\.\d+)?|true|false|null)
      \s*\)\]                           # [?(@.key != 'value')]
    """,
    re.VERBOSE,
)

_OPERATORS: dict[str, Callable[[Any, Any], bool]] = {
    "==": operator.eq,
    "!=": operator.ne,
    "<": operator.lt,
    "<=": operator.le,
    ">": operator.gt,
    ">=": operator.ge,
}

_MISSING = object()


@dataclass(frozen=True, slots=True)
class _Step:
    kind: Literal["key", "wildcard", "index", "filter"]
    key: str = ""
    index: int = 0
    op: str = ""
    literal: Any = None

    def accepts(self, node: Any) -> bool:
        """Filter predicate. A missing key only satisfies ``!=``."""
        value = node.get(self.key, _MISSING) if isinstance(node, dict) else _MISSING
        if value is _MISSING:
            return self.op == "!="
        if isinstance(value, bool) != isinstance(self.literal, bool):
            # Python treats True == 1; JSONPath does not.
            return self.op == "!="
        try:
            return bool(_OPERATORS[self.op](value, self.literal))
        except TypeError:  # e.g. "abc" < 5
            return self.op == "!="


def _parse_literal(text: str) -> Any:
    if text[0] in "'\"":
        return text[1:-1]
    return json.loads(text)  # numbers, true, false, null


def _strip_description(path: str) -> str:
    """Drop a free-text suffix: everything from the first space outside brackets."""
    depth = 0
    quote = ""
    for pos, char in enumerate(path):
        if quote:
            if char == quote:
                quote = ""
        elif char in "'\"":
            quote = char
        elif char == "[":
            depth += 1
        elif char == "]":
            depth -= 1
        elif char == " " and depth == 0:
            return path[:pos]
    return path


@lru_cache(maxsize=1024)
def _compile(path: str) -> tuple[_Step, ...]:
    text = _strip_description(path.strip())
    if text.startswith("$"):
        text = text[1:]
    steps: list[_Step] = []
    pos = 0
    while pos < len(text):
        match = _TOKEN.match(text, pos)
        if match is None:
            raise SpecError(f"Unsupported JSONPath syntax at position {pos}: {path!r}")
        if match.group("name") is not None:
            steps.append(_Step("key", key=match.group("name")))
        elif match.group("quoted") is not None:
            steps.append(_Step("key", key=match.group("quoted")))
        elif match.group("index") is not None:
            steps.append(_Step("index", index=int(match.group("index"))))
        elif match.group("fkey") is not None:
            steps.append(
                _Step(
                    "filter",
                    key=match.group("fkey"),
                    op=match.group("op"),
                    literal=_parse_literal(match.group("literal")),
                )
            )
        else:
            steps.append(_Step("wildcard"))
        pos = match.end()
    return tuple(steps)


def _children(node: Any) -> list[Any]:
    if isinstance(node, dict):
        return list(node.values())
    if isinstance(node, list):
        return node
    return []


def has_wildcard(path: str) -> bool:
    """True when the path can yield several matches."""
    return any(step.kind in ("wildcard", "filter") for step in _compile(path))


def extract(data: Any, path: str) -> list[Any]:
    """Return every value matched by *path* (empty list when nothing matches)."""
    current: list[Any] = [data]
    for step in _compile(path):
        following: list[Any] = []
        for node in current:
            if step.kind == "key":
                if isinstance(node, dict) and step.key in node:
                    following.append(node[step.key])
            elif step.kind == "index":
                if isinstance(node, list) and -len(node) <= step.index < len(node):
                    following.append(node[step.index])
            elif step.kind == "filter":
                following.extend(child for child in _children(node) if step.accepts(child))
            else:
                following.extend(_children(node))
        current = following
        if not current:
            break
    return current


def extract_one(data: Any, path: str, default: Any = None) -> Any:
    """Return the first match of *path* or *default*."""
    matches = extract(data, path)
    return matches[0] if matches else default


def extract_attribute(data: Any, path: str) -> tuple[bool, Any]:
    """Extract a spec *attribute*.

    Returns ``(found, value)``. Paths with a wildcard produce a list of matches,
    other paths a scalar (the first match).
    """
    matches = extract(data, path)
    if not matches:
        return False, None
    if has_wildcard(path):
        return True, matches
    return True, matches[0]
