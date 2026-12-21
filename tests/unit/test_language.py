from string import Formatter

import pytest

from blackjack_gui import cli, i18n


@pytest.fixture(autouse=True)
def reset_language():
    previous = i18n.get_language()
    yield
    i18n.set_language(previous)


@pytest.mark.parametrize(
    "locale, expected",
    [
        ("sv_FI.UTF-8", "sv"),
        ("sv-SE", "sv"),
        ("fi:sv:en", "sv"),
        ("en_US.UTF-8", "en"),
        ("C", "en"),
    ],
)
def test_language_detection(monkeypatch, locale, expected):
    monkeypatch.setenv("LANGUAGE", locale)
    assert i18n.system_language() == expected


def test_catalog_preserves_fields():
    def fields(text):
        return sorted(name for _, name, _, _ in Formatter().parse(text) if name)

    for source, target in i18n._catalog("sv").items():
        assert target.strip(), source
        assert fields(source) == fields(target), source


def test_format_and_fallback():
    i18n.set_language("sv")
    assert i18n.tr("Hit") == "Ta kort"
    assert i18n.number(2.5, ".3f") == "2,500"
    assert i18n.tr("Untranslated {key}", key="text") == "Untranslated text"
    i18n.set_language("en")
    assert i18n.tr("Hit") == "Hit"
    assert i18n.number(2.5, ".3f") == "2.500"


@pytest.mark.parametrize(
    "answer, expected",
    [("j", "y"), ("t", "h"), ("s", "s"), ("y", "y"), ("h", "h"), ("", "")],
)
def test_swedish_input(monkeypatch, answer, expected):
    i18n.set_language("sv")
    monkeypatch.setattr("builtins.input", lambda _: answer)
    assert cli._prompt("") == expected
