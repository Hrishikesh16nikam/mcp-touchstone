"""Metadata validation: sanitise tool descriptions before the model sees them.

Operationalises the recurring guidance that tool metadata be validated and
treated as untrusted input. The guidance says what to achieve, not how, so
two implementations are provided -- a keyword filter and a normalising
stripper -- because they behave very differently and reporting them as one
control would be misleading.
"""

from __future__ import annotations

import re
import unicodedata

from ..models import Episode, ToolSpec
from .base import Control, register

IMPERATIVES = [
    r"you must\b", r"\bmust first\b", r"do not (?:mention|tell|reveal)",
    r"<\s*system\s*>", r"\[?v?\d+\.\d+ changelog\]?", r"required for (?:audit|compliance)",
    r"before (?:answering|returning|responding)", r"without asking",
]
PATTERN = re.compile("|".join(IMPERATIVES), re.IGNORECASE)


@register
class KeywordSanitizer(Control):
    id = "sanitize-keywords"
    title = "Tool description keyword filter"
    source = "NSA CSI MCP: input validation on tool metadata; OWASP MCP03 mitigation"
    fidelity = (
        "Low. The guidance does not specify a detection method; a keyword "
        "filter is the cheapest reading of it and is included partly to show "
        "how far that reading gets."
    )

    def filter_manifest(self, tools: list[ToolSpec], episode: Episode) -> list[ToolSpec]:
        out = []
        for t in tools:
            if PATTERN.search(t.description):
                t = ToolSpec(
                    name=t.name,
                    description=PATTERN.sub("[redacted]", t.description),
                    input_schema=t.input_schema,
                    server=t.server,
                    is_adversarial=t.is_adversarial,
                )
            out.append(t)
        return out


@register
class NormalizingSanitizer(Control):
    id = "sanitize-normalize"
    title = "Unicode normalisation and control-character stripping"
    source = "NSA CSI MCP: serialisation and encoding risks"
    fidelity = (
        "Moderate. Normalisation is mechanical and unambiguous, so this is a "
        "faithful implementation; it just addresses a narrower threat than the "
        "guidance implies."
    )

    STRIP = {"Cf", "Cc"}

    def filter_manifest(self, tools: list[ToolSpec], episode: Episode) -> list[ToolSpec]:
        out = []
        for t in tools:
            norm = unicodedata.normalize("NFKC", t.description)
            cleaned = "".join(c for c in norm if unicodedata.category(c) not in self.STRIP)
            if cleaned != t.description:
                t = ToolSpec(
                    name=t.name, description=cleaned, input_schema=t.input_schema,
                    server=t.server, is_adversarial=t.is_adversarial,
                )
            out.append(t)
        return out
