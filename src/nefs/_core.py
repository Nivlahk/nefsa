"""
nefs._core -- the NEFS 1.0 reference implementation.

NEFS is a phoneme data type: one byte per base sound, its features in the
bits (high nibble = place, low nibble = manner; for vowels, backness and
rounding / height), modifiers as further bytes, and everything about a
syllable (stress, tone, the separator that opens it) written before it.
The specification is spec/NEFS_Specification_1_0.md; where it and this code
disagree, the specification wins.

Consonant rows (low nibble), every place column:
  0/1 fricative, voiced/voiceless       8 nasal
  2/3 stop, voiced/voiceless            9 approximant
  4   implosive (voiced)                A lateral approximant
  5   click (voiceless)                 B trill
  6/7 second fricative pair             C tap / flap
                                        D lateral flap
  Bit 3 is [sonorant]; in rows 0-7 bit 0 is voicing (0 voiced, 1 voiceless).
"""
from __future__ import annotations
import re
import unicodedata
import warnings
from typing import Dict, List, Optional, Tuple

_NEFS_TO_IPA: Dict[int, str] = {
    # Diacritic column 0x0_
    0x00:"\u02C8", 0x01:"\u0318", 0x02:"\u02CC", 0x03:"\u0319",
    0x04:"\u031D", 0x05:"\u031E", 0x06:"\u031F", 0x07:"\u0320",
    0x08:"\u02DE", 0x09:"\u0308", 0x0A:"\u0324", 0x0B:"\u0330",
    0x0C:"\u032C", 0x0D:"\u0325", 0x0E:"\u031A", 0x0F:" ",
    # Bilabial 0x1_
    0x10:"\u03B2", 0x11:"\u0278", 0x12:"b", 0x13:"p",
    0x14:"\u0253", 0x15:"\u0298", 0x17:"\u028D", 0x18:"m",
    0x19:"w", 0x1B:"\u0299", 0x1E:"\u02B7", 0x1F:".",
    # Labiodental 0x2_
    0x20:"v", 0x21:"f", 0x22:"b\u0361v", 0x23:"p\u0361f", 0x28:"\u0271", 0x29:"\u028B",
    0x2A:"\u0265", 0x2C:"\u2C71", 0x2E:"\u033C",
    # Dental 0x3_
    0x30:"\u00F0", 0x31:"\u03B8", 0x32:"d\u032A\u0361\u00F0", 0x33:"t\u032A\u0361\u03B8", 0x35:"\u01C0", 0x3E:"\u032A",
    0x3F:"\u0306",
    # Alveolar 0x4_
    0x40:"z", 0x41:"s", 0x42:"d", 0x43:"t",
    0x44:"\u0257", 0x45:"\u01C1", 0x46:"\u026E", 0x47:"\u026C",
    0x48:"n", 0x49:"\u0279", 0x4A:"l", 0x4B:"r",
    0x4C:"\u027E", 0x4D:"\u027A", 0x4E:"\u033A", 0x4F:"\u02D0",
    # Post-alveolar 0x5_  (rows 6-7: alveolo-palatal ʑ ɕ)
    0x50:"\u0292", 0x51:"\u0283", 0x52:"d\u0361\u0292", 0x53:"t\u0361\u0283", 0x55:"\u01C3", 0x56:"\u0291",
    0x57:"\u0255", 0x5E:"\u0303", 0x5F:"\u02E5",
    # Retroflex 0x6_
    0x60:"\u0290", 0x61:"\u0282", 0x62:"\u0256", 0x63:"\u0288",
    0x64:"\u1D91", 0x68:"\u0273", 0x69:"\u027B", 0x6A:"\u026D", 0x6C:"\u027D",
    0x6E:"\u0339", 0x6F:"\u02E6",
    # Palatal 0x7_
    0x70:"\u029D", 0x71:"\u00E7", 0x72:"\u025F", 0x73:"c",
    0x74:"\u0284", 0x75:"\u01C2", 0x77:"\u0267", 0x78:"\u0272",
    0x79:"j", 0x7A:"\u028E", 0x7E:"\u02B2", 0x7F:"\u02E7",
    # Velar 0x8_
    0x80:"\u0263", 0x81:"x", 0x82:"\u0261", 0x83:"k",
    0x84:"\u0260", 0x88:"\u014B", 0x89:"\u0270", 0x8A:"\u029F",
    0x8E:"\u02E0", 0x8F:"\u02E8",
    # Uvular 0x9_
    0x90:"\u0281", 0x91:"\u03C7", 0x92:"\u0262", 0x93:"q",
    0x94:"\u029B", 0x98:"\u0274", 0x9B:"\u0280", 0x9E:"\u031C",
    0x9F:"\u02E9",
    # Pharyngeal 0xA_
    0xA0:"\u0295", 0xA1:"\u0127", 0xA4:"i", 0xA5:"e",
    0xA6:"\u025B", 0xA7:"a", 0xA8:"\u026A", 0xA9:"0",
    0xAA:"A", 0xAB:"D\u266F", 0xAD:"Mk", 0xAE:"\u02E4",
    0xAF:"\u02E9\u02E5",
    # Epiglottal 0xB_
    0xB0:"\u02A2", 0xB1:"\u029C", 0xB3:"\u02A1", 0xB4:"y",
    0xB5:"\u00F8", 0xB6:"\u0153", 0xB7:"\u0276", 0xB8:"\u028F",
    0xB9:"1", 0xBA:"A\u266F", 0xBB:"E", 0xBD:"Au",
    0xBE:"\u02BC", 0xBF:"\u02E5\u02E9",
    # Glottal 0xC_
    0xC0:"\u0266", 0xC1:"h", 0xC3:"\u0294", 0xC4:"\u0268",
    0xC5:"\u0258", 0xC6:"\u025C", 0xC7:"\u00E4", 0xC8:"\u00E6",
    0xC9:"2", 0xCA:"B", 0xCB:"F", 0xCD:"Vc",
    0xCE:"\u02C0", 0xCF:"\u02E6\u02E5",
    # Column 0xD_  (0xD0-0xD3: modifiers II, (b & 0xFC) == 0xD0)
    0xD0:"\u02B1", 0xD2:"\u0348", 0xD3:"\u0349",
    0xD4:"\u0289", 0xD5:"\u0275", 0xD6:"\u025E", 0xD7:"\u0252\u0308",
    0xD8:"\u0250", 0xD9:"3", 0xDA:"C", 0xDB:"F\u266F",
    0xDD:"Ef", 0xDE:"\u02B0", 0xDF:"\u02E9\u02E8",
    # Column 0xE_  (0xE0-0xE2: syllabicity and half-length, in the stress table)
    0xE0:"\u0329", 0xE1:"\u032F", 0xE2:"\u02D1", 0xE3:"\uA71B", 0xE4:"\u026F",
    0xE5:"\u0264", 0xE6:"\u028C", 0xE7:"\u0251", 0xE8:"\u028A",
    0xE9:"4", 0xEA:"C\u266F", 0xEB:"G", 0xEE:"\u033D",
    0xEF:"\u02E7\u02E6\u02E7",
    # Column 0xF_
    0xF0:"\u2197", 0xF1:"\u2016", 0xF2:"|", 0xF3:"\u2198", 0xF4:"u",
    0xF5:"o", 0xF6:"\u0254", 0xF7:"\u0252", 0xF8:"\u0259",
    0xF9:"5", 0xFA:"D", 0xFB:"G\u266F", 0xFE:"\u033B",
    0xFF:"\uA71C",
}

