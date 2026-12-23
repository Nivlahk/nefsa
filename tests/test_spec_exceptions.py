"""The exception table of spec §4, written out by hand rather than generated from the code.

The conformance vectors are generated from the reference implementation, so they cannot
catch its own mistakes. This can.
"""
import pytest

import nefs

EXPECTED = {
    "b͡v": (0x22, "labiodental", "affricate"), "p͡f": (0x23, "labiodental", "affricate"),
    "d̪͡ð": (0x32, "dental", "affricate"), "t̪͡θ": (0x33, "dental", "affricate"),
    "d͡ʒ": (0x52, "postalveolar", "affricate"), "t͡ʃ": (0x53, "postalveolar", "affricate"),
    "ʍ": (0x17, "labial-velar", "fricative"), "w": (0x19, "labial-velar", "approximant"),
    "ɧ": (0x77, "palatal-velar", "fricative"),
    "ʑ": (0x56, "alveolo-palatal", "fricative"), "ɕ": (0x57, "alveolo-palatal", "fricative"),
    "ɮ": (0x46, "alveolar", "lateral fricative"), "ɬ": (0x47, "alveolar", "lateral fricative"),
    "ɥ": (0x2A, "labial-palatal", "approximant"),
}


@pytest.mark.parametrize("ipa", EXPECTED)
def test_exception(ipa):
    byte, place, cls = EXPECTED[ipa]
    assert nefs.encode(ipa) == bytes([byte])
    f = nefs.features(byte)
    assert (f["place"], f["class"]) == (place, cls)


def test_class_and_flags_agree():
    """`class` and the boolean flags describe the same sound for every consonant."""
    for b in nefs.TABLE:
        f = nefs.features(b)
        if f["region"] == "consonant":
            assert f["lateral"] == ("lateral" in f["class"]), hex(b)
            assert f["affricate"] == (f["class"] == "affricate"), hex(b)
