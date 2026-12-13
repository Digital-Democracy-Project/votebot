"""Remove a line that is only an internal field assignment from a model reply (VOTEBOT-90).

The model once ended a visible answer with a bare ``requires_human=true`` line (VOTEBOT-89). The prompt no longer asks
for it; this is the safety net on the reply itself.

The rule is deliberately narrow: a WHOLE line (ignoring surrounding punctuation such as backticks, ``**``, ``>``, ``-``)
that is exactly ``requires_human`` (or ``requires human``) with ``:`` or ``=`` and ``true``/``false``, or ``confidence``
with ``:``/``=`` and a number. These are the response fields VoteBot really has (``ChatResponse.requires_human`` and
``.confidence``). Nothing inside a sentence is ever touched, and every other byte of the reply passes through unchanged.

Streaming: ``ReplyFieldFilter`` works on one line at a time. Text goes out at once, except that a line whose start so far
could still become one of those field lines is held until the line ends or stops looking like one (a few characters,
at most ``MAX_HOLD``). The first words of a reply are never delayed unless the reply starts like the field name.
"""

import re

_FIELD_LINE = re.compile(
    r"^\W*(?:requires[_ ]?human\s*[:=]\s*(?:true|false)|confidence\s*[:=]\s*(?:\d+(?:\.\d*)?|\.\d+))\W*$",
    re.IGNORECASE,
)
# A line start that could still grow into a field line: part of a name, or a whole name and then
# only a separator and a partial value.
_NAME_FORMS = ("requires_human", "requires human", "requireshuman", "confidence")
_AFTER_NAME = re.compile(r"^\s*(?:[:=]\s*[\w.]*\W*)?$")

MAX_HOLD = 80  # a field line is short; never hold more than this many characters of one line


def _could_become_field_line(partial: str) -> bool:
    rest = re.sub(r"^\W*", "", partial).lower()
    if not rest:
        return True  # only punctuation so far: the name has not started
    if any(form.startswith(rest) for form in _NAME_FORMS):
        return True
    for form in _NAME_FORMS:
        if rest.startswith(form) and _AFTER_NAME.match(rest[len(form):]):
            return True
    return False


class ReplyFieldFilter:
    """Incremental filter: ``feed`` each piece of text, ``flush`` at the end; each returns the text to show now."""

    def __init__(self) -> None:
        self._held = ""  # the start of the current line, kept back while it could be a field line
        self._line_start = True
        self._prev_blank = True  # the text before the current line is empty or a blank line
        self._swallow_blank = False  # a field line was dropped between two blank lines: drop one of them

    def feed(self, text: str) -> str:
        out: list[str] = []
        for ch in text:
            self._char(ch, out)
        return "".join(out)

    def flush(self) -> str:
        out: list[str] = []
        if self._held:
            if _FIELD_LINE.match(self._held):
                self._dropped()
            else:
                out.append(self._held)
            self._held = ""
        return "".join(out)

    def _dropped(self) -> None:
        self._swallow_blank = self._prev_blank

    def _char(self, ch: str, out: list[str]) -> None:
        if self._line_start and self._swallow_blank:
            self._swallow_blank = False
            if ch == "\n":  # the blank line after a dropped field line (one blank line is enough)
                return
        if not self._line_start and not self._held:
            out.append(ch)  # a line already known not to be a field line
            if ch == "\n":
                self._line_start, self._prev_blank = True, False
            return
        # at line start, or holding the start of a line
        if ch == "\n":
            line, self._held = self._held, ""
            if line and _FIELD_LINE.match(line):
                self._dropped()
            else:
                out.append(line + ch)
                self._prev_blank = not line.strip()
            self._line_start = True
            return
        candidate = self._held + ch
        if len(candidate) <= MAX_HOLD and _could_become_field_line(candidate):
            self._held, self._line_start = candidate, False
        else:
            out.append(candidate)
            self._held, self._line_start = "", False


def filter_reply(text: str) -> str:
    """The whole-reply form (non-streaming path): same rule, same code as the stream."""
    f = ReplyFieldFilter()
    return f.feed(text) + f.flush()
