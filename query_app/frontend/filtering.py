"""Search-expression matching for table column filters."""

from dataclasses import dataclass
from functools import lru_cache
import re


@dataclass(frozen=True, slots=True)
class SearchTerm:
    pattern: str
    exclude: bool
    anchor_start: bool
    anchor_end: bool

    def matches(self, value: str) -> bool:
        regex = _wildcard_regex(self.pattern)
        if not self.anchor_start:
            regex = f".*{regex}"
        if not self.anchor_end:
            regex = f"{regex}.*"
        matched = re.fullmatch(regex, value, flags=re.IGNORECASE) is not None
        return not matched if self.exclude else matched


@lru_cache(maxsize=256)
def parse_search_expression(expression: str) -> tuple[SearchTerm, ...]:
    """Parse whitespace-separated wildcard terms into an AND expression."""
    terms: list[SearchTerm] = []
    for token in expression.split():
        exclude = token.startswith("-")
        if exclude:
            token = token[1:]

        anchor_start = token.startswith("^")
        if anchor_start:
            token = token[1:]

        anchor_end = token.endswith("$")
        if anchor_end:
            token = token[:-1]

        if token or (anchor_start and anchor_end):
            terms.append(
                SearchTerm(
                    pattern=token,
                    exclude=exclude,
                    anchor_start=anchor_start,
                    anchor_end=anchor_end,
                )
            )
    return tuple(terms)


def matches_search_expression(value: str, expression: str) -> bool:
    """Return whether a value satisfies every term in a search expression."""
    return all(term.matches(value) for term in parse_search_expression(expression))


def _wildcard_regex(pattern: str) -> str:
    """Translate * and ** to unrestricted and non-underscore regex wildcards."""
    parts: list[str] = []
    index = 0
    while index < len(pattern):
        if pattern.startswith("**", index):
            parts.append("[^_]*")
            index += 2
        elif pattern[index] == "*":
            parts.append(".*")
            index += 1
        else:
            parts.append(re.escape(pattern[index]))
            index += 1
    return "".join(parts)
