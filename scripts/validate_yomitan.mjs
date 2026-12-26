#!/usr/bin/env node
// Validate a built Yomitan ZIP against the pinned official schemas.
//
// Usage: node scripts/validate_yomitan.mjs [--kanji-view] <path-to-dictionary.zip>
//
// Without a flag the ZIP must be the main dictionary; with --kanji-view it must
// be the kanji-view edition. Each has its own title, updater and set of banks.
//
// Checks:
//   - data JSON, index.json, styles.css and the LICENSE notices are at the ZIP
//     root (Yomitan requires bank JSON at the root); the only permitted
//     subfolder members are the main edition's media assets
//   - the ZIP holds exactly its edition's kinds of banks, and its updater URLs
//     are its own
//   - index.json and every sequential bank validate against schemas/*.json
//     using JSON Schema draft-07 (ajv)
//   - every stat of the kanji-view edition is named by its tag bank (Yomitan
//     silently hides one that is not)
//   - every bundled kanjivg/*.svg is sanitized (no <script>, kvg: attrs, xlink,
//     event handlers, or external <image>)
//   - every structured-content img path referenced by the term bank resolves to
//     a bundled asset (no dangling media references)
//
// Dependencies: ajv, adm-zip (installed on demand by the workflow / dev setup).

import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const AdmZip = require("adm-zip");
const Ajv = require("ajv");

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, "..");
const schemaDir = join(root, "schemas");

const args = process.argv.slice(2);
const kanjiView = args[0] === "--kanji-view";
if (kanjiView) args.shift();
const zipPath = args[0];
if (!zipPath || args.length !== 1) {
  console.error("usage: validate_yomitan.mjs [--kanji-view] <dictionary.zip>");
  process.exit(2);
}

const TITLE = "Bee's Ultimate Kanji Dictionary";
const REPO = "bee-san/bees-ultimate-kanji-dictionary";

const bankGroup = (kind, entryLimit) => ({
  label: kind.replaceAll("_", " "),
  pattern: new RegExp(`^${kind}_([1-9][0-9]*)\\.json$`),
  schema: `dictionary-${kind.replaceAll("_", "-")}-v3-schema.json`,
  entryLimit,
});

// The main edition must NOT ship native kanji entries: Yomitan's kanji-click
// flow routes to its fixed native renderer, which would supersede the rich
// structured term card. Its character ranks belong in kanji_meta_bank, never in
// term_meta_bank, where they would enter word-frequency averages. The
// kanji-view edition is the reverse: native kanji entries, and no term bank, so
// it never shows up in term results.
const EDITION = kanjiView
  ? {
      title: `${TITLE} (Kanji view)`,
      zipName: "bees-ultimate-kanji-dictionary-kanji-view.zip",
      indexPath: "dist/kanji-view/index.json",
      expectedRoot: ["index.json", "MANIFEST.json", "LICENSE-data.txt"],
      bankGroups: [
        bankGroup("tag_bank", null),
        bankGroup("kanji_bank", 1000),
        bankGroup("kanji_meta_bank", 1000),
      ],
    }
  : {
      title: TITLE,
      zipName: "bees-ultimate-kanji-dictionary.zip",
      indexPath: "dist/index.json",
      expectedRoot: ["index.json", "MANIFEST.json", "styles.css", "LICENSE-data.txt"],
      bankGroups: [bankGroup("term_bank", 1000), bankGroup("kanji_meta_bank", null)],
    };
const ANY_BANK = /_bank_[^/]*\.json$/;

const SCHEMA_FOR = {
  "index.json": "dictionary-index-schema.json",
};

function loadSchema(name) {
  return JSON.parse(readFileSync(join(schemaDir, name), "utf-8"));
}

const zip = new AdmZip(zipPath);
const names = zip.getEntries().map((e) => e.entryName);
const nameSet = new Set(names);

let ok = true;

// Only media assets may live in a subfolder; everything else is root-only.
// Permitted media: sanitized KanjiVG stroke SVGs and per-entry
// rank-derived Frequency weight PNG charts.
const MEDIA_MEMBER = /^(?:kanjivg\/[0-9a-f]+\.svg|reading-frequency\/[0-9a-f]+\.png)$/;
for (const name of names) {
  if (name.includes("/") && (kanjiView || !MEDIA_MEMBER.test(name))) {
    console.error(`FAIL: unexpected non-root member: ${name}`);
    ok = false;
  }
}
for (const want of EDITION.expectedRoot) {
  if (!nameSet.has(want)) {
    console.error(`FAIL: missing expected member: ${want}`);
    ok = false;
  }
}
for (const name of names.filter((name) => ANY_BANK.test(name))) {
  if (!EDITION.bankGroups.some((group) => group.pattern.test(name))) {
    console.error(`FAIL: forbidden bank in "${EDITION.title}": ${name}`);
    ok = false;
  }
}

// Bundled SVG assets must be sanitized and license notice present when shipped.
const svgAssets = names.filter((n) => n.startsWith("kanjivg/"));
if (svgAssets.length > 0 && !nameSet.has("LICENSE-kanjivg.txt")) {
  console.error("FAIL: KanjiVG assets present but LICENSE-kanjivg.txt missing");
  ok = false;
}
const FORBIDDEN = [/<script/i, /kvg:/, /xlink/i, /\son\w+=/i, /<image/i, /<!doctype/i];
for (const asset of svgAssets) {
  const text = zip.readAsText(asset);
  for (const re of FORBIDDEN) {
    if (re.test(text)) {
      console.error(`FAIL: unsanitized content ${re} in ${asset}`);
      ok = false;
    }
  }
}

