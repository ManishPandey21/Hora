import json
import threading
from pathlib import Path

import pytest

from app import i18n
from app.i18n import LANGS, set_lang, get_lang, t, term, term_label, yoga_term

GLOSS = Path(i18n.__file__).parent / "glossary"


@pytest.fixture(autouse=True)
def _reset_lang():
    set_lang("en")
    yield
    set_lang("en")


def test_term_and_label():
    set_lang("hi")
    assert term("planet", "Jupiter") == "गुरु"
    assert term_label("planet", "Jupiter") == "गुरु (Jupiter)"
    assert term("planet", "Pluto") == "Pluto"
    set_lang("en")
    assert term("planet", "Jupiter") == "Jupiter" and term_label("planet", "Jupiter") == "Jupiter"


def test_yoga_names_with_parts():
    set_lang("te")
    assert yoga_term("Gajakesari Yoga") == "గజకేసరి యోగం"
    assert yoga_term("Neecha Bhanga (Moon)") == "నీచభంగం (చంద్రుడు)"
    assert yoga_term("Hamsa Yoga (Pancha Mahapurusha)") == "హంస యోగం (పంచ మహాపురుష)"
    assert yoga_term("Vimala Vipareeta Raja Yoga") == "విమల విపరీత రాజయోగం"
    assert yoga_term("Grahan Dosha (Sun-Rahu)") == "గ్రహణ దోషం (సూర్యుడు-రాహువు)"
    assert yoga_term("Unknown Yoga") == "Unknown Yoga"


def test_glossaries_share_categories_and_keys():
    ref = json.loads((GLOSS / "hi.json").read_text())
    for lang in LANGS[1:]:
        g = json.loads((GLOSS / f"{lang}.json").read_text())
        assert {c: sorted(v) for c, v in g.items()} == {c: sorted(v) for c, v in ref.items()}, lang
        assert all(isinstance(x, str) and x for v in g.values() for x in v.values())


def test_t_falls_back_to_english(monkeypatch):
    monkeypatch.setitem(i18n._MESSAGES, "en", {"x.greet": "Hello {name}"})
    monkeypatch.setitem(i18n._MESSAGES, "hi", {})
    set_lang("hi")
    assert t("x.greet", name="A") == "Hello A"
    with pytest.raises(KeyError):
        t("x.missing")


def test_language_is_context_local():
    set_lang("ta")
    seen = []
    th = threading.Thread(target=lambda: seen.append(get_lang()))
    th.start(); th.join()
    assert seen == ["en"] and get_lang() == "ta"


def test_unknown_language_is_rejected():
    with pytest.raises(ValueError):
        set_lang("fr")
