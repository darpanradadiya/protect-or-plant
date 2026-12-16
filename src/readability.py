"""Reading level of plain text: the Flesch-Kincaid grade, with a simple syllable counter. Pure, no I/O.

Flesch-Kincaid grade = 0.39 * (words / sentences) + 11.8 * (syllables / words) - 15.59
(Kincaid et al., 1975). Used by tests/test_labels.py on the dashboard's visible words.

Counting rules, kept simple and stated so the result can be checked:
- A sentence ends at ".", "!", "?" or ":" followed by a space or the end, or at a line break.
- A word is a run of letters (with ' or - inside). Pure numbers, percents and IDs such as X-13 are not words:
  "62 acres" counts one word. This leaves numbers out of both counts, which is the usual choice for short
  interface text.
- Syllables: vowel groups (a, e, i, o, u, y), minus a silent final "e" and a silent "-es" or "-ed" ending, at
  least one per word. A short list of common exceptions is fixed by hand.
"""

from __future__ import annotations

import re

_WORD = re.compile(r"(?<![\w-])[A-Za-z]+(?:['\-][A-Za-z]+)*(?![\w-]*\d)")  # "X-13" and "6am" are not words
_SENT = re.compile(r"[.!?:](?=\s|$)|\n+")
_EXCEPTIONS = {"area": 3, "areas": 3, "every": 2, "being": 2, "idea": 3, "ideas": 3, "real": 1, "toward": 2,
               "business": 2, "people": 2, "satellite": 3, "satellites": 3, "create": 2, "created": 3,
               "science": 2, "quiet": 2, "lion": 2, "poem": 2, "fire": 1, "hour": 1, "hours": 1, "our": 1,
               "via": 2, "piano": 3, "react": 2, "reuse": 2, "preview": 2, "evening": 2, "evenings": 2,
               "didn't": 2, "isn't": 2, "aren't": 2, "doesn't": 2, "wasn't": 2, "boston": 2, "excel": 2,
               "priority": 4, "priorities": 4, "likely": 2, "acre": 2, "acres": 2}


def syllables(word: str) -> int:
    """Syllables in one word (letters only)."""
    w = word.lower().strip("'")
    if w.endswith("'s"):
        w = w[:-2]  # possessive: "area's" has the syllables of "area"
    if w in _EXCEPTIONS:
        return _EXCEPTIONS[w]
    if "-" in w:
        return sum(syllables(p) for p in w.split("-") if p)
    if len(w) <= 3:
        return 1
    n = len(re.findall(r"[aeiouy]+", w))
    if w.endswith("e") and not w.endswith(("le", "ee", "ye")) and n > 1:
        n -= 1  # silent e: "make", "share"
    if w.endswith(("es", "ed")) and not w.endswith(("ted", "ded", "ses", "zes", "ces", "ges", "xes", "ches",
                                                       "shes", "ies", "ees", "oes", "ues", "yed")) and n > 1:
        n -= 1  # "lives", "hoped": no extra syllable
    return max(n, 1)


def words(text: str) -> list[str]:
    return _WORD.findall(text)


def sentences(text: str) -> int:
    parts = [p for p in _SENT.split(text) if words(p)]
    return max(len(parts), 1)


def stats(text: str) -> dict:
    """Word, sentence and syllable counts and the Flesch-Kincaid grade of a block of text."""
    ws = words(text)
    n_w, n_s = len(ws), sentences(text)
    n_syl = sum(syllables(w) for w in ws)
    if not n_w:
        return {"words": 0, "sentences": 0, "syllables": 0, "words_per_sentence": 0.0, "syllables_per_word": 0.0,
                "grade": 0.0}
    grade = 0.39 * n_w / n_s + 11.8 * n_syl / n_w - 15.59
    return {"words": n_w, "sentences": n_s, "syllables": n_syl, "words_per_sentence": round(n_w / n_s, 2),
            "syllables_per_word": round(n_syl / n_w, 3), "grade": round(grade, 1)}


def grade(text: str) -> float:
    return stats(text)["grade"]
