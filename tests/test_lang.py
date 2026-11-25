"""Revo Panel and the machine screen are written in Polish; every other language is a dictionary in web/lang/<code>.json
keyed by the Polish text. English (en.json, generated from en.py) is the reference: the other dictionaries must cover
the same texts and keep their placeholders and line breaks, otherwise a value is shown broken or half translated."""
import json
import re
from pathlib import Path

import pytest

LANG = Path(__file__).resolve().parents[1] / "web" / "lang"
OTHER = ["de", "fr", "es", "it", "cs"]
PLACEHOLDER = re.compile(r"\$\d|%d|%s")


def load(code):
    return json.loads((LANG / f"{code}.json").read_text(encoding="utf-8"))


def entries(d):
    out = dict(d["exact"])
    out.update({p: r for p, r in d["re"]})
    return out


@pytest.mark.parametrize("code", OTHER)
def test_dictionary_covers_every_english_text(code):
    missing = set(entries(load("en"))) - set(entries(load(code)))
    assert not missing, f"{code}.json misses {len(missing)} texts, e.g. {sorted(missing)[:3]}"


@pytest.mark.parametrize("code", OTHER)
def test_translations_keep_placeholders_and_line_breaks(code):
    en, own = entries(load("en")), entries(load(code))
    for key, ref in en.items():
        text = own.get(key)
        if text is None:
            continue
        assert sorted(PLACEHOLDER.findall(text)) == sorted(PLACEHOLDER.findall(ref)), (code, key, text)
        assert text.count("\n") == ref.count("\n"), (code, key, text)


@pytest.mark.parametrize("code", OTHER)
def test_patterns_are_the_english_ones(code):
    assert [p for p, _ in load(code)["re"]] == [p for p, _ in load("en")["re"]]


@pytest.mark.parametrize("code", OTHER)
def test_texts_written_in_english_are_translated_like_in_polish(code):
    """pl.json translates the parts of the panel written in English; every other language must translate them too."""
    missing = set(load("pl")["exact"]) - set(load(code)["exact"])
    assert not missing, f"{code}.json misses {sorted(missing)[:3]}"


# Documents (print reports, order sheet and report, labels, test protocol) and the Mission page also load
# lang/docs-<code>.json: Polish texts of the documents and English texts of the Mission page.
DOC_PAGES = ["mission", "karta", "etykiety", "protokol", "raport", "raport-zlecenia"]


def load_docs(code):
    return json.loads((LANG / f"docs-{code}.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("page", DOC_PAGES)
def test_document_pages_load_the_translations(page):
    html = (LANG.parent / f"{page}.html").read_text(encoding="utf-8")
    assert '<script src="i18n.js" data-docs></script>' in html
    assert '"pl-PL"' not in html, "dates and numbers follow the chosen language (LOCALE)"


@pytest.mark.parametrize("code", OTHER)
def test_document_dictionaries_cover_the_same_texts(code):
    # every Polish document text English has, and every English Mission text Polish has
    need = set(entries(load_docs("en"))) | set(entries(load_docs("pl")))
    missing = need - set(entries(load_docs(code)))
    assert not missing, f"docs-{code}.json misses {len(missing)} texts, e.g. {sorted(missing)[:3]}"


@pytest.mark.parametrize("code", OTHER + ["en", "pl"])
def test_document_patterns_compile_and_use_their_groups(code):
    for pattern, rep in load_docs(code)["re"]:
        groups = re.compile(pattern).groups
        assert all(int(n) <= groups for n in re.findall(r"\$(\d)", rep)), (code, pattern, rep)
