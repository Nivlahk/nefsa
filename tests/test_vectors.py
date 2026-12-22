"""The reference implementation must reproduce spec/conformance/nefs-1.0-vectors.json exactly.

If a change to the code makes this fail, either the change is a bug or the
specification changed; the vectors are only regenerated (scripts/make_vectors.py)
for a new version of the spec.
"""
import json
import warnings
from pathlib import Path

import nefs
from nefs import _core as N

warnings.simplefilter("ignore")
V = json.loads((Path(__file__).resolve().parents[1] / "spec" / "conformance" / "nefs-1.0-vectors.json").read_text("utf-8"))


def test_table():
    assert V["table_size"] == len(nefs.TABLE)
    for e in V["byte_values"]:
        x = int(e["byte"], 16)
        assert e["assigned"] == (x in nefs.TABLE) and e["symbol"] == nefs.TABLE.get(x)


def test_byte_values():
    for e in V["byte_values"]:
        x = int(e["byte"], 16)
        f = {k: v for k, v in nefs.features(x).items() if k != "byte"}
        got = {"role": N.role(x), "region": N.classify_byte(x), "class": N.phoneme_class(x), "voiced": N.is_voiced(x), "features": f}
        assert got == {k: e[k] for k in got}, e["byte"]


def test_ipa():
    bad = []
    for c in V["ipa"]:
        b, issues = nefs.encode_report(c["input"])
        text, dissues = nefs.decode_report(b)
        got = {"bytes": b.hex(), "issues": [list(x) for x in issues], "decoded": text,
               "canonical_ipa": nefs.canonical_ipa(c["input"]), "lossless": nefs.is_lossless(c["input"]),
               "invalid": [[i, code] for i, code, _ in dissues]}
        if got != {k: c[k] for k in got}:
            bad.append(c["input"])
    assert not bad, bad[:10]


def test_sequences():
    bad = []
    for c in V["sequences"]:
        b = bytes.fromhex(c["bytes"])
        text, issues = nefs.decode_report(b)
        got = {"canonical": nefs.canonical_bytes(b).hex(), "decoded": text, "invalid": [[i, code] for i, code, _ in issues]}
        if got != {k: c[k] for k in got}:
            bad.append(c["bytes"])
    assert not bad, bad[:10]