// Fail fast within each invalid schema branch. This preserves complete draft-07
// validation while avoiding enormous discarded error arrays for the many oneOf
// alternatives in a production structured-content bank.
const ajv = new Ajv({ allErrors: false, strict: false });
const parsedMembers = new Map();

for (const [member, schemaName] of Object.entries(SCHEMA_FOR)) {
  if (!nameSet.has(member)) continue;
  const data = JSON.parse(zip.readAsText(member));
  parsedMembers.set(member, data);
  const validate = ajv.compile(loadSchema(schemaName));
  if (!validate(data)) {
    ok = false;
    console.error(`FAIL: ${member} does not match ${schemaName}`);
    for (const err of validate.errors.slice(0, 5)) {
      console.error(`   ${err.instancePath} ${err.message}`);
    }
  } else {
    const count = Array.isArray(data) ? data.length : 1;
    console.log(`OK: ${member} (${count} entries) matches ${schemaName}`);
  }
}

// An edition updates itself and must never turn into the other one.
const index = parsedMembers.get("index.json") ?? {};
for (const [field, want] of Object.entries({
  title: EDITION.title,
  indexUrl: `https://raw.githubusercontent.com/${REPO}/main/${EDITION.indexPath}`,
  downloadUrl: `https://github.com/${REPO}/releases/latest/download/${EDITION.zipName}`,
})) {
  if (index[field] !== want) {
    console.error(`FAIL: index.json ${field} is ${JSON.stringify(index[field])}, not ${JSON.stringify(want)}`);
    ok = false;
  }
}

const bankMembers = new Map();
for (const group of EDITION.bankGroups) {
  const members = names
    .map((name) => {
      const match = group.pattern.exec(name);
      return match ? { name, number: Number(match[1]) } : null;
    })
    .filter(Boolean)
    .sort((a, b) => a.number - b.number);
  bankMembers.set(group.label, members);

  if (members.length === 0) {
    console.error(`FAIL: no ${group.label} members found`);
    ok = false;
    continue;
  }
  const expectedNumbers = members.map((_member, index) => index + 1);
  if (members.some((member, index) => member.number !== expectedNumbers[index])) {
    console.error(
      `FAIL: ${group.label} members are not contiguous from 1: ` +
        members.map((member) => member.name).join(", ")
    );
    ok = false;
  }

  const validate = ajv.compile(loadSchema(group.schema));
  for (const [index, member] of members.entries()) {
    const data = JSON.parse(zip.readAsText(member.name));
    parsedMembers.set(member.name, data);
    if (!validate(data)) {
      ok = false;
      console.error(`FAIL: ${member.name} does not match ${group.schema}`);
      for (const err of validate.errors.slice(0, 5)) {
        console.error(`   ${err.instancePath} ${err.message}`);
      }
      continue;
    }
    if (group.entryLimit !== null) {
      const isFinal = index === members.length - 1;
      if (
        data.length === 0 ||
        data.length > group.entryLimit ||
        (!isFinal && data.length !== group.entryLimit)
      ) {
        console.error(
          `FAIL: ${member.name} has ${data.length} entries; ` +
            `non-final banks must have ${group.entryLimit} and the final bank 1-${group.entryLimit}`
        );
        ok = false;
        continue;
      }
    }
    console.log(`OK: ${member.name} (${data.length} entries) matches ${group.schema}`);
  }
}

// Every referenced structured-content img path must resolve to a bundled asset.
const termBanks = bankMembers.get("term bank") || [];
if (termBanks.length > 0) {
  const referenced = new Set();
  const walk = (node) => {
    if (Array.isArray(node)) {
      node.forEach(walk);
    } else if (node && typeof node === "object") {
      if (node.tag === "img" && typeof node.path === "string") {
        referenced.add(node.path);
      }
      for (const v of Object.values(node)) walk(v);
    }
  };
  for (const member of termBanks) {
    walk(parsedMembers.get(member.name));
  }
  for (const path of referenced) {
    if (!nameSet.has(path)) {
      console.error(`FAIL: dangling img asset reference: ${path}`);
      ok = false;
    }
  }
  console.log(`OK: ${referenced.size} referenced img assets all resolve`);
}

if (kanjiView) {
  const read = (label) =>
    (bankMembers.get(label) || []).flatMap((member) => parsedMembers.get(member.name));
  const tags = new Set(read("tag bank").map(([name]) => name));
  const stats = new Set(read("kanji bank").flatMap((entry) => Object.keys(entry[5])));
  for (const stat of stats) {
    if (!tags.has(stat)) {
      console.error(`FAIL: kanji stat without a tag, Yomitan would hide it: ${stat}`);
      ok = false;
    }
  }
  console.log(`OK: ${stats.size} kanji stats, ${tags.size} tags`);
}

// The source/revision manifest must be present, valid JSON, and carry the core
// provenance fields so a released package is always traceable to its sources.
if (nameSet.has("MANIFEST.json")) {
  try {
    const m = JSON.parse(zip.readAsText("MANIFEST.json"));
    for (const field of ["revision", "contentHash", "buildDate", "sources", "records"]) {
      if (!(field in m)) {
        console.error(`FAIL: MANIFEST.json missing field: ${field}`);
        ok = false;
      }
    }
    if (m.sources && (!m.sources.jiten || !m.sources.kanjidic2)) {
      console.error("FAIL: MANIFEST.json missing source provenance (jiten/kanjidic2)");
      ok = false;
    } else {
      console.log("OK: MANIFEST.json carries revision + source provenance");
    }
  } catch (e) {
    console.error(`FAIL: MANIFEST.json is not valid JSON: ${e.message}`);
    ok = false;
  }
}

if (!ok) {
  console.error("Yomitan validation FAILED");
  process.exit(1);
}
console.log("Yomitan validation passed");
