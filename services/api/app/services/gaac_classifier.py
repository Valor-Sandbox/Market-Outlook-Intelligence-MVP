"""GAAC relevance classifier — deterministic rules, versioned.

Implements docs/GAAC_PIPELINE.md §3:
* strong signals (title or description): "GAAC", "Global Asset Allocation Committee",
  "Comitê de Alocação Global";
* complementary signals: committee wording, global-allocation context, periodic
  meeting/edition wording, configured committee participants;
* relevant  = a strong signal in the title; or a strong signal in the description corroborated
  by a *specific* signal in the title (global-allocation context or a configured committee
  participant, 1.2); or a consistent combination of complementary
  signals (committee wording + global-allocation context + a meeting/edition reference
  or a configured participant);
* uncertain = a strong signal found only in the description, without a specific corroborating
  signal in the title (it may be an incidental mention or citation inside unrelated content;
  generic committee/meeting wording in the title is not enough, 1.2); or partial
  evidence: two of the complementary categories, or a global-allocation context alone (closest
  topic, so a human decides);
* irrelevant = no signal, or only generic committee/meeting wording. Generic
  macro/allocation content is never relevant on its own.

Any change to these rules must bump CLASSIFIER_VERSION.

Changelog:
* gaac-rules-1.0: initial rules.
* gaac-rules-1.1: a strong signal only in the description no longer makes an item relevant on its
  own. Without any GAAC-related signal in the title it is ``uncertain`` (human triage), because the
  description of unrelated content can merely cite the committee. Requested in the Phase 1 review.
* gaac-rules-1.2: only specific title signals (TITLE_CORROBORATING_SIGNALS) corroborate a
  description-only strong signal; generic committee or meeting/edition wording alone does not.
"""

import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Literal

CLASSIFIER_VERSION = "gaac-rules-1.2"

Status = Literal["relevant", "uncertain", "irrelevant"]

STRONG_PATTERNS: dict[str, re.Pattern[str]] = {
    "gaac_acronym": re.compile(r"\bgaac\b"),
    "global_asset_allocation_committee": re.compile(r"\bglobal asset allocation committee\b"),
    "comite_de_alocacao_global": re.compile(r"\bcomite de alocacao global\b"),
}
COMPLEMENTARY_PATTERNS: dict[str, re.Pattern[str]] = {
    # Other named committees (Copom, FOMC) are not GAAC evidence.
    "committee_wording": re.compile(
        r"(?<!market )\b(comite|committee)\b(?! de politica monetaria)(?! federal de mercado aberto)"
    ),
    "global_allocation_context": re.compile(
        r"\b(alocacao global|global allocation|asset allocation global|alocacao de ativos global)\b"
    ),
    "meeting_or_edition": re.compile(r"\b(reuniao|meeting|edicao|edition)\b"),
}

# Title signals specific enough to corroborate a strong signal found only in the description.
# Generic committee wording and meeting/edition references are deliberately excluded (1.2).
TITLE_CORROBORATING_SIGNALS = frozenset({"global_allocation_context", "committee_member"})


@dataclass(frozen=True)
class Signal:
    name: str
    kind: Literal["strong", "complementary"]
    field: Literal["title", "description"]
    match: str

    def as_dict(self) -> dict[str, str]:
        return {"name": self.name, "kind": self.kind, "field": self.field, "match": self.match}


@dataclass(frozen=True)
class Classification:
    status: Status
    reason: str
    signals: tuple[Signal, ...]
    version: str = CLASSIFIER_VERSION


def normalize(text: str | None) -> str:
    if not text:
        return ""
    decomposed = unicodedata.normalize("NFKD", text)
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", stripped.lower()).strip()


def _find(patterns: dict[str, re.Pattern[str]], kind: str, field: str, text: str) -> list[Signal]:
    out = []
    for name, pattern in patterns.items():
        if m := pattern.search(text):
            out.append(Signal(name=name, kind=kind, field=field, match=m.group(0)))  # type: ignore[arg-type]
    return out


def classify(
    title: str | None, description: str | None, committee_members: Iterable[str] = ()
) -> Classification:
    fields = {"title": normalize(title), "description": normalize(description)}
    signals: list[Signal] = []
    for field, text in fields.items():
        signals += _find(STRONG_PATTERNS, "strong", field, text)
        signals += _find(COMPLEMENTARY_PATTERNS, "complementary", field, text)
        for member in committee_members:
            needle = normalize(member)
            if needle and re.search(rf"\b{re.escape(needle)}\b", text):
                signals.append(Signal("committee_member", "complementary", field, member))  # type: ignore[arg-type]

    strong = [s for s in signals if s.kind == "strong"]
    if strong:
        where = sorted({s.field for s in strong})
        names = sorted({s.name for s in strong})
        corroborated = any(
            s.field == "title" and (s.kind == "strong" or s.name in TITLE_CORROBORATING_SIGNALS)
            for s in signals
        )
        if corroborated:
            return Classification(
                "relevant",
                f"Strong GAAC signal ({', '.join(names)}) in {' and '.join(where)}",
                tuple(signals),
            )
        return Classification(
            "uncertain",
            f"Strong GAAC signal ({', '.join(names)}) only in description, not corroborated by a "
            "specific title signal; may be an incidental mention or citation; needs human triage",
            tuple(signals),
        )

    kinds = {s.name for s in signals}
    has_committee = "committee_wording" in kinds
    has_context = "global_allocation_context" in kinds
    has_meeting_or_member = bool(kinds & {"meeting_or_edition", "committee_member"})
    if has_committee and has_context and has_meeting_or_member:
        return Classification(
            "relevant",
            "Consistent complementary signals: committee wording, global-allocation context and "
            "a meeting/edition reference or configured participant",
            tuple(signals),
        )
    categories = sum((has_committee, has_context, has_meeting_or_member))
    if categories == 2 or (categories == 1 and has_context):
        return Classification(
            "uncertain",
            f"Partial GAAC evidence ({', '.join(sorted(kinds))}); needs human triage",
            tuple(signals),
        )
    if signals:
        return Classification(
            "irrelevant",
            f"Only generic wording ({', '.join(sorted(kinds))}); no GAAC evidence",
            tuple(signals),
        )
    return Classification("irrelevant", "No GAAC signal in title or description", ())
