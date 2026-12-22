#!/usr/bin/env python3
"""
Evaluate the NEFS converter on PHOIBLE (3,020 phoneme inventories, ~2,100 languages).

For every distinct phoneme in PHOIBLE: encode IPA -> NEFS, record any IPA symbol the
converter cannot map, whether it round-trips IPA -> NEFS -> IPA unchanged, and how many
bytes it takes. Then, per inventory: does every phoneme map, and do two different
phonemes of the same language end up with identical bytes?

Outputs (in tests/out/):
  nefs_phoible_phonemes.csv   one row per phoneme: hex bytes, byte count, unmapped, lossless
  nefs_phoible_summary.json   the headline numbers
  nefs_phoible_collisions.csv same-byte phoneme groups, with how many inventories have each

Optional, for progress bars:   pip install tqdm
Run (repo root):     python tests/nefs_phoible_eval.py [--converter nefs_converter_v4.py]
"""
import argparse, collections, csv, importlib.util, io, json, sys, unicodedata, urllib.request, warnings, zipfile
from pathlib import Path
try:
    from tqdm import tqdm
except ImportError:                       # progress bars are optional
    def tqdm(it=None, **k):
        return it if it is not None else type("T", (), {"update": lambda *a: None, "__enter__": lambda s: s, "__exit__": lambda *a: None})()

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CACHE, OUT = HERE / ".cache", HERE / "out"
PHOIBLE_ZIP = "https://github.com/phoible/dev/raw/master/data/phoible.csv.zip"


def load_converter(path):
    spec = importlib.util.spec_from_file_location("nefs_under_test", path)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod.NEFSConverter()


def phoible_rows():
    CACHE.mkdir(exist_ok=True)
    z = CACHE / "phoible.csv.zip"
    if not z.exists():
        with urllib.request.urlopen(PHOIBLE_ZIP) as r, open(z, "wb") as f:
            total = int(r.headers.get("Content-Length") or 0)
            with tqdm(total=total, unit="B", unit_scale=True, desc="PHOIBLE download") as bar:
                while chunk := r.read(1 << 16):
                    f.write(chunk); bar.update(len(chunk))
    with zipfile.ZipFile(z) as zf:
        name = next(n for n in zf.namelist() if n.endswith(".csv"))
        return list(csv.DictReader(io.TextIOWrapper(zf.open(name), encoding="utf8")))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--converter", default=str(ROOT / "src" / "nefs" / "_core.py"))
    args = ap.parse_args()
    conv = load_converter(args.converter)
    OUT.mkdir(exist_ok=True)

    rows = phoible_rows()
    inv = collections.defaultdict(set)
    for x in tqdm(rows, desc="Reading PHOIBLE", unit="row"):
        inv[x["InventoryID"]].add(x["Phoneme"])
    phonemes = sorted({p for s in inv.values() for p in s})

    res = {}
    for p in tqdm(phonemes, desc="Encoding phonemes", unit="ph"):
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            b = conv.ipa_to_nefs(p)
        unm = [str(x.message).split("'")[1] for x in w if "unmapped IPA" in str(x.message)]
        tie = sum("has no affricate byte" in str(x.message) for x in w)   # spec v4.2 §10.2: a lost tie is reported
        bad = sorted({str(x.message).split(": ")[1].split(" ")[0] for x in w if ": E_" in str(x.message)})   # §9.3 codes
        res[p] = dict(hex=b.hex(), n=len(b), unmapped=unm, tie_lost=tie, invalid=" ".join(bad), lossless=conv.is_lossless(p))

    occ = collections.Counter(p for s in inv.values() for p in s)
    clean = coll = 0
    groups = collections.Counter()
    for s in tqdm(inv.values(), desc="Checking inventories", unit="inv"):
        if not any(res[p]["unmapped"] for p in s): clean += 1
        by = collections.defaultdict(list)
        for p in s: by[res[p]["hex"]].append(p)
        hit = [sorted(l) for l in by.values() if len(l) > 1]
        if hit: coll += 1
        for l in hit: groups[" = ".join(l)] += 1

    N, P, T = len(inv), len(phonemes), sum(occ.values())
    unm_inv = collections.defaultdict(set)
    for i, s in inv.items():
        for p in s:
            for c in res[p]["unmapped"]: unm_inv[c].add(i)
    summary = {
        "converter": Path(args.converter).name,
        "inventories": N, "distinct_phonemes": P, "phoneme_occurrences": T,
        "inventories_fully_mapped_pct": round(100 * clean / N, 1),
        "inventories_with_same_byte_collision_pct": round(100 * coll / N, 1),
        "occurrences_single_byte_pct": round(100 * sum(c for p, c in occ.items() if res[p]["n"] == 1) / T, 1),
        "occurrences_fully_mapped_pct": round(100 * sum(c for p, c in occ.items() if not res[p]["unmapped"]) / T, 1),
        "occurrences_tie_lost_pct": round(100 * sum(c for p, c in occ.items() if res[p]["tie_lost"]) / T, 1),
        "occurrences_invalid_alone_pct": round(100 * sum(c for p, c in occ.items() if res[p]["invalid"]) / T, 1),
        "invalid_alone_by_code": dict(collections.Counter(code for p in res for code in res[p]["invalid"].split()).most_common()),
        "distinct_phonemes_lossless_pct": round(100 * sum(r["lossless"] for r in res.values()) / P, 1),
        "unmapped_symbols": {f"{c} U+{ord(c):04X} {unicodedata.name(c, '?')}": len(s)
                             for c, s in sorted(unm_inv.items(), key=lambda kv: -len(kv[1]))},
    }
    with open(OUT / "nefs_phoible_phonemes.csv", "w", newline="", encoding="utf8") as f:
        wr = csv.writer(f); wr.writerow(["phoneme", "nefs_hex", "nbytes", "unmapped", "invalid", "lossless", "inventories"])
        for p in phonemes:
            r = res[p]; wr.writerow([p, r["hex"], r["n"], " ".join(r["unmapped"]), r["invalid"], r["lossless"], occ[p]])
    with open(OUT / "nefs_phoible_collisions.csv", "w", newline="", encoding="utf8") as f:
        wr = csv.writer(f); wr.writerow(["same_bytes", "inventories"])
        for k, c in groups.most_common(): wr.writerow([k, c])
    (OUT / "nefs_phoible_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf8")

    print(f"\n{summary['converter']} on PHOIBLE ({N} inventories, {P} distinct phonemes)")
    print(f"  inventories fully mapped          : {summary['inventories_fully_mapped_pct']}%")
    print(f"  inventories with same-byte pairs  : {summary['inventories_with_same_byte_collision_pct']}%")
    print(f"  phoneme occurrences in one byte   : {summary['occurrences_single_byte_pct']}%")
    print(f"  phoneme occurrences fully mapped  : {summary['occurrences_fully_mapped_pct']}%")
    print(f"  occurrences with a lost tie       : {summary['occurrences_tie_lost_pct']}%")
    print(f"  occurrences invalid on their own  : {summary['occurrences_invalid_alone_pct']}%  "
          + ", ".join(f"{k} {v}" for k, v in summary["invalid_alone_by_code"].items()))
    print(f"  distinct phonemes lossless        : {summary['distinct_phonemes_lossless_pct']}%")
    print("  most common unmapped              :", ", ".join(f"{k.split()[0]} ({v})" for k, v in list(summary["unmapped_symbols"].items())[:8]))
    print(f"  results in {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
