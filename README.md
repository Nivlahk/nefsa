# NEFS

**A phoneme data type: one byte per sound, with the sound's features in its bits.**

NEFS encodes speech sounds the way MIDI encodes notes: a small, fixed set of byte values that any program can read without a lookup table. The high nibble of a consonant byte is its place of articulation and the low nibble its manner; voicing is bit 0, [sonorant] is bit 3. Modifiers (aspiration, palatalisation, length and so on) are further bytes, and everything about a syllable — its stress, its tone, the separator that opens it — is written before it.

```
t  = 0x43   column 4 (alveolar), row 3 (voiceless stop)
d  = 0x42   same place, row 2 (voiced stop): one bit apart
k  = 0x83   velar, voiceless stop
t͡ʃ = 0x53   postalveolar affricate
```

This repository holds the **NEFS 1.0 specification** (byte table frozen), its **reference implementation** in Python, a **JavaScript implementation**, and the **conformance vectors** that every implementation must pass.

## Install

```bash
pip install nefs     # Python 3.8+
npm install nefs     # JavaScript: browsers, Node 18+, Deno, Bun
```

No dependencies in either.

## Use

```python
import nefs

nefs.encode("ˈtʃɝtʃ")                  # b'\x00S\xc6\x08S'  (0053c60853)
nefs.decode(bytes.fromhex("0053c60853"))   # 'ˈt͡ʃɜ˞t͡ʃ'

nefs.encode("xan˥˩ku˧˥").hex()          # tones move in front of their syllable
nefs.features(0x53)                    # {'class': 'affricate', 'place': 'postalveolar', 'voiced': False, ...}
nefs.validate(bytes.fromhex("de43"))   # [(0, 'E_ORPHAN', 'modifier 0xDE has no sound before it in its word')]
nefs.is_lossless("kʷʰ")                # True
```

In JavaScript (same behaviour, JavaScript names; see [`js/README.md`](js/README.md)):

```js
import * as nefs from "nefs";

nefs.toHex(nefs.encode("ˈtʃɝtʃ"));        // "0053c60853"
nefs.decode(nefs.fromHex("0053c60853"));   // "ˈt͡ʃɜ˞t͡ʃ"
nefs.features(0x53).class;                 // "affricate"
```

From the shell:

```bash
nefs encode "ˈtʃɝtʃ"        # 0053c60853
nefs decode 0053c60853      # ˈt͡ʃɜ˞t͡ʃ
nefs check "ʰt" "kʷʰa"      # reports problems, one line per input
nefs features 53
```

## How well it works

Measured on PHOIBLE's 3,020 phoneme inventories (3,041 phonemes):

| | NEFS 1.0 | PanPhon | UTF-8 IPA |
|---|---|---|---|
| Inventories fully covered | 98.2% | 75.9% | 100% (text, no features) |
| Bytes per phoneme | 1.41 | 5.44 | 2.16 |
| Inventories where two phonemes get the same code | 0% | 16.0% | 0% |
| Features agreeing with PHOIBLE's coding | 99.7% | 98.2% | — |
| Phonemes with a never-seen base sound whose features a linear model gets all right | 75.0% | 65.3% | 51.6% |

The last row is the point of the design: because a sound's place and manner sit in its bits, a model can place a sound it has never seen next to the sounds it resembles.

## The specification

[`spec/NEFS_Specification_1_0.md`](spec/NEFS_Specification_1_0.md) (also as PDF) defines the byte layer, the structure layer (segments, syllables, canonical form, validity) and IPA interchange. Where the spec and this code disagree, the spec wins. The 1.0 byte table is frozen: later versions may give free bytes a meaning but never move or redefine an assigned one.

## Conformance

[`spec/conformance/nefs-1.0-vectors.json`](spec/conformance/README.md) defines correct behaviour: the meaning of all 256 byte values and the results of encoding, decoding, canonical form, validation and the lossless check on 4,195 IPA strings and 3,783 byte sequences. An implementation in any language conforms when it reproduces every field. Both implementations here pass all 8,235 checks.

## How NEFS changes

Assigned bytes never change meaning, in any future version. Free bytes are assigned only through a public proposal. See [GOVERNANCE.md](GOVERNANCE.md).

## Tests

```bash
pip install -e ".[test]"
pytest                  # includes the conformance vectors
cd js && npm test       # the JavaScript implementation against the same vectors
python scripts/phoible_eval.py --converter src/nefs/_core.py   # coverage on PHOIBLE (downloads it once)
```

## Licence

- Code: [Apache License 2.0](LICENSE).
- Specification: [Creative Commons Attribution 4.0](spec/LICENSE.md).

Anyone may implement NEFS, in any product, free or commercial. If you use it in research, please cite it ([CITATION.cff](CITATION.cff)).
