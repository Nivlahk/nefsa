# How NEFS changes

NEFS is meant to be built on, so it has to hold still. These are the rules for changing it.

## What never changes

- **An assigned byte keeps its meaning forever.** The 194 assignments of NEFS 1.0 will not be moved, removed or redefined in any later version, 2.0 included. Data encoded today decodes the same way in every future version.
- **The bit layout of the byte layer** (place in the high nibble, manner in the low nibble, voicing and [sonorant] bits) is fixed.

## What can change, and how

| Change | Version | How |
|---|---|---|
| A free byte gets a meaning | 1.x (minor) | Public proposal, below |
| A new alias for input (e.g. another spelling of an existing sound) | 1.x | Public proposal |
| Clearer wording of the spec, with no change in behaviour | 1.0.x (patch) | Pull request |
| Correcting a wrong feature value of an assigned byte (its meaning and spelling stay) | 1.0.x (patch) | Issue, with evidence; new vectors |
| A fix where an implementation disagrees with the spec | implementation release | Issue or pull request; the spec wins |
| A change to the canonical form, validity rules or structure layer | 2.0 only | Public proposal, with a migration note |

The 62 free bytes are the only room for growth, so each one is assigned only when the sound or mark is attested and cannot already be written with existing bytes.

## Proposing a byte assignment

Open an issue with the **Byte proposal** template. A proposal states:

1. the symbol or sound, with its IPA and Unicode code points;
2. evidence that it is needed: languages or transcription practice that use it (PHOIBLE inventories, published descriptions, clinical transcription standards);
3. why existing bytes cannot express it (a base plus modifiers, an alias, a profile pair);
4. the proposed byte, and why it fits the byte's place column and manner row;
5. what changes in the conformance vectors.

Proposals stay open for comment for at least 30 days. The maintainer decides; accepted proposals are released together as a minor version, with new conformance vectors, an updated specification and both implementations updated in the same release.

## Implementations

An implementation conforms to a version of NEFS when it passes that version's conformance vectors (`spec/conformance/`). The Python package is the reference implementation: where it and another implementation disagree, the vectors decide; where the vectors and the specification disagree, the specification decides and the vectors are corrected.

## Maintainer

NEFS is maintained by Calvin Hancock ([@Nivlahk](https://github.com/Nivlahk)).
