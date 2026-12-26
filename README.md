# Bee's Ultimate Kanji Dictionary

[![Discord](https://img.shields.io/discord/754001738184392704?logo=discord&label=Discord)](https://discord.skerritt.blog)

A self-updating Yomitan kanji dictionary built from
[Jiten](https://jiten.moe), with
[KANJIDIC2](https://www.edrdg.org/wiki/index.php/KANJIDIC_Project) fallback
coverage and [KanjiVG](https://kanjivg.tagaini.net/) learning aids.

## Which one do I download?

- **[Main dictionary](https://github.com/bee-san/bees-ultimate-kanji-dictionary/releases/latest/download/bees-ultimate-kanji-dictionary.zip)**
  (`bees-ultimate-kanji-dictionary.zip`): the full card with the pie, furigana
  examples and stroke order, shown with your word results. Most people want this
  one.
- **[Kanji view](https://github.com/bee-san/bees-ultimate-kanji-dictionary/releases/latest/download/bees-ultimate-kanji-dictionary-kanji-view.zip)**
  (`bees-ultimate-kanji-dictionary-kanji-view.zip`): a plain table that opens
  when you click a kanji, and never shows up among your word results.

You can install both. They update separately.

| Main dictionary (場) | Kanji view (場) |
| :---: | :---: |
| ![The main dictionary's card for 場 in official Yomitan at 380px: keyword, reading chips, a Frequency weight pie with ば 61% and じょう 39%, and six common words with furigana and meanings.](docs/images/real-yomitan/ba-main-light.png) | ![The kanji view of 場 in official Yomitan at 380px: a table with the meanings location and place, the readings ジョウ, チョウ and ば, frequency rank, grade, JLPT level and strokes, and below it the frequency weight and six common words as text.](docs/images/real-yomitan/ba-kanji-view-light.png) |

Yomitan and Hachidori draw the kanji view themselves, as a fixed table. It has the
meanings, readings, frequency rank, grade, JLPT level and stroke count, plus the
frequency weight and common words as text. It can't show the pie, furigana, the
meanings of the common words, or this dictionary's stroke-order diagrams and
phonetic families. Those are only in the main dictionary.

**Turn on the kanji view in Yomitan:** import the ZIP under **Settings →
Dictionaries**. Then look up a word and click a kanji in its headword.

**Turn on the kanji view in Hachidori:** import the ZIP under **Settings →
Dictionaries → Add**. Then look up a word and click a kanji in its headword. If
you see the main dictionary's card instead, go to **Settings → Design →
Definitions → Clicked-kanji dictionary** and choose
*Bee's Ultimate Kanji Dictionary (Kanji view)*. To send kanji to a deck of their
own, turn on **Use for kanji** in an Anki Template.

![The kanji view of 場 in Hachidori: readings, meanings and an open Details list with common words, frequency rank and frequency weight.](docs/images/hachidori/ba-kanji-view-light.png)

## Screenshots

The three hero images are genuine, unmodified native-3× screenshots of the exact
dictionary build at commit `0c65652`, imported into the **official Yomitan**
extension (Yomitan Popup Dictionary 26.7.29.0) — real Yomitan search results,
not generated previews.
場 and 生 are fully enriched Jiten entries; a KANJIDIC2-only fallback character
renders a plainer card with just readings, meanings, and stroke data. A
full visual acceptance inventory lives in
[`docs/visual-qa/feature-inventory.md`](docs/visual-qa/feature-inventory.md).

| Enriched entry (生) | Expanded details (生) | Narrow entry (場) |
| :---: | :---: | :---: |
| ![Real Yomitan search result for 生, showing the keyword "life", top reading chips, meanings, and a Frequency weight pie labelled inside its slices with せい, い, なま, う, and Other beside the complete percentage legend.](docs/images/real-yomitan/sei-compact-light.png) | ![The same 生 entry and labelled Frequency weight pie with its complete On and Kun readings expanded below.](docs/images/real-yomitan/sei-expanded-light.png) | ![The 場 entry in a narrow 380px official-Yomitan viewport, showing a compact Frequency weight pie labelled ば and じょう inside its slices to the left of the legend, with disclosures wrapping cleanly without clipping.](docs/images/real-yomitan/ba-narrow-expanded.png) |

The KANJIDIC2 fallback is deliberately plain — no invented pie chart, ranks, or
examples:

![Real Yomitan search result for the KANJIDIC2-only fallback kanji 㐆, showing only the keyword, English meanings, and the stroke count, with no Frequency weight pie and no example vocabulary.](docs/images/real-yomitan/kanjidic2-fallback-compact-light.png)

## Install

1. **Download** `bees-ultimate-kanji-dictionary.zip` from the
   [latest release](https://github.com/bee-san/bees-ultimate-kanji-dictionary/releases/latest)
   (or the kanji view, see [above](#which-one-do-i-download)).
2. In Yomitan open **Settings → Dictionaries → Import** and select the ZIP.
3. Hover a kanji; use Yomitan's dictionary update check to pull newer revisions.

## Features

- Jiten meanings, on/kun readings, frequency ranks, and common vocabulary
  examples grouped by reading (On / Kun / Other), chosen by Jiten rank and
  rendered with furigana.
- A compact **Frequency weight** pie with fit-checked reading labels inside its
  slices and a visible percentage legend. Labels that cannot fit legibly remain
  available in the legend. The build joins Jiten's downloadable Global
  `Word,Form,Rank` CSV to Jiten's kanji-reading groups locally, so a release
  needs no per-word API crawl.
- **KANJIDIC2 fallback** for every character Jiten does not serve (English
  meanings, on/kun readings, stroke count, grade/JLPT), with no invented
  examples, ranks, or reading share.
- Static KanjiVG stroke-order diagrams (high-contrast and motion-free, with
  text fallback) and source-marked phonetic families.
- Accessible, compact CSS scoped to this dictionary's own markers; keyboard and
  screen-reader friendly.
- Android-friendly term-bank sharding, with at most 1,000 ordered entries in
  each `term_bank_N.json`, so constrained imports can advance bank by bank.
- A separate, self-updating ZIP for the kanji view of Yomitan and Hachidori.

## Updating

Yomitan updates in place from the stable updater index and the latest ZIP:

```
https://raw.githubusercontent.com/bee-san/bees-ultimate-kanji-dictionary/main/dist/index.json
https://github.com/bee-san/bees-ultimate-kanji-dictionary/releases/latest/download/bees-ultimate-kanji-dictionary.zip
```

The kanji view has an index and a ZIP of its own, so neither dictionary ever
turns into the other:

```
https://raw.githubusercontent.com/bee-san/bees-ultimate-kanji-dictionary/main/dist/kanji-view/index.json
https://github.com/bee-san/bees-ultimate-kanji-dictionary/releases/latest/download/bees-ultimate-kanji-dictionary-kanji-view.zip
```

Yomitan reads the updater index on demand, sees a newer `revision`, and
re-downloads that ZIP without disturbing your other dictionaries. Both are
released together, once a month at most.

## Limitations and data semantics

- **English only.** Glosses and meanings are English.
- **Kanji-focused, not a full word dictionary.** Each character ships as a
  single structured **term** entry — that rich card (readings, meanings,
  vocabulary, and the Frequency weight pie) is what you see when you scan/hover
  or search the character, the ordinary lookup path. It is not a general JMdict
  vocabulary dictionary.
- **The main ZIP has no native kanji card.** It deliberately ships no
  `kanji_bank`: Yomitan's kanji view is a fixed table that can't show the
  Frequency weight pie. If you want that view, install the
  [kanji view](#which-one-do-i-download) as well or instead.
- **Old forms in the kanji view only name the modern form.** 髙 says "variant of
  高" and has no readings or rank of its own.
- **Character ranks stay separate from word frequencies.** Ranks ship in
  `kanji_meta_bank`, so a word spelled with one kanji keeps its own word rank
  and word-frequency average. The rich kanji card still shows its **Rank** badge.
- **No audio and no pitch accent.**
- **Sources are read once a month.** The release workflow fetches Jiten's kanji
  data and bulk Global frequency CSV, KANJIDIC2, and KanjiVG on the 1st; a release
  appears only when normalized content changes.
- **KANJIDIC2 fallback entries are plain** (meanings, on/kun, stroke count,
  grade/JLPT) with no examples, no frequency rank, and no Frequency weight pie.
- **Frequency weight is rank-derived, not corpus probability.** Canonically
  equivalent duplicate Global CSV triples are collapsed; any canonical
  `Word,Form` pair exported with conflicting ranks is excluded rather than
  guessed. An isolated kanji may use its curated
  Jiten reading-group labels, while a multi-kanji run is restricted to
  KANJIDIC-derived on/kun stems plus rendaku, handakuten, and gemination variants. Only
  one complete unambiguous segmentation is accepted. Rank `r` then contributes
  `1/sqrt(r)`; ranks above 100,000 receive the additional tail factor
  `(100000/r)^2`. Reading totals are normalized to the displayed percentages.
  This CSV-only adaptation omits Jiten's SQL fallback rank for forms absent from
  the export and does not apply Jiten's later 3% pruning/renormalization stage.
  These are matched-form rank-score shares, never observed usage probabilities.
- **Releases pin every build source.** `jiten-global-frequency.csv` is published
  directly, while `source-snapshot.zip` retains the exact dated Jiten payloads,
  sitemap, KANJIDIC2 XML, and pinned-revision KanjiVG files used by the build.
  `SOURCE-LOCK.json` records each member's size and SHA-256. Offline replay
  requires an exact canonical inventory, regular-file modes, and every locked
  size and digest before the verified snapshot is installed. All derived and
  retained-source assets are covered by `SHA256SUMS`; parser exclusions,
  alignment coverage, algorithm IDs, source revisions, and licences are recorded
  in `MANIFEST.json`. Production builds also require at least 6,000 valid
  KanjiVG stroke sets so stale negative-cache markers cannot silently strip a
  large share of the learning-aid media.
- **Frequency weight is omitted** when no bulk row can be uniquely attributed to
  a reading; entry counts are never relabelled as frequency.

## Build and test

```bash
uv venv && . .venv/bin/activate
uv pip install -e . jsonschema
npm install
python -m bees_kanji        # writes build/ + refreshes dist/index.json
python -m pytest -q
```

Optional: `node scripts/validate_yomitan.mjs build/bees-ultimate-kanji-dictionary.zip`
validates the main ZIP against the pinned official Yomitan schemas. Add
`--kanji-view` before the path for the kanji view's ZIP.

## Licences

Generator code is MIT (see `LICENSE`).

The generator includes a glyph-subset copy of **Droid Sans Japanese** © Google
Corporation 2009 for rasterized reading labels. It is distributed under Apache
License 2.0; see `LICENSE-reading-label-font.txt`.

Dictionary **data** is redistributed under CC BY-SA 4.0:

> Dictionary data derived from Jiten (https://jiten.moe), including its Global
> frequency-list CSV, and directly from KANJIDIC2, using JMdict/KANJIDIC data
> from the Electronic Dictionary Research and Development Group (EDRDG). Data
> and the documented rank-weight adaptation are redistributed under CC BY-SA 4.0; see
> https://creativecommons.org/licenses/by-sa/4.0/ and
> https://www.edrdg.org/edrdg/licence.html.

**Stroke-order diagrams and phonetic families** are derived from
[KanjiVG](https://kanjivg.tagaini.net/) © Ulrich Apel, distributed under
CC BY-SA 3.0; the bundled SVGs are sanitized adaptations under the same
share-alike licence.

Both notices (`LICENSE-data.txt` and `LICENSE-kanjivg.txt`) are bundled inside
the main ZIP alongside the data. The kanji view uses nothing from KanjiVG, so it
bundles `LICENSE-data.txt` only.

based on https://skerritt.blog/the-best-noob-kanji-dictionary/ 
