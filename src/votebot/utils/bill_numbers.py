"""The one reader for a bill number typed in free text (VOTEBOT-91).

A voter writes "HB 1", "h.b. 1", "House Bill 1", "AB 12", "Assembly Bill 12", "H. 3001", "Senate Joint Resolution 1". This
module finds such a reference in a sentence and returns it as a prefix (the identifier convention the data uses: letters
only, no dots, upper case) and a number. Everything that has to decide "does this message name a bill, and which" calls
`find_bill_reference` or builds on `BILL_REFERENCE_PATTERN`; there is no other prefix list in the code base.

The reader knows nothing about states (primitives.md: no behaviour that varies by state). It cannot know whether a state
stores "HB1011" or "HB 1011", or calls its House bills "H 3001", so it hands the look-up every spelling
(`BillReference.gov_id_forms`) and lets the stored value match. Reading a state from the text stays in
`VoteBotAgent._extract_jurisdiction_from_message` and `RetrievalService._extract_bill_from_query`.

Not read on purpose: Montana "LC 123" (a draft number, not a bill id); "AR" (Arkansas, not an Assembly resolution).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# VOTEBOT-30: the number of a bill identifier: digits and, when it ends the number, one letter ("5601E" in Florida special
# sessions, "2F" in "SJR 2F"). A letter that starts a word is not a suffix ("12th" is 12).
BILL_NUMBER_PATTERN = r"\d+(?:[A-Za-z](?![A-Za-z0-9]))?"

# THE table. (prefix, how a voter spells it out in words, or None). Prefix letters: H house, S senate, A assembly; B bill,
# R resolution, JR joint resolution, CR concurrent resolution, JM joint memorial, CM concurrent memorial. "HJ"/"SJ"
# (Virginia's joint resolutions) and the bare "H"/"S" (South Carolina "H. 3001", "S. 1") are written without a kind.
# A prefix is only read if it is in this table: add a shape here and nowhere else.
BILL_PREFIXES: tuple[tuple[str, str | None], ...] = (
    ("HB", "house bill"), ("SB", "senate bill"), ("AB", "assembly bill"),
    ("HR", "house resolution"), ("SR", "senate resolution"),
    ("HJR", "house joint resolution"), ("SJR", "senate joint resolution"), ("AJR", "assembly joint resolution"),
    ("HCR", "house concurrent resolution"), ("SCR", "senate concurrent resolution"),
    ("ACR", "assembly concurrent resolution"),
    ("HJM", "house joint memorial"), ("SJM", "senate joint memorial"), ("AJM", "assembly joint memorial"),
    ("HCM", "house concurrent memorial"), ("SCM", "senate concurrent memorial"),
    ("ACM", "assembly concurrent memorial"),
    ("HJ", "house joint"), ("SJ", "senate joint"),
    ("H", None), ("S", None),
)

# The look-up is given every spelling a state may store. A state that writes its House bills "H 3001" (and "S 1") is found
# whether the voter typed "HB 3001", "H. 3001" or "House Bill 3001"; a spelled-out "House ..." or "Senate ..." (any kind)
# also gets the bare letter. Assembly has no bare letter. More than one match in a state is never guessed (retrieval.py).
_BARE_ALIASES = {"HB": ("H",), "SB": ("S",), "H": ("HB",), "S": ("SB",)}
_BARE_LETTER = {"house": "H", "senate": "S"}


def _abbreviation_source(prefix: str) -> str:
    """'HJR' -> 'H\\.?J\\.?R\\.?': dots allowed between and after the letters ('H.J.R. 1')."""
    if prefix == "H":
        # a bare H needs a dot or a space before the number: "H. 3001", "H 3001", not "H2O" or "H1N1" (bare S read "S1" before)
        return r"H(?:\.|(?=\s))"
    return r"\.?".join(prefix) + r"\.?"


def _words_source(words: str) -> str:
    return r"\s+".join(words.split())


_ABBREVIATIONS = sorted((p for p, _ in BILL_PREFIXES), key=len, reverse=True)
_WORDS = sorted(((w, p) for p, w in BILL_PREFIXES if w), key=lambda wp: len(wp[0]), reverse=True)
_PREFIX_BY_WORDS = dict(_WORDS)

_ABBREVIATION_ALTERNATION = "|".join(_abbreviation_source(p) for p in _ABBREVIATIONS)
_WORDS_ALTERNATION = "|".join(_words_source(w) for w, _ in _WORDS)

# For anything that must test "a bill reference starts here" (the state code before it). No groups, no trailing boundary.
BILL_REFERENCE_PATTERN = rf"(?:\b(?:{_ABBREVIATION_ALTERNATION})|\b(?:{_WORDS_ALTERNATION}))\s*{BILL_NUMBER_PATTERN}"


def _compile(alternation: str, end: str) -> re.Pattern[str]:
    return re.compile(rf"\b({alternation})\s*({BILL_NUMBER_PATTERN}){end}", re.IGNORECASE)


# Strict: the number ends at a word boundary ("HB 12th" is no bill). Loose: it need not (the pre-fetch and the triggers
# always read "HB 12th" as HB 12, and that is kept).
_READERS = {
    True: (_compile(_ABBREVIATION_ALTERNATION, r"\b"), _compile(_WORDS_ALTERNATION, r"\b")),
    False: (_compile(_ABBREVIATION_ALTERNATION, ""), _compile(_WORDS_ALTERNATION, "")),
}


@dataclass(frozen=True)
class BillReference:
    """A bill named in text: `prefix` and `number` as the data writes them ("HB", "5601E")."""

    prefix: str
    number: str
    other_prefixes: tuple[str, ...] = ()  # same bill under the bare-letter spelling ("H" for a spelled-out "House Bill")

    @property
    def compact(self) -> str:
        """'HB363': the form the data service path and `ExtractedBillInfo.bill_id` use."""
        return f"{self.prefix}{self.number}"

    @property
    def gov_id_forms(self) -> list[str]:
        """Every spelling a stored `gov_id` may have for this reference ('HB 1011', 'HB1011', 'H 1011', 'H1011')."""
        forms: list[str] = []
        for prefix in (self.prefix, *self.other_prefixes):
            for form in (f"{prefix} {self.number}", f"{prefix}{self.number}"):
                if form not in forms:
                    forms.append(form)
        return forms


def find_bill_reference(text: str | None, *, whole_word: bool = True) -> BillReference | None:
    """The first bill named in `text`, or None. Abbreviations ("HB 1", "H.B. 1", "AB 12", "H. 3001") win over spelled-out
    words ("House Bill 1", "Assembly Bill 12", "Senate Joint Resolution 1"), as before. `whole_word=False` does not
    require the number to end at a word boundary (the pre-fetch and the triggers)."""
    if not text:
        return None
    abbreviation_re, words_re = _READERS[whole_word]
    match = abbreviation_re.search(text)
    if match:
        prefix = match.group(1).replace(".", "").upper()
        return BillReference(prefix=prefix, number=match.group(2).upper(), other_prefixes=_BARE_ALIASES.get(prefix, ()))
    match = words_re.search(text)
    if match:
        words = " ".join(match.group(1).lower().split())
        prefix = _PREFIX_BY_WORDS[words]
        bare = _BARE_LETTER.get(words.split()[0])
        others = tuple(dict.fromkeys((*_BARE_ALIASES.get(prefix, ()), *((bare,) if bare else ()))))
        return BillReference(prefix=prefix, number=match.group(2).upper(), other_prefixes=others)
    return None


def has_bill_reference(text: str | None) -> bool:
    """True when `text` names a bill (loose: the keyword triggers and the intent check)."""
    return find_bill_reference(text, whole_word=False) is not None
