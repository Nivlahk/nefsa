"""NEFS: a phoneme data type.

One byte per base sound, its phonological features in the bits, modifiers as
further bytes, and everything about a syllable written before it. This
package is the reference implementation of NEFS 1.0
(spec/NEFS_Specification_1_0.md).

    >>> import nefs
    >>> nefs.encode("ˈtʃɝtʃ").hex()
    '0053c60853'
    >>> nefs.decode(bytes.fromhex("0053c60853"))
    'ˈt͡ʃɜ˞t͡ʃ'
    >>> nefs.features(0x53)["class"]
    'affricate'
"""
from __future__ import annotations

from typing import List, Tuple

from ._core import (
    AFFRICATE_BYTES,
    INTONATION,
    LENGTH_MARKS,
    SEPARATOR,
    STEPS,
    STRESS,
    TONES,
    NEFSConverter,
    NEFSInvalid,
    NEFSTieLost,
    canonical_bytes,
    canonicalize,
    classify_byte,
    features,
    is_voiced,
    manner,
    phoneme_class,
    place,
    role,
    validate,
)
from ._core import _NEFS_TO_IPA

__version__ = "1.0.1"
SPEC_VERSION = "1.0.1"

_converter = NEFSConverter()

#: Every assigned byte and its IPA spelling (the frozen NEFS 1.0 table).
TABLE = dict(_NEFS_TO_IPA)


def encode(ipa: str) -> bytes:
    """IPA text to canonical NEFS bytes. Unmapped symbols, lost ties and
    invalid results are raised as warnings; use :func:`encode_report` to get
    them as data instead."""
    return _converter.ipa_to_nefs(ipa)


def encode_report(ipa: str) -> Tuple[bytes, List[Tuple[int, str, str]]]:
    """IPA text to canonical NEFS bytes, plus every problem found as
    ``(position, symbol, kind)`` with kind ``"unmapped"`` or ``"tie lost"``."""
    return _converter.encode_report(ipa)


def decode(data: bytes) -> str:
    """NEFS bytes to IPA text, tone letters written after their syllable as
    IPA does. Invalid sequences are raised as warnings."""
    return _converter.nefs_to_ipa(bytes(data))


def decode_report(data: bytes) -> Tuple[str, List[Tuple[int, str, str]]]:
    """NEFS bytes to IPA text, plus every invalid spot as
    ``(byte index, code, explanation)``."""
    return _converter.decode_report(bytes(data))


def canonical_ipa(ipa: str) -> str:
    """The canonical spelling of an IPA string: what decode(encode(s)) gives."""
    return _converter.canonical_ipa(ipa)


def is_lossless(ipa: str) -> bool:
    """True when ``ipa`` survives encode and decode unchanged (in canonical form)."""
    return _converter.is_lossless(ipa)


__all__ = [
    "__version__", "SPEC_VERSION", "TABLE",
    "encode", "encode_report", "decode", "decode_report", "canonical_ipa", "is_lossless",
    "canonical_bytes", "canonicalize", "validate",
    "features", "classify_byte", "phoneme_class", "is_voiced", "place", "manner", "role",
    "AFFRICATE_BYTES", "STRESS", "TONES", "STEPS", "INTONATION", "SEPARATOR", "LENGTH_MARKS",
    "NEFSConverter", "NEFSInvalid", "NEFSTieLost",
]