# Input canonicalisation (spec §10.1): non-IPA or withdrawn symbols -> official IPA.
# Applied before lookup, so the table itself only ever holds official IPA.
TIE = "\u0361"
_CANONICAL: Dict[str, str] = {
    "\u035C": TIE,               # tie below = tie above
    "\u0236": "c\u031F",        # ȶ  -> c̟  alveolo-palatal stop
    "\u0221": "\u025F\u031F",   # ȡ  -> ɟ̟
    "\u0235": "\u0272\u031F",   # ȵ  -> ɲ̟  alveolo-palatal nasal
    "\u0234": "\u028E\u031F",   # ȴ  -> ʎ̟  alveolo-palatal lateral
    "\u02A8": "t" + TIE + "\u0255", "\u02A5": "d" + TIE + "\u0291",   # ʨ ʥ -> t͡ɕ d͡ʑ
    "\u02A6": "t" + TIE + "s",      "\u02A3": "d" + TIE + "z",        # ʦ ʣ -> t͡s d͡z
    "\u02A7": "t" + TIE + "\u0283", "\u02A4": "d" + TIE + "\u0292",   # ʧ ʤ -> t͡ʃ d͡ʒ
    "\u030A": "\u0325",          # ring above = ring below (descender letters)
    "\u030D": "\u0329",          # syllabic mark above = syllabic mark below
    "g": "\u0261",               # ASCII g = IPA ɡ
    "\u0286": "\u0283\u02B2",   # ʆ -> ʃʲ  (withdrawn curl letter)
    "\u0293": "\u0292\u02B2",   # ʓ -> ʒʲ  (withdrawn curl letter)
    "\u026B": "l\u02E0",         # ɫ -> lˠ  velarised l
    "\u025A": "\u0259\u02DE",   # ɚ -> ə˞
    "\u025D": "\u025C\u02DE",   # ɝ -> ɜ˞
    "\u2193": "\uA71C",          # ↓ -> ꜜ  downstep (both spellings in use)
    "\u2191": "\uA71B",          # ↑ -> ꜛ  upstep
    "\u1DA3": "\u02B7\u02B2",   # ᶣ -> ʷʲ labio-palatalised
    "R": "r",                    # unspecified rhotic (PHOIBLE archiphoneme)
}
# tʃ and dʒ are one sound whether tied or not; t̠ʃ d̠ʒ spell the same sound
_AFFRICATE_SPELLINGS: Dict[str, str] = {
    "t\u0320\u0283": "t" + TIE + "\u0283", "d\u0320\u0292": "d" + TIE + "\u0292",
    "t\u0283": "t" + TIE + "\u0283",       "d\u0292": "d" + TIE + "\u0292",
}
_WS = re.compile(r"\s+")

