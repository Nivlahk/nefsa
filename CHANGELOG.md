# Changelog

## 2026-12-22

No change to the specification or the byte table.

- **JavaScript implementation** (`js/`, npm package `nefs` 1.0.0): the full API of the reference implementation, no dependencies, TypeScript types.
- **Conformance vectors** (`spec/conformance/nefs-1.0-vectors.json`): 256 byte values, 4,195 IPA strings and 3,783 byte sequences with their expected results; both implementations pass all 8,235 checks. `scripts/make_vectors.py` regenerates them reproducibly.
- **GOVERNANCE.md**: assigned bytes never change; free bytes are assigned through a public proposal (issue template included).

## 1.0.0 — 2026-12-21

First release of the specification with its byte table frozen, and of the
reference implementation as the `nefs` package.

- One byte per base sound; six affricates with bytes of their own
  (t͡ʃ d͡ʒ p͡f b͡v t̪͡θ d̪͡ð).
- Everything about a syllable comes before it: tones open their syllable;
  IPA tone letters are moved on encoding and decoding.
- One syllable separator, `0x1F`, spelled ".".
- Canonical form (`canonical_bytes`) and validation (`validate`) per spec §9.
- Features read through the spec's exception tables (`features`).
- Command line: `nefs encode | decode | check | features`.

Earlier drafts (v3, v4.1, v4.2) were developed in the Phylph repository.
