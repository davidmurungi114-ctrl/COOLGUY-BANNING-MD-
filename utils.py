"""COOLGUY BANNING TECH — phone number parsing/normalisation."""
from __future__ import annotations

import re
from dataclasses import dataclass

from regions import REGIONS

_DIGITS = re.compile(r"\D+")
MIN_LOCAL = 5
MAX_TOTAL = 15


class NumberError(ValueError):
    """Raised when the supplied number cannot be normalised."""


@dataclass(frozen=True)
class Target:
    cc: str
    local: str

    @property
    def e164(self) -> str:
        return f"+{self.cc}{self.local}"

    @property
    def login(self) -> str:
        return f"{self.cc}{self.local}"

    @property
    def pretty(self) -> str:
        return f"+{self.cc} {self.local}"


def digits_only(raw: str) -> str:
    if not raw:
        return ""
    text = raw.strip()
    if text.startswith("+"):
        text = text[1:]
    elif text.startswith("00"):
        text = text[2:]
    return _DIGITS.sub("", text)


def _split(digits: str) -> tuple[str, str]:
    for size in (3, 2, 1):
        cc = digits[:size]
        if cc in REGIONS and len(digits) - size >= MIN_LOCAL:
            return cc, digits[size:]
    for size in (2, 3, 1):
        cc = digits[:size]
        if cc and len(digits) - size >= MIN_LOCAL:
            return cc, digits[size:]
    raise NumberError("Number too short or country code not recognisable.")


def parse_target(raw: str) -> Target:
    digits = digits_only(raw)
    if not digits:
        raise NumberError("No digits found.")
    if len(digits) < 8:
        raise NumberError("Too short — include country code and full number.")
    if len(digits) > MAX_TOTAL:
        raise NumberError(f"Too long — max {MAX_TOTAL} digits including country code.")

    cc, local = _split(digits)
    if not MIN_LOCAL <= len(local) <= MAX_TOTAL - len(cc):
        raise NumberError("Local part length look wrong for that country code.")
    return Target(cc=cc, local=local)
