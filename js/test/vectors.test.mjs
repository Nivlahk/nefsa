// Conformance: this implementation must reproduce every field of spec/conformance/nefs-1.0-vectors.json.
// Run from the js folder:  npm test   (or: node test/vectors.test.mjs [path/to/vectors.json])
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import * as nefs from "../nefs.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const file = process.argv[2] || join(here, "..", "..", "spec", "conformance", "nefs-1.0-vectors.json");
const V = JSON.parse(readFileSync(file, "utf8"));

let pass = 0, fail = 0;
const failures = {};
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
function check(group, label, got, want) {
  if (same(got, want)) { pass++; return; }
  fail++;
  (failures[group] = failures[group] || []).push(`${label}\n    got  ${JSON.stringify(got)}\n    want ${JSON.stringify(want)}`);
}
// features are compared as sets of keys, as in the reference (dict equality)
const sortKeys = o => Object.fromEntries(Object.entries(o).sort(([a], [b]) => (a < b ? -1 : 1)));

check("table", "size", nefs.TABLE.size, V.table_size);
for (const e of V.byte_values) {
  const x = parseInt(e.byte, 16);
  const { byte, ...f } = nefs.features(x);
  check("bytes", `0x${e.byte}`, {
    assigned: nefs.TABLE.has(x), symbol: nefs.TABLE.get(x) ?? null, role: nefs.role(x), region: nefs.classifyByte(x),
    class: nefs.phonemeClass(x), voiced: nefs.isVoiced(x), features: sortKeys(f),
  }, { assigned: e.assigned, symbol: e.symbol, role: e.role, region: e.region, class: e.class, voiced: e.voiced, features: sortKeys(e.features) });
}
for (const c of V.ipa) {
  const { bytes, issues } = nefs.encodeReport(c.input);
  const { ipa, invalid } = nefs.decodeReport(bytes);
  check("ipa", JSON.stringify(c.input), {
    bytes: nefs.toHex(bytes), issues, decoded: ipa, canonical_ipa: nefs.canonicalIPA(c.input),
    lossless: nefs.isLossless(c.input), invalid: invalid.map(([i, code]) => [i, code]),
  }, { bytes: c.bytes, issues: c.issues, decoded: c.decoded, canonical_ipa: c.canonical_ipa, lossless: c.lossless, invalid: c.invalid });
}
for (const c of V.sequences) {
  const b = nefs.fromHex(c.bytes), { ipa, invalid } = nefs.decodeReport(b);
  check("sequences", c.bytes, { canonical: nefs.toHex(nefs.canonicalBytes(b)), decoded: ipa, invalid: invalid.map(([i, code]) => [i, code]) },
        { canonical: c.canonical, decoded: c.decoded, invalid: c.invalid });
}

for (const [group, list] of Object.entries(failures)) {
  console.log(`\n${group}: ${list.length} failing`);
  for (const f of list.slice(0, 5)) console.log("  " + f);
}
console.log(`\n${pass} passed, ${fail} failed  (${V.byte_values.length} byte values, ${V.ipa.length} IPA cases, ${V.sequences.length} sequences)`);
process.exit(fail ? 1 : 0);
