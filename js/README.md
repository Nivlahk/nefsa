# nefs (JavaScript)

**NEFS 1.0: a phoneme data type. One byte per speech sound, with the sound's features in its bits.**

The JavaScript implementation of [NEFS](https://github.com/Nivlahk/nefsa). No dependencies; runs in browsers, Node 18+, Deno and Bun. It passes all 8,235 checks in the NEFS 1.0 conformance vectors, the same ones the Python reference implementation passes.

```bash
npm install nefs
```

```js
import * as nefs from "nefs";

nefs.toHex(nefs.encode("ˈtʃɝtʃ"));          // "0053c60853"
nefs.decode(nefs.fromHex("0053c60853"));     // "ˈt͡ʃɜ˞t͡ʃ"

const t = nefs.encode("t")[0], d = nefs.encode("d")[0];
t ^ d;                                       // 1: t and d differ only in the voicing bit
nefs.features(0x83);                         // { class: "stop", place: "velar", voiced: false, ... }

nefs.encodeReport("t͡s");                     // { bytes: [0x43, 0x41], issues: [[1, "͡", "tie lost"]] }
nefs.validate(nefs.fromHex("de43"));         // [[0, "E_ORPHAN", "modifier 0xDE has no sound before it in its word"]]
nefs.isLossless("kʷʰ");                      // true
```

In a page without a bundler:

```html
<script type="module">
  import { encode, toHex } from "https://cdn.jsdelivr.net/npm/nefs@1/nefs.mjs";
  console.log(toHex(encode("ŋ")));            // "88"
</script>
```

## API

| | |
|---|---|
| `encode(ipa)`, `encodeReport(ipa)` | IPA to canonical NEFS bytes (`Uint8Array`); the report adds every unmapped symbol and lost tie with its position |
| `decode(bytes)`, `decodeReport(bytes)` | NEFS bytes to IPA; the report adds every invalid spot |
| `canonicalIPA(ipa)`, `isLossless(ipa)` | the canonical spelling; whether a string survives encode and decode unchanged |
| `canonicalBytes(bytes)`, `validate(bytes)` | canonical form (spec §9.1); validity (spec §9.3) |
| `features(byte)`, `role(byte)`, `classifyByte`, `phonemeClass`, `isVoiced`, `place`, `manner` | what one byte means |
| `TABLE` | every assigned byte and its IPA spelling |
| `toHex`, `fromHex` | helpers |

Names follow JavaScript conventions (`encodeReport` for Python's `encode_report`); behaviour is identical.

## Licence

Apache 2.0. The specification is CC BY 4.0. See the [repository](https://github.com/Nivlahk/nefsa).
