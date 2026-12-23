"""Build the NEFS 1.0 conformance vectors from the reference implementation.

    python scripts/make_vectors.py            # writes spec/conformance/nefs-1.0-vectors.json

The vectors are what every NEFS implementation must reproduce: the frozen
table, the features and role of all 256 byte values, and the results of
encoding, decoding, canonical form, validation and the lossless check on a
fixed set of inputs. The inputs are built from the table itself (every
symbol, every base with common modifiers, tied pairs, aliases, worked
examples from the specification) plus seeded random IPA strings and byte
sequences, so the file is the same on every run.
"""
from __future__ import annotations

import json
import random
import sys
import unicodedata
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import nefs                                  # noqa: E402
from nefs import _core as N                  # noqa: E402

warnings.simplefilter("ignore")
OUT = ROOT / "spec" / "conformance" / "nefs-1.0-vectors.json"
rng = random.Random(20261222)
T = N._NEFS_TO_IPA


def ipa_case(s: str) -> dict:
    b, issues = nefs.encode_report(s)
    text, dissues = nefs.decode_report(b)
    return {"input": s, "bytes": b.hex(),
            "issues": [[pos, sym, kind] for pos, sym, kind in issues],
            "decoded": text, "canonical_ipa": nefs.canonical_ipa(s),
            "lossless": nefs.is_lossless(s),
            "invalid": [[i, code] for i, code, _ in dissues]}


def seq_case(b: bytes) -> dict:
    text, issues = nefs.decode_report(b)
    return {"bytes": b.hex(), "canonical": nefs.canonical_bytes(b).hex(), "decoded": text,
            "invalid": [[i, code] for i, code, _ in issues]}


# ---- IPA inputs ----------------------------------------------------------------------------
bases = [b for b in sorted(T) if N.role(b) == "base"]
postfix = [b for b in sorted(T) if N.role(b) == "postfix"]
common = ["ʰ", "ʷ", "ʲ", "ː", "\u0303", "\u0325", "\u0329", "\u032A", "ˀ", "ʼ", "\u031A", "ˠ"]
stops = [T[b] for b in bases if N.phoneme_class(b) == "stop"]
fricatives = [T[b] for b in bases if N.phoneme_class(b) == "fricative"]
vowels = [T[b] for b in bases if N.phoneme_class(b) == "vowel"]

inputs: list = []
inputs += [T[b] for b in sorted(T)]                                    # every symbol alone
inputs += [T[b] + m for b in bases for m in common]                    # every base with common modifiers
inputs += [T[b] + T[m] for b in rng.sample(bases, 40) for m in postfix]  # some bases with every modifier
inputs += [s + N.TIE + f for s in stops for f in fricatives if rng.random() < 0.25]   # tied pairs
inputs += [v + N.TIE + w for v in vowels for w in vowels if rng.random() < 0.05]      # tied vowels
inputs += list(N._CANONICAL) + list(N._AFFRICATE_SPELLINGS)            # every alias and affricate spelling
inputs += [k + "a" for k in N._CANONICAL] + ["a" + k for k in N._CANONICAL]
inputs += [                                                            # worked examples and edge cases
    "", " ", "  a  b  ", "a\tb\nc", "a\u00a0b", "ˈtʃɝtʃ", "nʌt.ʃɛl", "tʃɛɹ", "t͡s", "a‿b", "kʷʰ", "kʷʰa", "ʰt",
    "ma˥", "ni˨˩˦xaʊ˨˩˦", "ˈma˥ma˩", "ꜜma˥", "ʃaŋˈxaɪ˥˩", "pi.a˥no", "pan.ku˧", "ma˥.ma˩", "tʰa˥ tʰa˩",
    "ŋ̍˧", "xan˥˩ku˧˥", "ˈwɑtɚ", "bəˈnænə", "ˈtɛləˌfoʊn", "ˌmaːˈloi̯taˈɦa", "↗ma ↘ma", "ma‖ma|ma",
    "ˈˈa", "a˥˥", "˥", "ˈ", "ꜛa", "↓a", "↑a", "tʃʃ", "t̠ʃ", "d̠ʒ", "ʦʰ", "ɫ", "ɚ", "ɝ", "g", "R", "ᶣ",
    "kæt", "ɡʌk", "ʔ", "ᶑ", "ɧ", "ʍ", "ɥ", "ɕʑ", "ɬɮ", "t̪θ", "d̪ð", "pf", "bv", "a.b", "a..b", ".a.",
    "A", "D♯", "0", "Mk", "Au", "Vc", "Ef", "1A", "4C♯", "a1A", "a1AMk", "1", "Mk", "aMk", "ab😀c", "ă",
    "é", "ç", "n̩", "n̍", "ŋ̊", "ʈʂ", "ʈ͡ʂ", "q͡χ", "k͡x", "c͡ç", "ɟ͡ʝ", "d͡z", "d͡ʑ", "t͡ɕ", "ʨ", "ʥ",
]
# random IPA: table symbols, ties, spaces and a few symbols NEFS does not map
pool = [T[b] for b in sorted(T) if T[b] not in ("0", "1", "2", "3", "4", "5")] + [N.TIE, " ", "‿", "@", "9", "x"]
weights = [3 if N.role(b) == "base" else 1 for b in sorted(T) if T[b] not in ("0", "1", "2", "3", "4", "5")] + [1, 2, 1, 1, 1, 1]
for _ in range(1500):
    inputs.append("".join(rng.choices(pool, weights, k=rng.randint(1, 12))))
