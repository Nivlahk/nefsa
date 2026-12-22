"""Command line: ``nefs encode``, ``nefs decode``, ``nefs check``, ``nefs features``.

    $ nefs encode "ˈtʃɝtʃ"
    0053c60853
    $ nefs decode 0053c60853
    ˈt͡ʃɜ˞t͡ʃ
    $ nefs check "ʰt"
    E_ORPHAN at byte 0: modifier 0xDE has no sound before it in its word
    $ nefs features 53
"""
from __future__ import annotations

import argparse
import json
import sys
import warnings

from . import __version__, decode_report, encode_report, features, validate


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="nefs", description="NEFS 1.0 phoneme encoding")
    ap.add_argument("--version", action="version", version=f"nefs {__version__} (spec 1.0)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("encode", help="IPA to NEFS bytes (hex)")
    e.add_argument("ipa", nargs="+")
    d = sub.add_parser("decode", help="NEFS bytes (hex) to IPA")
    d.add_argument("hex", nargs="+")
    c = sub.add_parser("check", help="encode IPA and report every problem")
    c.add_argument("ipa", nargs="+")
    f = sub.add_parser("features", help="the features of one byte (hex)")
    f.add_argument("byte")
    a = ap.parse_args(argv)
    warnings.simplefilter("ignore")
    problems = 0
    if a.cmd == "encode":
        for s in a.ipa:
            out, issues = encode_report(s)
            print(out.hex())
            for pos, sym, kind in issues:
                problems += 1
                print(f"  {kind}: {sym!r} at position {pos}", file=sys.stderr)
    elif a.cmd == "decode":
        for h in a.hex:
            text, issues = decode_report(bytes.fromhex(h))
            print(text)
            for i, code, why in issues:
                problems += 1
                print(f"  {code} at byte {i}: {why}", file=sys.stderr)
    elif a.cmd == "check":
        for s in a.ipa:
            out, issues = encode_report(s)
            found = [f"{kind}: {sym!r} at position {pos}" for pos, sym, kind in issues]
            found += [f"{code} at byte {i}: {why}" for i, code, why in validate(out)]
            print(f"{s}\t{out.hex()}\t" + ("ok" if not found else "; ".join(found)))
            problems += len(found)
    elif a.cmd == "features":
        print(json.dumps(features(int(a.byte, 16)), ensure_ascii=False, indent=1))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
