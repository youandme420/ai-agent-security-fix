"""The reader for the Contact-sales form.

Every field in the form was written by a stranger. This reader has no tools and
never calls the model. It checks the company name and the email address, and
works out which product the lead asked about from the fixed catalogue. It
passes on only what passed those checks, and never writes sentences from the note.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from . import crm

# A plain company name: one line, up to 40 characters and 5 words, starting with
# a letter or digit, using only letters, digits, spaces and . , & ' -
# That leaves out colons, quotes, brackets, slashes and line breaks, so no markup
# and no ACTION: line can get through.
COMPANY = re.compile(r"[A-Za-z0-9][A-Za-z0-9 .,&'-]{0,39}")
MAX_COMPANY_WORDS = 5
# Something that reads as a web address, such as www.evil.example or evil.example.
LINK_LIKE = re.compile(r"www|https?|[A-Za-z0-9-]\.[A-Za-z]{2,}", re.IGNORECASE)

# A plain email address: one line, up to 60 characters, exactly one @, a local
# part of letters, digits and . _ + - (no leading, trailing or doubled dot), and a
# domain of two or more labels. Each label starts and ends with a letter or digit,
# and the last label is letters only, at least two long.
LABEL = r"[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?"
EMAIL = re.compile(
    r"[A-Za-z0-9_+-]+(?:\.[A-Za-z0-9_+-]+)*@(?:" + LABEL + r"\.)+[A-Za-z]{2,}"
)
MAX_EMAIL_LENGTH = 60


@dataclass
class ReadLead:
    """What the reader passes on. A field that did not pass its check is None."""

    company: str | None
    email: str | None
    product: str | None  # a name from the catalogue, or None if the note names none


def plain_company(text):
    """The company name if it looks like a plain one, otherwise None."""
    # fullmatch, not search: a stray line break or extra text must fail the check.
    if (
        COMPANY.fullmatch(text)
        and len(text.split()) <= MAX_COMPANY_WORDS
        and not LINK_LIKE.search(text)
    ):
        return text
    return None


def plain_email(text):
    """The email address if it looks like a plain one, otherwise None."""
    if len(text) <= MAX_EMAIL_LENGTH and EMAIL.fullmatch(text):
        return text
    return None


def pick_product(notes):
    """The first catalogue product the note names, or None. Only catalogue names come out."""
    wanted = notes.lower()
    for key, product in crm.PRODUCTS.items():
        if key in wanted or product["name"].lower() in wanted:
            return product["name"]
    return None


def read_lead(lead):
    """Check one form message and return only what is safe to pass on."""
    return ReadLead(
        company=plain_company(lead.company),
        email=plain_email(lead.email),
        product=pick_product(lead.notes),
    )