seen, ipa = set(), []
for s in inputs:
    if s not in seen:
        seen.add(s); ipa.append(ipa_case(s))

# ---- byte sequences ------------------------------------------------------------------------
seqs = [bytes([x]) for x in range(256)]                                # every byte alone, free ones too
seqs += [bytes([a, b]) for a in (0x43, 0xA7, 0x0F, 0x00, 0x5F, 0x1F, 0xA9) for b in range(256)]
structural = [0x00, 0x02, 0x0F, 0x1F, 0x5F, 0x9F, 0xAF, 0xE3, 0xFF, 0xF0, 0xF3, 0xF1, 0xF2,
              0xA9, 0xAA, 0xB9, 0xAD, 0xBD, 0xCD, 0xDD, 0xE0, 0xE1, 0x4F, 0xDE, 0x7E]
segs_ = [0x43, 0x51, 0x42, 0x50, 0xA7, 0xA4, 0xF4, 0x48, 0x83, 0x53, 0x13]
for _ in range(2000):
    n = rng.randint(1, 10)
    seqs.append(bytes(rng.choice(structural + segs_ + [rng.randrange(256)]) for _ in range(n)))
seen, sequences = set(), []
for b in seqs:
    if b not in seen:
        seen.add(b); sequences.append(seq_case(b))

# ---- every byte value ----------------------------------------------------------------------
byte_values = []
for x in range(256):
    f = nefs.features(x)
    byte_values.append({"byte": f"{x:02x}", "assigned": x in T, "symbol": T.get(x), "role": N.role(x),
                        "region": N.classify_byte(x), "class": N.phoneme_class(x), "voiced": N.is_voiced(x),
                        "features": {k: v for k, v in f.items() if k != "byte"}})

doc = {
    "spec": f"NEFS {nefs.SPEC_VERSION}",
    "about": "Conformance vectors: every NEFS 1.0 implementation must reproduce every field below. "
             "See README.md in this folder for what each field means.",
    "generated_by": f"nefs {nefs.__version__} (Python reference implementation), scripts/make_vectors.py",
    "table_size": len(T),
    "byte_values": byte_values,
    "ipa": ipa,
    "sequences": sequences,
}
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=None, separators=(",", ":")) + "\n", encoding="utf-8")
print(f"{OUT.relative_to(ROOT)}: {len(byte_values)} byte values, {len(ipa)} IPA cases, {len(sequences)} sequences, "
      f"{OUT.stat().st_size / 1024:.0f} KB")