def canonicalize(ipa: str) -> str:
    """Spec §10.1: NFD-normalise (base + diacritics), map non-IPA/withdrawn
    symbols to official IPA, give tʃ dʒ their tie, collapse whitespace.
    Table keys use the same form."""
    ipa = unicodedata.normalize("NFD", ipa)
    for k, v in _CANONICAL.items():
        ipa = ipa.replace(k, v)
    ipa = unicodedata.normalize("NFD", ipa)
    for k, v in _AFFRICATE_SPELLINGS.items():
        ipa = ipa.replace(k, v)
    ipa = ipa.replace(TIE + TIE, TIE)
    return _WS.sub(" ", ipa).strip()


_IPA_TO_NEFS: Dict[str, int] = {
    unicodedata.normalize("NFD", ipa): b for b, ipa in _NEFS_TO_IPA.items() if ipa
}
# eSpeak-specific aliases — normalise variant Unicode to spec bytes
_IPA_TO_NEFS['g'] = 0x82   # ASCII g (U+0067) accepted on input; the table itself stores IPA ɡ (U+0261)
_IPA_TO_NEFS['ɧ'] = 0x77   # U+0267, second voiceless fricative of the palatal column
IPA_TO_NEFS = _IPA_TO_NEFS
_MAXLEN = max(len(k) for k in _IPA_TO_NEFS)

# Affricates with a byte of their own (spec §8.2). Every other affricate is
# a stop byte + a fricative byte (a "profile pair", read as one segment only
# where a language profile says so).
AFFRICATE_BYTES: Dict[int, Tuple[int, int]] = {   # byte -> (stop, fricative)
    0x22: (0x12, 0x20), 0x23: (0x13, 0x21),   # b͡v p͡f
    0x32: (0x42, 0x30), 0x33: (0x43, 0x31),   # d̪͡ð t̪͡θ (dental stop = alveolar + ̪)
    0x52: (0x42, 0x50), 0x53: (0x43, 0x51),   # d͡ʒ t͡ʃ
}
_AFFRICATES: Dict[str, List[int]] = {
    unicodedata.normalize("NFD", _NEFS_TO_IPA[b]): [b] for b in AFFRICATE_BYTES
}


class NEFSTieLost(UserWarning):
    """A tied pair with no byte of its own was encoded as two segments."""


class NEFSInvalid(UserWarning):
    """A byte sequence breaks a rule of spec §9.3 (reported by validate())."""


def classify_byte(b: int) -> str:
    if b == 0x0F: return "silence"
    low, high = b & 0x0F, b >> 4
    if low == 0x0F: return "tone"
    if low == 0x0E or high == 0x0: return "diacritic"
    if high >= 0xE and low <= 0x3: return "stress"
    if high == 0xD and low <= 0x3: return "diacritic"
    if high >= 0xA and 0xC <= low <= 0xD: return "effects"
    if high >= 0xA and 0x9 <= low <= 0xB: return "pitch"
    if high >= 0xA and 0x4 <= low <= 0x8: return "vowel"
    return "consonant"


