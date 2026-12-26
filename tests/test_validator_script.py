"""End-to-end: the Node validator accepts a freshly built ZIP.

This exercises scripts/validate_yomitan.mjs against the official schemas via
ajv, catching any drift between our Python builder and Yomitan's real schema
expectations. Skips gracefully if node/node_modules are unavailable.
"""
import copy
import json
import pathlib
import shutil
import subprocess
import zipfile

import pytest

import bees_kanji as bk

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIX = ROOT / "fixtures"
CHARS = list("場男事生行高")


def _banks():
    recs = [
        bk.normalize_record(json.loads((FIX / f"{c}.json").read_text(encoding="utf-8")))
        for c in CHARS
    ]
    return bk.build_banks(recs, {"髙": "高"})


def _chart_assets():
    """Production-shaped Frequency weight PNGs every scored card references."""
    recs = [
        bk.normalize_record(json.loads((FIX / f"{c}.json").read_text(encoding="utf-8")))
        for c in CHARS
    ]
    assets = {}
    for r in recs:
        labels = r["reading_entry_counts"][:2]
        r["reading_frequency_scores"] = [
            {
                "reading": item["reading"],
                "score": score,
                "reading_class": item["reading_class"],
            }
            for item, score in zip(labels, (4.0, 1.0))
        ]
        png = bk.build_reading_frequency_png(r)
        if png is not None:
            assets[bk.reading_frequency_asset_name(r["character"])] = png
    return assets


def _fake_kvg(c, phon=None):
    pa = f' kvg:phon="{phon}"' if phon else ""
    return (f'<svg xmlns:kvg="x"><g kvg:element="{c}"{pa}>'
            '<path d="M1,1c1,1 2,2 3,3"/><path d="M5,5c1,1 2,2 3,3"/></g></svg>')


def _enriched():
    recs = [
        bk.normalize_record(json.loads((FIX / f"{c}.json").read_text(encoding="utf-8")))
        for c in CHARS
    ]
    ranks = {r["character"]: r["frequency_rank"] for r in recs}
    svgs = {c: _fake_kvg(c) for c in CHARS}
    # give two chars a shared phonetic to exercise family rendering
    svgs["場"] = _fake_kvg("場", "\u661c")
    svgs["生"] = _fake_kvg("生", "\u661c")
    enr = bk.assemble_enrichment(svgs, ranks)
    # Bundle production-shaped Frequency weight PNGs too (as run_build does).
    for r in recs:
        labels = r["reading_entry_counts"][:2]
        r["reading_frequency_scores"] = [
            {
                "reading": item["reading"],
                "score": score,
                "reading_class": item["reading_class"],
            }
            for item, score in zip(labels, (4.0, 1.0))
        ]
        png = bk.build_reading_frequency_png(r)
        if png is not None:
            enr["assets"][bk.reading_frequency_asset_name(r["character"])] = png
    banks = bk.build_banks(recs, {"髙": "高"}, enrichment=enr)
    return banks, enr


def _manifest(rev="2026.08.16"):
    return bk.build_manifest(
        revision=rev, content_hash="0" * 64, date="2026-08-16",
        source_counts={"jiten": len(CHARS), "kanjidic2": 0},
        enrichment_counts={"strokes": 0, "families": 0, "assets": 0},
        sitemap_size=len(CHARS), code_revision="testrev",
    )


