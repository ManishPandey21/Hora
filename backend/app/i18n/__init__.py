"""Display-language support.

Identifiers (planet, sign, nakshatra and yoga names, dignity statuses …) stay
English in the chart JSON; they are translated only for display, through the
glossary. Sentences the engine and the PDF build come from per-language message
catalogues via ``t()``. The language is context-local, so concurrent requests
in different languages do not interfere; a fresh thread starts in English.
"""
from __future__ import annotations

import json
import re
from contextvars import ContextVar
from pathlib import Path

LANGS = ("en", "hi", "te", "ta", "kn", "ml", "bn", "mr", "gu")
LANG_NAMES = {"en": "English", "hi": "Hindi", "te": "Telugu", "ta": "Tamil", "kn": "Kannada",
              "ml": "Malayalam", "bn": "Bengali", "mr": "Marathi", "gu": "Gujarati"}

_DIR = Path(__file__).parent
_lang: ContextVar[str] = ContextVar("hora_lang", default="en")


def _load(sub: str, lang: str) -> dict:
    p = _DIR / sub / f"{lang}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


_GLOSSARY: dict[str, dict] = {lang: _load("glossary", lang) for lang in LANGS if lang != "en"}
_MESSAGES: dict[str, dict] = {lang: _load("messages", lang) for lang in LANGS}


def set_lang(lang: str) -> None:
    if lang not in LANGS:
        raise ValueError(f"unsupported language: {lang}")
    _lang.set(lang)


def get_lang() -> str:
    return _lang.get()


def t(key: str, **params) -> str:
    """The message for ``key`` in the current language, falling back to English."""
    lang = get_lang()
    msg = _MESSAGES.get(lang, {}).get(key)
    if msg is None:
        msg = _MESSAGES["en"][key]
    return msg.format(**params) if params else msg


def term(category: str, ident: str) -> str:
    """A term in the current language (native script only); English returns it unchanged."""
    lang = get_lang()
    if lang == "en":
        return ident
    return _GLOSSARY[lang].get(category, {}).get(ident, ident)


def term_label(category: str, ident: str) -> str:
    """A standalone term: native script with the English term in brackets."""
    native = term(category, ident)
    return ident if native == ident else f"{native} ({ident})"


_YOGA_PATTERNS = [
    (re.compile(r"^(\w+) Yoga \(Pancha Mahapurusha\)$"), "{x} Yoga (Pancha Mahapurusha)", ("yoga_part",)),
    (re.compile(r"^(\w+) Vipareeta Raja Yoga$"), "{x} Vipareeta Raja Yoga", ("yoga_part",)),
    (re.compile(r"^Neecha Bhanga \((\w+)\)$"), "Neecha Bhanga ({x})", ("planet",)),
    (re.compile(r"^Debilitation \((\w+)\)$"), "Debilitation ({x})", ("planet",)),
    (re.compile(r"^Grahan Dosha \((\w+)-(\w+)\)$"), "Grahan Dosha ({x}-{y})", ("planet", "planet")),
]


def yoga_term(name: str) -> str:
    """A yoga or dosha name in the current language (handles the engine's patterned names)."""
    if get_lang() == "en":
        return name
    fixed = term("yoga", name)
    if fixed != name:
        return fixed
    for rx, key, cats in _YOGA_PATTERNS:
        m = rx.match(name)
        if m:
            pattern = term("yoga_pattern", key)
            if pattern == key:
                return name
            parts = [term(c, g) for c, g in zip(cats, m.groups())]
            return pattern.format(**dict(zip("xy", parts)))
    return name


def yoga_label(name: str) -> str:
    native = yoga_term(name)
    return name if native == name else f"{native} ({name})"


def ordinal(n: int) -> str:
    """House or count ordinal: '9th' in English, the glossary form otherwise."""
    if get_lang() != "en":
        native = term("house_ordinal", str(n))
        if native != str(n):
            return native
    if 10 <= n % 100 <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def planet(name: str) -> str:
    return term("planet", name)


def sign(name: str) -> str:
    return term("sign", name)


def month(index_1_based: int) -> str:
    en = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")[index_1_based - 1]
    return term("month", en)
