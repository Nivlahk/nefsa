"""Conformance tests for the NEFS 1.0 reference implementation. Run: pytest"""
import warnings

import pytest

import nefs
from nefs import _core as N

warnings.simplefilter("ignore")
enc = lambda ipa: nefs.encode(ipa).hex()
codes = lambda hx: [c for _, c, _ in nefs.validate(bytes.fromhex(hx))]


# ---- the frozen table ------------------------------------------------------------------
def test_table_size():
    assert len(nefs.TABLE) == 194

@pytest.mark.parametrize("b,sym", [(0x53, "t\u0361\u0283"), (0x52, "d\u0361\u0292"), (0xC3, "ʔ"), (0x64, "ᶑ"),
                                   (0x8E, "ˠ"), (0x6E, "\u0339"), (0x9E, "\u031C"), (0xEE, "\u033D"),
                                   (0xE3, "ꜛ"), (0xFF, "ꜜ"), (0xF0, "↗"), (0xF3, "↘"), (0x1F, ".")])
def test_assigned(b, sym):
    assert nefs.TABLE[b] == sym

@pytest.mark.parametrize("b", [0x2F, 0xD1, 0xC2])
def test_free(b):
    assert b not in nefs.TABLE


# ---- affricates (spec §8.2) --------------------------------------------------------------
@pytest.mark.parametrize("ipa,want", [
    ("tʃ", "53"), ("t͡ʃ", "53"), ("ʧ", "53"), ("t̠ʃ", "53"), ("dʒ", "52"), ("d͡ʒ", "52"), ("ʤ", "52"),
    ("p͡f", "23"), ("b͡v", "22"), ("t̪͡θ", "33"), ("d̪͡ð", "32"),
    ("pf", "1321"), ("bv", "1220"), ("t̪θ", "433e31"), ("ts", "4341"), ("t͡ʃʰ", "53de"),
    ("nʌt.ʃɛl", "48e6431f51a64a")])
def test_affricates(ipa, want):
    assert enc(ipa) == want

def test_lost_tie_is_reported():
    out, issues = nefs.encode_report("t͡s")
    assert out.hex() == "4341" and issues == [(1, "\u0361", "tie lost")]
    assert not nefs.is_lossless("t͡s")

def test_unmapped_is_reported_with_position():
    assert nefs.encode_report("a‿b")[1] == [(1, "‿", "unmapped")]


# ---- syllable information before the syllable (spec §8.4, §10.2) ---------------------------
@pytest.mark.parametrize("ipa,want,back", [
    ("ma˥", "5f18a7", "ma˥"), ("ni˨˩˦xaʊ˨˩˦", "8f9f6f48a48f9f6f81a7e8", "ni˨˩˦xaʊ˨˩˦"),
    ("ˈma˥ma˩", "005f18a79f18a7", "ˈma˥ma˩"), ("ꜜma˥", "ff5f18a7", "ꜜma˥"),
    ("ʃaŋˈxaɪ˥˩", "51a78800bf81a7a8", "ʃaŋˈxaɪ˥˩"), ("pi.a˥no", "13a45fa748f5", "pi.a˥no"),
    ("pan.ku˧", "13a7487f83f4", "panku˧"), ("ma˥.ma˩", "5f18a79f18a7", "ma˥ma˩"),
    ("tʰa˥ tʰa˩", "5f43dea70f9f43dea7", "tʰa˥ tʰa˩"), ("ŋ̍˧", "7f88e0", "ŋ̩˧")])
def test_tones_come_first(ipa, want, back):
    got = enc(ipa)
    assert got == want
    assert nefs.decode(bytes.fromhex(got)) == back
    assert nefs.is_lossless(ipa) and not nefs.validate(bytes.fromhex(got))

def test_tone_off_the_inferred_boundary_keeps_a_dot():
    assert nefs.decode(bytes.fromhex("13a77f4883f4")) == "pa.nku˧"


# ---- canonical form (spec §9.1) ------------------------------------------------------------
def test_modifier_order():
    assert enc("ãː") == enc("aː̃") == "a75e4f"
    assert enc("kʰʷ") == enc("kʷʰ") == "831ede"
    assert nefs.canonical_ipa("kʰʷ") == "kʷʰ"

@pytest.mark.parametrize("seq,want", [("a74f5e", "a75e4f"), ("0f43510f0f1fa70f", "530fa7"),
                                      ("a9b900a7", "00a9b9a7"), ("a71f0fa7", "a70fa7")])
def test_canonical_bytes(seq, want):
    assert nefs.canonical_bytes(bytes.fromhex(seq)).hex() == want


# ---- validity (spec §9.3) --------------------------------------------------------------------
@pytest.mark.parametrize("hx,want", [
    ("c2", ["E_FREE"]), ("de43", ["E_ORPHAN"]), ("43dede", ["E_DUP"]), ("a75fde", ["E_TONE", "E_SPLIT"]),
    ("a7a9", ["E_PITCH"]), ("aaa7", ["E_PITCH"]), ("a7ad", ["E_EFFECT"]), ("0043", ["E_STRESS"]),
    ("0002a7", ["E_STRESS"]), ("a75f", ["E_TONE"]), ("a7ff", ["E_TONE"]), ("a7f0f2a7", ["E_TONE"])])
def test_invalid(hx, want):
    assert codes(hx) == want

@pytest.mark.parametrize("hx", ["a7a9b9ad", "f0a7f2", "0048e0", "ff6fa7"])
def test_valid(hx):
    assert codes(hx) == []


# ---- features (spec §4, §5 exception tables) --------------------------------------------------
def test_affricate_features():
    for b in nefs.AFFRICATE_BYTES:
        f = nefs.features(b)
        assert f["class"] == "affricate" and f["affricate"]
    assert nefs.features(0x53)["place"] == "postalveolar" and not nefs.features(0x53)["voiced"]

def test_exceptions():
    assert nefs.features(0xC3)["class"] == "stop" and not nefs.features(0xC3)["voiced"]
    assert not nefs.features(0x2A)["lateral"] and nefs.features(0x2A)["place"] == "labial-palatal"
    assert nefs.features(0x57)["place"] == "alveolo-palatal"
    assert nefs.phoneme_class(0x47) == "lateral fricative"
    assert nefs.features(0xD8) == {"byte": 0xD8, "region": "vowel", "class": "vowel", "voiced": True,
                                   "height": "near-open", "backness": "central", "rounded": False}


# ---- aliases (spec §10.1) ---------------------------------------------------------------------
@pytest.mark.parametrize("ipa,want", [("ɚ", "f808"), ("ɝ", "c608"), ("ɫ", "4a8e"), ("kᶣ", "831e7e"), ("R", "4b"),
                                      ("↓˦a", "ff6fa7"), ("↑ma", "e318a7"), ("a  b", "a70f12"), (" a ", "a7"),
                                      ("ɡ", "82"), ("g", "82"), ("ʔ", "c3")])
def test_aliases(ipa, want):
    assert enc(ipa) == want


def test_cli_roundtrip(capsys):
    from nefs.__main__ import main
    assert main(["encode", "ˈtʃɝtʃ"]) == 0
    assert capsys.readouterr().out.strip() == "0053c60853"
    assert main(["decode", "0053c60853"]) == 0
    assert capsys.readouterr().out.strip() == "ˈt͡ʃɜ˞t͡ʃ"