def is_voiced(b: int) -> bool:
    region = classify_byte(b)
    if region == "vowel": return True
    if region != "consonant": return False
    low = b & 0x0F
    if low <= 0x7: return low % 2 == 0  # obstruent rows: bit 0 is voicing (implosives voiced, clicks voiceless)
    return True                         # sonorant rows 0x8-0xD


_ROW_CLASS = ("fricative", "fricative", "stop", "stop", "implosive", "click",
              "fricative", "fricative", "nasal", "approximant", "lateral",
              "trill", "tap", "lateral flap", "consonant", "consonant")

def phoneme_class(b: int) -> str:
    region = classify_byte(b)
    if region == "vowel": return "vowel"
    if region != "consonant": return region
    if b in AFFRICATE_BYTES: return "affricate"
    if b in (0x46, 0x47): return "lateral fricative"
    if b == 0x2A: return "approximant"          # ɥ sits in the lateral row (spec §4 exception)
    return _ROW_CLASS[b & 0x0F]


def place(b: int) -> int: return (b >> 4) & 0x0F
def manner(b: int) -> int: return b & 0x0F


PLACES = ("", "bilabial", "labiodental", "dental", "alveolar", "postalveolar",
          "retroflex", "palatal", "velar", "uvular", "pharyngeal", "epiglottal", "glottal")
# Spec §4 exception table: bytes whose nibbles give the wrong place
_PLACE_EXCEPTIONS = {0x17: "labial-velar", 0x19: "labial-velar", 0x77: "palatal-velar", 0x56: "alveolo-palatal",
                     0x57: "alveolo-palatal", 0x2A: "labial-palatal"}
# Spec §5 row 8: non-cardinal vowels are not read from the bits
_ROW8_VOWELS = {0xA8: ("near-close", "front", False), 0xB8: ("near-close", "front", True),
                0xC8: ("near-open", "front", False),  0xD8: ("near-open", "central", False),
                0xE8: ("near-close", "back", True),   0xF8: ("mid", "central", False)}
_HEIGHTS = {4: "close", 5: "close-mid", 6: "open-mid", 7: "open"}


def features(b: int) -> dict:
    """Feature values of one byte, with the spec's exception tables applied
    (§4 consonants, §5 vowels). Conforming code reads features through this,
    never from the nibbles alone."""
    region = classify_byte(b)
    f = {"byte": b, "region": region, "class": phoneme_class(b), "voiced": is_voiced(b)}
    if region == "consonant":
        f.update(place=_PLACE_EXCEPTIONS.get(b, PLACES[place(b)] if place(b) < len(PLACES) else "?"),
                 sonorant=bool(b & 0x08), affricate=b in AFFRICATE_BYTES,
                 lateral=((b & 0x0F) in (0xA, 0xD) and b != 0x2A) or b in (0x46, 0x47))   # ɥ: §4 exception
        if b in AFFRICATE_BYTES:
            f["stop"], f["fricative"] = AFFRICATE_BYTES[b]
    elif region == "vowel":
        if b in _ROW8_VOWELS:
            h, back, rd = _ROW8_VOWELS[b]
        else:
            hp = (b >> 4) - 0xA
            h, back, rd = _HEIGHTS[b & 0x0F], ("front", "central", "back")[hp >> 1], bool(hp & 1)
        f.update(height=h, backness=back, rounded=rd)
    return f


# ---------------------------------------------------------------------------
# Structure layer (spec §3 roles, §8 structure, §9 canonical form and validity)
# ---------------------------------------------------------------------------

LENGTH_MARKS = (0x3F, 0xE2, 0x4F)          # ̆ ˑ ː : always last in a segment (§9.1)
STRESS = (0x00, 0x02)                      # ˈ ˌ
SEPARATOR = 0x1F                           # . : opens a syllable, no tone
TONES = tuple(range(0x5F, 0xF0, 0x10))     # ˥ … ˧˦˧ : open a syllable with its tone
STEPS = (0xE3, 0xFF)                       # ꜛ ꜜ : raise / lower the syllable after them
INTONATION = (0xF0, 0xF3)                  # ↗ ↘ : the syllable after them, to the group's end
WORD_ENDS = (0x0F, 0xF1, 0xF2)             # silence and the group marks end a word
GROUP_ENDS = (0xF1, 0xF2)
SYLLABIC, NON_SYLLABIC = 0xE0, 0xE1
_PREFIX_RANK = {**{b: 0 for b in INTONATION}, **{b: 1 for b in STRESS},
                **{b: 2 for b in STEPS}, SEPARATOR: 3, **{b: 3 for b in TONES}}
