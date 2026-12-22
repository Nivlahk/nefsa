# Changelog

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
