"""Extract explicit assertions and retain exact source offsets."""

import re
import unicodedata
from dataclasses import dataclass
from datetime import date
from difflib import SequenceMatcher

TYPES = ("Service", "Team", "Person", "Document", "Region")
PREDICATES = {
    "depends on": "DEPENDS_ON", "owns": "OWNS", "leads": "LEADS",
    "runs in": "RUNS_IN", "documents": "DOCUMENTS", "supports": "SUPPORTS",
    "retracts ownership of": "RETRACTS_OWNERSHIP",
}
FUNCTIONAL = frozenset({"OWNS", "LEADS"})
ENTITY = r"(?P<{key}>[^\[\]\n]{{1,96}}?) \[(?P<{key}_type>" + "|".join(TYPES) + r")\]"
DATE = r"\d{4}-\d{2}-\d{2}"
PATTERN = re.compile(
    r"(?m)^[ \t]*" + ENTITY.format(key="subject") + r" (?P<verb>"
    + "|".join(PREDICATES) + r") " + ENTITY.format(key="object")
    + rf"(?: from (?P<start>{DATE})(?: until (?P<end>{DATE}))?)?\.[ \t]*(?=\r?$)"
)


def normalize(text: str) -> str:
    return " ".join(re.findall(r"\w+", unicodedata.normalize("NFKC", text).casefold()))


def day(value: str) -> str:
    result = date.fromisoformat(value).isoformat()
    if value != result:
        raise ValueError("Dates must use YYYY-MM-DD")
    return result


@dataclass(frozen=True)
class Mention:
    name: str
    kind: str
    start: int
    end: int


@dataclass(frozen=True)
class Claim:
    subject: Mention
    predicate: str
    object: Mention
    start: int
    end: int
    valid_from: str | None
    valid_to: str | None


def extract(text: str) -> list[Claim]:
    claims = []
    for match in PATTERN.finditer(text):
        low, high = match["start"], match["end"]
        if low:
            day(low)
        if high and day(high) <= low:
            raise ValueError("Validity end must follow start")
        claims.append(Claim(
            Mention(match["subject"].strip(), match["subject_type"], *match.span("subject")),
            PREDICATES[match["verb"]],
            Mention(match["object"].strip(), match["object_type"], *match.span("object")),
            match.start(), match.end(), low, high,
        ))
    return claims


class Resolver:
    def __init__(self, aliases: dict[str, dict[str, list[str]]] | None = None):
        self.aliases = aliases or {}

    def resolve(self, name: str, kind: str) -> tuple[str, str]:
        key = normalize(name)
        if not key:
            raise ValueError("Entity name requires a letter or digit")
        candidates = {
            canonical for canonical, variants in self.aliases.get(kind, {}).items()
            if key in {normalize(value) for value in [canonical, *variants]}
        }
        if len(candidates) == 1:
            canonical = next(iter(candidates))
            return canonical, "normalized exact" if normalize(canonical) == key else "typed alias"
        if candidates:
            return name, "ambiguous alias retained"
        return name, "normalized exact"

    def suggestions(self, name: str, kind: str) -> list[tuple[str, float]]:
        key = normalize(name)
        scores = [
            (canonical, max(SequenceMatcher(None, key, normalize(value)).ratio()
                            for value in [canonical, *variants]))
            for canonical, variants in self.aliases.get(kind, {}).items()
        ]
        return sorted((row for row in scores if row[1] >= .65), key=lambda row: (-row[1], row[0]))[:5]