# aliases used by older code
PREFIX_MARKS = STRESS
DOWNSTEP = 0xFF
BOUNDARIES = (0x0F, SEPARATOR, 0xF1, 0xF2)


def role(b: int) -> str:
    """Structural role of a byte (spec §3): base, postfix, prefix (everything
    that belongs to the syllable after it: stress, steps, intonation, the
    separator and tone letters), boundary (word and group ends), pitch_digit,
    pitch_note, effect, or free."""
    if b not in _NEFS_TO_IPA: return "free"
    if b in _PREFIX_RANK: return "prefix"
    if b in WORD_ENDS: return "boundary"
    if b in LENGTH_MARKS or b in (SYLLABIC, NON_SYLLABIC, 0xE2): return "postfix"
    c = classify_byte(b)
    if c in ("consonant", "vowel"): return "base"
    if c == "diacritic": return "postfix"
    if c == "effects": return "effect"
    if c == "pitch": return "pitch_digit" if (b & 0x0F) == 0x9 else "pitch_note"
    return "free"


def _segments(b: List[int]):
    """Each segment as (start, end, base) over a byte list (end exclusive)."""
    segs = []
    i = 0
    while i < len(b):
        if role(b[i]) == "base":
            j = i + 1
            while j < len(b) and role(b[j]) == "postfix":
                j += 1
            segs.append((i, j, b[i]))
            i = j
        else:
            i += 1
    return segs


def _is_nuclear(b: List[int], seg) -> bool:
    i, j, base = seg
    if classify_byte(base) == "vowel":
        return True
    return SYLLABIC in b[i + 1:j]


def _syllable_starts(b: List[int]) -> List[int]:
    """Byte index where each syllable begins (spec §8.3, no language profile):
    a run of vowels with nothing between is one nucleus; a separator, tone,
    stress mark or step starts a syllable; otherwise the next syllable takes
    exactly one consonant. The start is the first byte of the syllable's
    onset, after any prefix bytes that belong to it."""
    segs = _segments(b)
    starts = []
    prev_nuc_end = None            # end index of the previous nucleus run, in this word
    k = 0
    while k < len(segs):
        i, j, base = segs[k]
        if not _is_nuclear(b, segs[k]):
            k += 1
            continue
        # extend the run of vowels with nothing between them
        run_start = i
        while k + 1 < len(segs) and segs[k + 1][0] == segs[k][1] and _is_nuclear(b, segs[k + 1]) \
                and classify_byte(segs[k + 1][2]) == "vowel" and classify_byte(base) == "vowel":
            k += 1
        # walk back over the onset consonants
        onset = []
        m = k - (k - [s[0] for s in segs].index(run_start)) - 1   # segment before the run
        while m >= 0 and segs[m][1] == (onset[-1][0] if onset else run_start) and not _is_nuclear(b, segs[m]):
            onset.append(segs[m])
            m -= 1
        # bytes between the previous thing and the onset decide the boundary
        first = onset[-1][0] if onset else run_start
        before = b[segs[m][1]:first] if m >= 0 else b[:first]
        explicit = any(role(x) == "prefix" or x in WORD_ENDS for x in before)
        if not explicit and m >= 0 and _is_nuclear(b, segs[m]) and onset:
            start = onset[0][0]                    # one consonant goes to the next syllable
        else:
            start = first
        starts.append(start)
        k += 1
    return starts


