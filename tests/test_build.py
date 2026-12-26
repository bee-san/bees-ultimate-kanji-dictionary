"""RED tests: whole-corpus build assembly, Top-1000 quality floor, and
global cleanliness.

build_banks(records, aliases) returns the four banks in deterministic
Unicode-code-point order. Every record with frequency_rank <= 1000 must have a
nonempty keyword, at least one on/kun reading, and at least one clean example.
No output anywhere may contain 'missing', '???', raw tags, malformed ruby, or
percentage labels.
"""
import json
import pathlib

import bees_kanji as bk

FIX = pathlib.Path(__file__).resolve().parent.parent / "fixtures"
CHARS = "場男事生行高"


def records():
    return [
        bk.normalize_record(json.loads((FIX / f"{c}.json").read_text(encoding="utf-8")))
        for c in CHARS
    ]


def _hero_keyword_text(detail):
    """Pull the hero-keyword text out of a structured-content glossary item."""
    def walk(node):
        if isinstance(node, dict):
            data = node.get("data")
            if isinstance(data, dict) and data.get("beeRole") == "hero-keyword":
                return _flat(node.get("content"))
            found = walk(node.get("content"))
            if found:
                return found
        elif isinstance(node, list):
            for item in node:
                found = walk(item)
                if found:
                    return found
        return ""

    def _flat(node):
        if isinstance(node, str):
            return node
        if isinstance(node, dict):
            return _flat(node.get("content"))
        if isinstance(node, list):
            return "".join(_flat(x) for x in node)
        return ""

    return walk(detail.get("content"))


def test_build_banks_sorted_by_codepoint_and_shapes():
    banks = bk.build_banks(records(), aliases={"髙": "高"})
    terms = banks["term_bank"]
    # every source character has exactly one term entry, plus the alias
    expressions = [e[0] for e in terms]
    for c in CHARS:
        assert expressions.count(c) == 1
    assert "髙" in expressions
    # deterministic order: sorted by Unicode code point
    assert expressions == sorted(expressions, key=ord)
    # the kanji view's bank has the same characters, in the same order
    assert [e[0] for e in banks["kanji_bank"]] == expressions
    # no rank is invented for the alias
    assert "髙" not in [e[0] for e in banks["kanji_meta_bank"]]


def test_top1000_quality_floor():
    recs = {r["character"]: r for r in records()}
    for r in recs.values():
        if r["frequency_rank"] is not None and r["frequency_rank"] <= 1000:
            assert r["keyword"], f"{r['character']} missing keyword"
            assert r["on"] or r["kun"], f"{r['character']} missing readings"
            n = sum(len(g["words"]) for g in r["examples"])
            assert n >= 1, f"{r['character']} has no clean example"


def test_no_junk_anywhere_in_output():
    banks = bk.build_banks(records(), aliases={"髙": "高"})
    blob = json.dumps(banks, ensure_ascii=False)
    # No leaked markup or ruby-breaking angle brackets anywhere in output.
    assert "<" not in blob and ">" not in blob
    # Raw Jiten key names must never leak into the built banks.
    assert "totalWords" not in blob
    assert "total_words" not in blob
    # Entry counts are not rendered as Frequency weight without a bulk rank join.
    assert "reading-distribution/" not in blob
    # (The tag bank only names the stat for the kanji view.)
    assert "Frequency weight" not in json.dumps(
        {key: bank for key, bank in banks.items() if key != "tag_bank"}, ensure_ascii=False
    )
    # Junk *tokens* are rejected at cleaning time; the fixtures contain no
    # standalone 'missing'/'???' entries, so none appear here. (Real glosses
    # elsewhere may legitimately contain the English word 'missing' or a '%'
    # meaning, e.g. 率 = 'rate; %'; those are honest data, not junk, and are
    # asserted at the token level in test_cleaning.py.)
    for e in banks["term_bank"]:
        # A full kanji entry's glossary is the single structured-content card;
        # the keyword now lives in its hero header rather than a standalone
        # leading gloss. Alias entries (variant forms) keep a short string
        # gloss. Guard that whichever text surfaces is never a junk token.
        detail = e[5][0]
        if isinstance(detail, dict):
            assert detail["type"] == "structured-content"
            hero_kw = _hero_keyword_text(detail)
            assert hero_kw.lower() not in {"missing", "???"}
        else:
            assert detail.lower() not in {"missing", "???"}


def test_build_banks_is_pure_and_repeatable():
    a = bk.build_banks(records(), aliases={"髙": "高"})
    b = bk.build_banks(records(), aliases={"髙": "高"})
    assert json.dumps(a, ensure_ascii=False) == json.dumps(b, ensure_ascii=False)
