"""Search-expression matching for table column filters."""

from dataclasses import dataclass
from fnmatch import fnmatchcase
from functools import lru_cache


@dataclass(frozen=True, slots=True)
class SearchTerm:
    pattern: str
    exclude: bool
    anchor_start: bool
    anchor_end: bool

    def matches(self, value: str) -> bool:
        glob = self.pattern
        if not self.anchor_start:
            glob = f"*{glob}"
        if not self.anchor_end:
            glob = f"{glob}*"
        matched = fnmatchcase(value.casefold(), glob.casefold())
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

        if token:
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