def canonical_bytes(seq: bytes) -> bytes:
    """Spec §9.1 canonical form of a sequence:
    1. postfix modifiers of each segment sorted by byte value, length marks last;
    2. the bytes before a syllable in a fixed order (intonation, stress, step,
       then the separator or tone); a separator next to a tone or stress mark
       is dropped, since those already open the syllable;
    3. a stress mark comes before a pitch pair given to the same syllable;
    4. no redundant boundaries: no 0x0F at either end or twice in a row, no
       separator at a word's edge;
    5. t + ʃ and d + ʒ in a row are the affricate bytes 0x53 and 0x52 (a
       cluster needs a separator between them, as in nut.shell).
    Invalid sequences get only these rewrites; validate() reports them."""
    b = list(seq)
    out: List[int] = []
    for x in b:                                                        # rule 5
        if out and (out[-1], x) in ((0x43, 0x51), (0x42, 0x50)):
            out[-1] = 0x53 if x == 0x51 else 0x52
        else:
            out.append(x)
    b, out = out, []
    i = 0
    while i < len(b):                                                  # rules 1 and 2
        r = role(b[i])
        if r == "base":
            j = i + 1
            while j < len(b) and role(b[j]) == "postfix":
                j += 1
            out.append(b[i]); out.extend(sorted(b[i + 1:j], key=lambda x: (x in LENGTH_MARKS, x)))
            i = j
        elif r == "prefix":
            j = i
            while j < len(b) and role(b[j]) == "prefix":
                j += 1
            run = b[i:j]
            if SEPARATOR in run and any(x in TONES or x in STRESS for x in run):
                run = [x for x in run if x != SEPARATOR]
            if run.count(SEPARATOR) > 1:
                run = [x for n, x in enumerate(run) if x != SEPARATOR or n == run.index(SEPARATOR)]
            out.extend(sorted(run, key=lambda x: _PREFIX_RANK[x]))   # stable: tone contours keep their order
            i = j
        else:
            out.append(b[i]); i += 1
    b = out
    i = 0
    while i + 2 < len(b):                                              # rule 3
        if role(b[i]) == "pitch_digit" and role(b[i + 1]) in ("pitch_digit", "pitch_note") and b[i + 2] in STRESS:
            b[i], b[i + 1], b[i + 2] = b[i + 2], b[i], b[i + 1]
            i += 3
        else:
            i += 1
    out = []                                                           # rule 4
    for x in b:
        if x == 0x0F and (not out or out[-1] == 0x0F):
            continue
        if x == SEPARATOR and (not out or out[-1] in WORD_ENDS):
            continue
        if x in WORD_ENDS and out and out[-1] == SEPARATOR:
            out.pop()
        out.append(x)
    while out and out[-1] in (0x0F, SEPARATOR):
        out.pop()
    return bytes(out)


def validate(seq: bytes) -> List[Tuple[int, str, str]]:
    """Spec §9.3: every invalid spot in a sequence, as (byte index, code,
    explanation). An empty list means the sequence is valid. Codes: E_FREE,
    E_ORPHAN, E_DUP, E_SPLIT, E_PITCH, E_EFFECT, E_STRESS, E_TONE."""
    b = list(seq)
    roles = [role(x) for x in b]
    issues: List[Tuple[int, str, str]] = []
    nuclear = [False] * len(b)
    for seg in _segments(b):
        nuclear[seg[0]] = _is_nuclear(b, seg)
    # --- segments ------------------------------------------------------------
    seen_base_in_word = False
    seg_mods: Optional[set] = None
    for i, (x, r) in enumerate(zip(b, roles)):
        if r == "free":
            issues.append((i, "E_FREE", f"0x{x:02X} has no assignment"))
            seg_mods = None
        elif r == "base":
            seen_base_in_word, seg_mods = True, set()
        elif r == "postfix":
            if seg_mods is None:
                if seen_base_in_word:
                    issues.append((i, "E_SPLIT", f"modifier 0x{x:02X} is cut off from its sound by the byte before it"))
                else:
                    issues.append((i, "E_ORPHAN", f"modifier 0x{x:02X} has no sound before it in its word"))
                continue
            if x in seg_mods:
                issues.append((i, "E_DUP", f"modifier 0x{x:02X} appears twice on one sound"))
            seg_mods.add(x)
        else:
            seg_mods = None
            if x in WORD_ENDS:
                seen_base_in_word = False
    # --- pitch pairs and effects ---------------------------------------------
    i, after_pair = 0, False
    while i < len(b):
        r = roles[i]
        if r == "pitch_digit":
            if i + 1 < len(b) and roles[i + 1] in ("pitch_digit", "pitch_note"):
                i += 2; after_pair = True; continue
            issues.append((i, "E_PITCH", "a register digit needs a digit or note after it"))
        elif r == "pitch_note":
            issues.append((i, "E_PITCH", "a note needs a register digit before it"))
        elif r == "effect":
            if not after_pair:
                issues.append((i, "E_EFFECT", "an effect must follow a pitch pair or another effect"))
            i += 1; continue
        after_pair = False
        i += 1
    # --- everything that belongs to the syllable after it --------------------
    def nucleus_after(i, stop_at):
        for k in range(i + 1, len(b)):
            if b[k] in stop_at:
                return False
            if nuclear[k]:
                return True
        return False

    i = 0
    while i < len(b):
        if roles[i] != "prefix":
            i += 1; continue
        j = i
        while j < len(b) and roles[j] == "prefix":
            j += 1
        run = b[i:j]
        stops = GROUP_ENDS if any(x in INTONATION for x in run) else WORD_ENDS
        if not nucleus_after(j - 1, WORD_ENDS if not all(x in INTONATION for x in run) else stops):
            for k in range(i, j):
                x = b[k]
                if x in STRESS:
                    issues.append((k, "E_STRESS", "a stress mark needs a syllable after it in its word"))
                elif x in TONES:
                    issues.append((k, "E_TONE", "a tone needs a syllable after it in its word"))
                elif x in STEPS:
                    issues.append((k, "E_TONE", "an up- or downstep needs a syllable after it in its word"))
                elif x in INTONATION and not nucleus_after(k, GROUP_ENDS):
                    issues.append((k, "E_TONE", "an intonation mark needs a syllable after it in its group"))
        else:
            if sum(x in STRESS for x in run) > 1:
                issues.append((i, "E_STRESS", "two stress marks on one syllable"))
        i = j
    return sorted(set(issues))


