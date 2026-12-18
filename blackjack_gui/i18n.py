"""Translate display text without changing game values or the process locale."""

import json
import os
from functools import lru_cache
from importlib.resources import files

LANGUAGES = {"en": "English", "sv": "Svenska"}
_language = "en"


def system_language() -> str:
    for key in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        if value := os.environ.get(key):
            for item in value.split(":"):
                code = (
                    item.split(".")[0].replace("-", "_").split("_")[0].lower()
                )
                if code in LANGUAGES:
                    return code
            break
    return "en"


@lru_cache
def _catalog(language: str) -> dict[str, str]:
    if language == "en":
        return {}
    path = (
        files("blackjack_gui").joinpath("locales").joinpath(language + ".json")
    )
    return json.loads(path.read_text(encoding="utf-8"))


def set_language(language: str) -> None:
    global _language
    _language = language if language in LANGUAGES else "en"


def get_language() -> str:
    return _language


def tr(message: str, **values: object) -> str:
    text = _catalog(_language).get(message, message)
    return text.format(**values) if values else text


def number(value: float, spec: str = "") -> str:
    text = format(value, spec)
    return text.replace(".", ",") if _language == "sv" else text