def test_node_validator_accepts_built_zip(tmp_path):
    if shutil.which("node") is None:
        pytest.skip("node not available")
    if not (ROOT / "node_modules" / "ajv").exists():
        pytest.skip("node_modules not installed")
    zip_path = tmp_path / bk.ZIP_NAME
    zip_path.write_bytes(bk.build_zip(_banks(), "2026.08.16", assets=_chart_assets(), manifest=_manifest()))
    proc = subprocess.run(
        ["node", str(ROOT / "scripts" / "validate_yomitan.mjs"), str(zip_path)],
        capture_output=True, text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert "Yomitan validation passed" in proc.stdout
    assert any(name.startswith("reading-frequency/") for name in _chart_assets())


def test_node_validator_accepts_enriched_zip_with_assets(tmp_path):
    if shutil.which("node") is None:
        pytest.skip("node not available")
    if not (ROOT / "node_modules" / "ajv").exists():
        pytest.skip("node_modules not installed")
    banks, enr = _enriched()
    zip_path = tmp_path / bk.ZIP_NAME
    zip_path.write_bytes(
        bk.build_zip(banks, "2026.08.16", assets=enr["assets"], manifest=_manifest())
    )
    proc = subprocess.run(
        ["node", str(ROOT / "scripts" / "validate_yomitan.mjs"), str(zip_path)],
        capture_output=True, text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert "referenced img assets all resolve" in proc.stdout


def test_node_validator_rejects_dangling_media_in_a_later_term_bank(tmp_path):
    if shutil.which("node") is None:
        pytest.skip("node not available")
    if not (ROOT / "node_modules" / "ajv").exists():
        pytest.skip("node_modules not installed")

    banks = _banks()
    base = banks["term_bank"][0]
    banks["term_bank"] = [copy.deepcopy(base) for _ in range(1_000)]
    dangling = copy.deepcopy(base)
    dangling[5][0]["content"][0]["content"].append({
        "tag": "img",
        "path": "missing-from-second-bank.png",
        "width": 1,
        "height": 1,
        "sizeUnits": "em",
        "alt": "missing test image",
        "title": "missing test image",
        "collapsible": False,
        "collapsed": False,
        "background": False,
    })
    banks["term_bank"].append(dangling)

    zip_path = tmp_path / bk.ZIP_NAME
    zip_path.write_bytes(
        bk.build_zip(banks, "2026.09.01", manifest=_manifest("2026.09.01"))
    )
    proc = subprocess.run(
        ["node", str(ROOT / "scripts" / "validate_yomitan.mjs"), str(zip_path)],
        capture_output=True,
        text=True,
        check=False,
    )

    assert proc.returncode != 0
    assert "dangling img asset reference: missing-from-second-bank.png" in proc.stderr


def _validate(*args):
    if shutil.which("node") is None:
        pytest.skip("node not available")
    if not (ROOT / "node_modules" / "ajv").exists():
        pytest.skip("node_modules not installed")
    return subprocess.run(
        ["node", str(ROOT / "scripts" / "validate_yomitan.mjs"), *map(str, args)],
        capture_output=True, text=True, check=False,
    )


def _write_editions(tmp_path, banks=None):
    banks = banks or _banks()
    main = tmp_path / bk.ZIP_NAME
    main.write_bytes(bk.build_zip(banks, "2026.08.16", manifest=_manifest()))
    view = tmp_path / bk.KANJI_VIEW_ZIP_NAME
    view.write_bytes(bk.build_zip(
        banks, "2026.08.16", manifest=_manifest(), edition=bk.KANJI_VIEW_EDITION
    ))
    return main, view


def test_node_validator_tells_the_two_editions_apart(tmp_path):
    main, view = _write_editions(tmp_path)
    accepted = _validate("--kanji-view", view)
    assert accepted.returncode == 0, accepted.stderr + accepted.stdout

    view_as_main = _validate(view)
    assert view_as_main.returncode != 0
    assert 'forbidden bank in "Bee\'s Ultimate Kanji Dictionary": kanji_bank_1.json' in view_as_main.stderr

    main_as_view = _validate("--kanji-view", main)
    assert main_as_view.returncode != 0
    assert "forbidden bank" in main_as_view.stderr
    assert "term_bank_1.json" in main_as_view.stderr
    for proc in (view_as_main, main_as_view):
        for field in ("title", "indexUrl", "downloadUrl"):
            assert f"index.json {field} is" in proc.stderr


@pytest.mark.parametrize("name", ["kanji_bank_1.json", "term_meta_bank_1.json", "tag_bank_1.json"])
def test_node_validator_rejects_foreign_banks_in_the_main_zip(tmp_path, name):
    main, _ = _write_editions(tmp_path)
    with zipfile.ZipFile(main, "a") as archive:
        archive.writestr(name, "[]")
    proc = _validate(main)
    assert proc.returncode != 0
    assert f"Dictionary\": {name}" in proc.stderr


def test_node_validator_rejects_a_stat_yomitan_would_hide(tmp_path):
    banks = _banks()
    banks["tag_bank"] = [tag for tag in bk.KANJI_STAT_TAGS if tag[0] != "strokes"]
    _, view = _write_editions(tmp_path, banks)
    proc = _validate("--kanji-view", view)
    assert proc.returncode != 0
    assert "Yomitan would hide it: strokes" in proc.stderr
