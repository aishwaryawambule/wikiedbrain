from __future__ import annotations

import json
import re
from typing import Any


def strip_code_fences(s: str) -> str:
    s = s.strip()
    if s.startswith("```"):
        first_nl = s.find("\n")
        if first_nl != -1:
            s2 = s[first_nl + 1 :]
            end = s2.rfind("```")
            if end != -1:
                return s2[:end].strip()
    return s


def parse_json_object(s: str) -> dict[str, Any]:
    """
    Extract and parse the first valid JSON object from a model response.
    """
    s = s.strip()
    dec = json.JSONDecoder()

    try:
        obj = json.loads(s)
        if isinstance(obj, dict):
            return obj
    except json.JSONDecodeError:
        pass

    for i, ch in enumerate(s):
        if ch != "{":
            continue
        try:
            obj, _end = dec.raw_decode(s[i:])
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            return obj

    raise json.JSONDecodeError("No valid JSON object found", s, 0)


def repair_json_multiline_strings(s: str, *, keys: tuple[str, ...] = ("markdown",)) -> str:
    """
    Attempt to repair JSON-ish outputs where a string value contains literal newlines.
    """
    out = s
    for key in keys:
        needle = f'"{key}"'
        i = 0
        rebuilt: list[str] = []
        while True:
            j = out.find(needle, i)
            if j == -1:
                rebuilt.append(out[i:])
                break
            rebuilt.append(out[i:j])
            k = out.find(":", j + len(needle))
            if k == -1:
                rebuilt.append(out[j:])
                break
            q = out.find('"', k + 1)
            if q == -1:
                rebuilt.append(out[j:])
                break

            rebuilt.append(out[j : q + 1])
            p = q + 1
            escaped = False
            buf: list[str] = []
            while p < len(out):
                ch = out[p]
                if escaped:
                    buf.append(ch)
                    escaped = False
                    p += 1
                    continue
                if ch == "\\":
                    buf.append(ch)
                    escaped = True
                    p += 1
                    continue
                if ch == '"':
                    break
                if ch == "\n":
                    buf.append("\\n")
                elif ch == "\r":
                    buf.append("\\r")
                else:
                    buf.append(ch)
                p += 1
            rebuilt.append("".join(buf))
            if p < len(out) and out[p] == '"':
                rebuilt.append('"')
                p += 1
            i = p
        out = "".join(rebuilt)
    return out


def parse_loose_writes_multiline_markdown(s: str) -> dict[str, Any] | None:
    """
    Parse model outputs that resemble:
      { "writes": [ { "filename": "...", "markdown": "<multiline markdown ...>" }, ... ] }
    but are invalid JSON because markdown contains literal newlines and/or unescaped quotes.
    """
    s = strip_code_fences(s).strip()
    if '"writes"' not in s:
        return None

    writes: list[dict[str, str]] = []
    pos = 0
    while True:
        i_fn = s.find('"filename"', pos)
        if i_fn == -1:
            break
        m_fn = re.search(r'"filename"\s*:\s*"([^"]+)"', s[i_fn:])
        if not m_fn:
            return None
        filename = m_fn.group(1).strip()
        fn_end = i_fn + m_fn.end()

        i_md = s.find('"markdown"', fn_end)
        if i_md == -1:
            return None
        m_open = re.search(r'"markdown"\s*:\s*"', s[i_md:])
        if not m_open:
            return None
        md_start = i_md + m_open.end()

        obj_close = s.find("}", md_start)
        if obj_close == -1:
            return None
        end_quote = s.rfind('"', md_start, obj_close)
        if end_quote == -1:
            return None
        markdown = s[md_start:end_quote]

        writes.append({"filename": filename, "markdown": markdown.rstrip()})
        pos = obj_close + 1

    if not writes:
        return None
    return {"writes": writes}


def try_parse_jsonish_object(s: str) -> dict[str, Any] | None:
    """
    Best-effort parse for model responses. Returns None if parsing fails.
    """
    try:
        return parse_json_object(s)
    except Exception:
        pass
    try:
        repaired = repair_json_multiline_strings(strip_code_fences(s))
        return parse_json_object(repaired)
    except Exception:
        pass
    return parse_loose_writes_multiline_markdown(s)