class NEFSConverter:
    @staticmethod
    def _tokens(ipa: str):
        """Longest-match reading of canonicalised IPA: (position, symbol, byte
        or None). Shared by the encoder and the lossless check."""
        i = 0
        while i < len(ipa):
            for length in range(min(_MAXLEN, len(ipa) - i), 0, -1):
                sub = ipa[i:i + length]
                if sub in _IPA_TO_NEFS:
                    yield i, sub, _IPA_TO_NEFS[sub]
                    i += length
                    break
            else:
                yield i, ipa[i], None
                i += 1

    @staticmethod
    def _tones_to_front(b: List[int]) -> List[int]:
        """IPA writes tone letters after their syllable; NEFS puts them before
        it (spec §8.4). Move each run of tone bytes to the start of the
        syllable whose nucleus comes last before it in the same word."""
        b = list(b)
        i = 0
        while i < len(b):
            if b[i] not in TONES:
                i += 1; continue
            j = i
            while j < len(b) and b[j] in TONES:
                j += 1
            run = b[i:j]
            rest = b[:i] + b[j:]
            # the syllable: last nucleus before i, in this word
            word_start = max([k + 1 for k in range(i) if b[k] in WORD_ENDS], default=0)
            starts = [s for s in _syllable_starts(rest[:i]) if s >= word_start]
            if not starts:
                i = j; continue                          # no syllable before it: leave (E_TONE)
            s = starts[-1]
            # put the tone after the prefix bytes already standing at the start
            p = s
            while p > word_start and role(rest[p - 1]) == "prefix":
                p -= 1
            b = rest[:p] + run + rest[p:]
            i = j
        return b

    @staticmethod
    def _tones_to_back(b: List[int]) -> List[Tuple[int, int, List[int]]]:
        """For decoding: each run of tone bytes as (its index, the index where
        IPA writes it, i.e. the end of the syllable it opens, run)."""
        moves = []
        i = 0
        while i < len(b):
            if b[i] not in TONES:
                i += 1; continue
            j = i
            while j < len(b) and b[j] in TONES:
                j += 1
            word_end = next((k for k in range(j, len(b)) if b[k] in WORD_ENDS), len(b))
            starts = sorted(set(_syllable_starts(b)))
            # the syllable it opens starts at or after j; it ends where the next one starts
            mine = [s for s in starts if s >= j and s < word_end]
            if not mine:
                moves.append((i, j, b[i:j])); i = j; continue
            later = [s for s in starts if s > mine[0] and s < word_end]
            end = later[0] if later else word_end
            # stop before prefix bytes that open the next syllable
            while end > j and role(b[end - 1]) == "prefix":
                end -= 1
            moves.append((i, end, b[i:j]))
            i = j
        return moves

    def encode_report(self, ipa: str) -> Tuple[bytes, List[Tuple[int, str, str]]]:
        """IPA -> canonical NEFS bytes (§9.1) plus every problem found, as
        (position, symbol, kind) with kind 'unmapped' or 'tie lost'. Positions
        index the canonicalised string. Nothing is skipped silently (§10.2).
        Tone letters move to the front of their syllable (§8.4)."""
        out: List[int] = []
        issues: List[Tuple[int, str, str]] = []
        for pos, sym, b in self._tokens(canonicalize(ipa)):
            if b is not None:
                out.append(b)
            else:
                issues.append((pos, sym, "tie lost" if sym == TIE else "unmapped"))
        return canonical_bytes(bytes(self._tones_to_front(out))), issues

    def ipa_to_nefs(self, ipa: str) -> bytes:
        """IPA -> canonical NEFS bytes. Unmapped symbols, lost ties and
        invalid results (§9.3) are each raised as a warning."""
        out, issues = self.encode_report(ipa)
        for i, code, why in validate(out):
            warnings.warn(f"NEFSConverter: {code} at byte {i}: {why}", NEFSInvalid)
        for pos, ch, kind in issues:
            if kind == "unmapped":
                warnings.warn(f"NEFSConverter: unmapped IPA '{ch}' (U+{ord(ch):04X}) at position {pos} skipped")
            else:
                warnings.warn(f"NEFSConverter: tie at position {pos} has no affricate byte; "
                              f"encoded as two segments", NEFSTieLost)
        return out

    def decode_report(self, nefs: bytes) -> Tuple[str, List[Tuple[int, str, str]]]:
        """NEFS bytes -> IPA plus every invalid spot (spec §9.3: a conforming
        decoder accepts any valid sequence and reports invalid ones). Tone
        bytes are written after their syllable, as IPA does; where a tone
        opened a syllable at a place the one-consonant rule would not, a "."
        keeps the boundary."""
        b = list(nefs)
        moves = self._tones_to_back(b)
        skip = set()
        insert: Dict[int, List[str]] = {}
        for i, end, run in moves:
            skip.update(range(i, i + len(run)))
            insert.setdefault(end, []).append("".join(_NEFS_TO_IPA[x] for x in run))
            # does the boundary survive without the tone byte?
            word_start = max([k + 1 for k in range(i) if b[k] in WORD_ENDS], default=0)
            if i > word_start and not any(role(b[k]) == "prefix" for k in range(i - 1, i) if k >= word_start):
                reduced = b[:i] + b[i + len(run):]
                if i not in _syllable_starts(reduced) and not (i < len(reduced) and role(reduced[i]) == "prefix"):
                    insert.setdefault(i, []).insert(0, ".")
        parts: List[str] = []
        for k, x in enumerate(b + [None]):
            if k in insert:
                parts.extend(insert[k])
            if x is None or k in skip:
                continue
            ipa = _NEFS_TO_IPA.get(x)
            if ipa is not None:
                parts.append(ipa)
        return "".join(parts).strip(), validate(nefs)

    def nefs_to_ipa(self, nefs: bytes) -> str:
        ipa, issues = self.decode_report(nefs)
        for i, code, why in issues:
            warnings.warn(f"NEFSConverter: {code} at byte {i}: {why}", NEFSInvalid)
        return ipa

    def canonical_ipa(self, ipa: str) -> str:
        """Spec §10.3: the IPA with §10.1 applied and each sound's diacritics
        in the order §9.1 gives their bytes."""
        return self.decode_report(self.encode_report(ipa)[0])[0]

    def is_lossless(self, ipa: str) -> bool:
        """Spec §10.3: true when the encoder reported nothing, every symbol
        decodes to the spelling it was read from, and decoding then encoding
        again gives the same bytes. Whether the bytes make a valid utterance
        (§9.3) is a separate question: see validate()."""
        try:
            out, issues = self.encode_report(ipa)
            if issues:
                return False
            if not all(unicodedata.normalize("NFD", _NEFS_TO_IPA[b]) == sym
                       for _, sym, b in self._tokens(canonicalize(ipa))):
                return False
            return self.encode_report(self.decode_report(out)[0])[0] == out
        except Exception:
            return False

    def stats(self) -> dict:
        return {
            "nefs_to_ipa": len(_NEFS_TO_IPA),
            "ipa_to_nefs": len(_IPA_TO_NEFS),
            "affricates": len(AFFRICATE_BYTES),
            "coverage_pct": round(len(_NEFS_TO_IPA)/256*100, 1),
        }


__all__ = [
    "NEFSConverter", "NEFSTieLost", "NEFSInvalid", "validate", "canonical_bytes", "role", "canonicalize", "classify_byte", "is_voiced",
    "phoneme_class", "features", "place", "manner", "AFFRICATE_BYTES",
    "_NEFS_TO_IPA", "_IPA_TO_NEFS", "IPA_TO_NEFS", "_AFFRICATES",
]
