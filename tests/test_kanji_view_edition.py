"""The kanji-view edition: native kanji data in a ZIP and updater of its own.

It is for readers who open kanji through Yomitan's or Hachidori's kanji view. It
must never appear in term results, never turn into the main dictionary, and never
state a value its sources do not have.
"""
import io
import json
import pathlib
import zipfile

import pytest

import bees_kanji as bk

FIX = pathlib.Path(__file__).resolve().parent.parent / "fixtures"
CHARS = "場男事生行高"
VIEW = bk.KANJI_VIEW_EDITION


def _record(character):
    return bk.normalize_record(
        json.loads((FIX / f"{character}.json").read_text(encoding="utf-8"))
    )


def _banks():
    return bk.build_banks([_record(c) for c in CHARS], aliases={"髙": "高"})


def _read(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        return {name: archive.read(name) for name in archive.namelist()}


def test_zip_holds_native_kanji_data_and_nothing_that_shows_in_term_results():
    members = _read(bk.build_zip(_banks(), "2026.12.26", manifest={}, edition=VIEW))
    assert set(members) == {
        "index.json", "MANIFEST.json", "LICENSE-data.txt",
        "tag_bank_1.json", "kanji_bank_1.json", "kanji_meta_bank_1.json",
    }


def test_index_is_its_own_so_both_can_be_installed_and_each_updates_itself():
    main, view = bk.build_index("1"), bk.build_index("1", VIEW)
    assert view["title"] == "Bee's Ultimate Kanji Dictionary (Kanji view)"
    assert view["indexUrl"] == (
        "https://raw.githubusercontent.com/bee-san/bees-ultimate-kanji-dictionary/"
        "main/dist/kanji-view/index.json"
    )
    assert view["downloadUrl"] == (
        "https://github.com/bee-san/bees-ultimate-kanji-dictionary/releases/latest/"
        "download/bees-ultimate-kanji-dictionary-kanji-view.zip"
    )
    assert view["isUpdatable"] is True
    different = {key for key in main if main[key] != view[key]}
    assert different == {"title", "indexUrl", "downloadUrl", "description"}


def test_rich_character_has_every_stat_its_card_has():
    record = _record("場")
    record["reading_frequency_scores"] = [
        {"reading": "ば", "score": 3.0, "reading_class": "Kun"},
        {"reading": "じょう", "score": 1.0, "reading_class": "On"},
    ]
    character, on, kun, tags, meanings, stats = bk.build_kanji_entry(record)
    assert (character, on, kun, tags) == ("場", "ジョウ チョウ", "ば", "")
    assert meanings == ["location", "place"]
    words = stats.pop("Common words")
    assert stats == {
        "Frequency rank": "57", "Grade": "2", "JLPT": "N3", "strokes": "12",
        "Frequency weight": "ば 75%, じょう 25%",
    }
    assert words.split(", ")[:2] == ["場所 (ばしょ)", "場合 (ばあい)"]
    assert len(words.split(", ")) == len(record["global_words"])


def test_long_reading_tail_is_other_as_in_the_pie():
    record = _record("生")
    record["reading_frequency_scores"] = [
        {"reading": reading, "score": score, "reading_class": "Kun"}
        for reading, score in (("せい", 50), ("い", 20), ("なま", 15), ("う", 10), ("き", 5))
    ]
    assert bk.build_kanji_entry(record)[5]["Frequency weight"] == (
        "せい 50%, い 20%, なま 15%, う 10%, Other 5%"
    )


@pytest.mark.parametrize(("furigana", "shown"), [
    ("場[ば]所[しょ]", "場所 (ばしょ)"),
    ("その場[ば]", "その場 (そのば)"),
    ("手[て]を差[さ]し伸[の]べる", "手を差し伸べる (てをさしのべる)"),
    ("ダメージを与[あた]える", "ダメージを与える (ダメージをあたえる)"),
    # The source leaves 々 without kana here, so there is no whole reading.
    ("忌[いまいま]々しい", "忌々しい"),
    ("ば", "ば"),
])
def test_common_words_show_the_whole_reading_or_none(furigana, shown):
    record = _record("場")
    ruby = bk.parse_furigana(furigana)
    record["global_words"] = [{"surface": "".join(base for base, _ in ruby), "ruby": ruby}]
    assert bk.build_kanji_entry(record)[5]["Common words"] == shown


def test_kanjidic2_only_character_keeps_only_what_kanjidic2_has():
    record = bk.kanjidic2_record("㐆", {"meanings": ["to follow"], "stroke_count": 6})
    assert bk.build_kanji_entry(record) == ["㐆", "", "", "", ["to follow"], {"strokes": "6"}]
    assert bk.build_kanji_meta(record) is None


def test_every_stat_has_a_tag_because_yomitan_hides_the_others():
    tags = {name: category for name, category, *_ in bk.KANJI_STAT_TAGS}
    used = {name for entry in _banks()["kanji_bank"] for name in entry[5]}
    assert used <= set(tags)
    # the {stroke-count} Anki marker reads "strokes" from the "misc" stats
    assert tags["strokes"] == "misc"


def test_large_banks_are_split_like_the_main_term_bank():
    banks = _banks()
    banks["kanji_bank"] = [[chr(0x4E00 + i), "", "", "", ["x"], {}] for i in range(2_001)]
    banks["kanji_meta_bank"] = [[chr(0x4E00 + i), "freq", i + 1] for i in range(1_001)]
    sizes = {name: len(rows) for name, rows in bk.iter_bank_members(banks, VIEW)}
    assert sizes == {
        "tag_bank_1.json": len(bk.KANJI_STAT_TAGS),
        "kanji_bank_1.json": 1_000, "kanji_bank_2.json": 1_000, "kanji_bank_3.json": 1,
        "kanji_meta_bank_1.json": 1_000, "kanji_meta_bank_2.json": 1,
    }


def test_manifest_names_only_what_the_edition_ships():
    args = {
        "revision": "1", "content_hash": "h", "date": "2026-12-26",
        "source_counts": {"jiten": 1, "kanjidic2": 1},
        "enrichment_counts": {"strokes": 1, "families": 1, "assets": 1},
        "sitemap_size": 1, "code_revision": "c",
    }
    main, view = bk.build_manifest(**args), bk.build_manifest(**args, edition=VIEW)
    assert view["title"] == bk.KANJI_VIEW_TITLE
    assert view["downloadUrl"].endswith(bk.KANJI_VIEW_ZIP_NAME)
    assert "KanjiVG" not in json.dumps(view) and "kanjivg" not in view["sources"]
    assert view["records"] == main["records"]
    assert "kanjivg" in main["sources"] and "enrichment" in main


def test_content_hashes_are_separate():
    banks = _banks()
    main, view = bk.content_hash(banks), bk.content_hash(banks, edition=VIEW)
    banks["kanji_bank"] = banks["kanji_bank"][1:]
    assert bk.content_hash(banks) == main, "kanji entries are not part of the main ZIP"
    assert bk.content_hash(banks, edition=VIEW) != view


def test_zip_is_reproducible():
    build = [bk.build_zip(_banks(), "1", manifest={"a": 1}, edition=VIEW) for _ in range(2)]
    assert build[0] == build[1]
