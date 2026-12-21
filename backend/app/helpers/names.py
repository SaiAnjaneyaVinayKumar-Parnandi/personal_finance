"""
Personal Finance Management System (PFMS)
Name helpers

Purpose:
    Cleans names typed by the user so they are stored one way only, whatever
    the spacing or case: extra spaces removed, InitCap applied, and known
    abbreviations kept in capitals ("home loan emi" -> "Home Loan EMI").

Notes:
    Used by the services of every module that stores names (category,
    sub-category, merchant, ...), so the rule is written once (rule COM-R1).
    Only cleaning happens here; the checks (blank, length, allowed
    characters, duplicates) stay in each service, with their own rule ids.
    clean_merchant_text is the merchant-only version: it also keeps a letter
    after an apostrophe in lower case (rule MER-R1).
"""

# Standard library imports
# Regular expressions, used to find each word between spaces, "-" and "/".
import re

# Words always stored in capitals, whatever the user types (rule COM-R1).
# Add a new abbreviation here when real data needs it, e.g. "LIC" or "SIP".
ABBREVIATIONS = {
    "EMI",
    "LIC",
    "SIP",
    "HDFC",
    "SBI",
    "IPPB",
    "DTH",
    "SMS",
    "IT",
    "FD",
    "MF",
    "RD",
    "OTT",
    "ATM",
    "HP",
    "TGSPDCL",
    "HMWSSB",
    "PLIC",
    "AIA",
}


def _upper_if_abbreviation(match: re.Match) -> str:
    """Return the matched word in capitals if it is a known abbreviation."""
    word = match.group()
    return word.upper() if word.upper() in ABBREVIATIONS else word


def _init_cap_word(match: re.Match) -> str:
    """Return the matched word with a capital first letter and the rest in lower case."""
    word = match.group()
    return word[0].upper() + word[1:].lower()


def clean_name(raw_name: str) -> str:
    """Return the name trimmed, with single spaces, in InitCap, and with
    known abbreviations in capitals (rule COM-R1)."""

    # Remove spaces at both ends and collapse inner runs of spaces to one.
    name = " ".join(raw_name.split())

    # InitCap: a capital at the start of every word, also after "-" and "/".
    name = name.title()

    # Known abbreviations go back to capitals, between spaces, "-" and "/" ("Emi" -> "EMI").
    name = re.sub(r"[A-Za-z]+", _upper_if_abbreviation, name)

    # Hand the cleaned name back to the caller.
    return name


def clean_merchant_text(raw_text: str) -> str:
    """Return a merchant name or location trimmed, with single spaces, in
    InitCap, and with known abbreviations in capitals (rule MER-R1).

    Unlike clean_name, a letter after an apostrophe stays in lower case and a
    word with an apostrophe is never treated as an abbreviation
    ("domino's" -> "Domino's", "it's" -> "It's")."""

    # Remove spaces at both ends and collapse inner runs of spaces to one.
    name = " ".join(raw_text.split())

    # InitCap: a capital at the start of every word, also after "-" and "/", but
    # not after an apostrophe ("domino's" -> "Domino's").
    name = re.sub(r"[A-Za-z]+(?:'[A-Za-z]+)*", _init_cap_word, name)

    # Known abbreviations go back to capitals, for whole words only, so a word
    # with an apostrophe ("It's") is never changed ("Sbi Atm" -> "SBI ATM").
    name = re.sub(r"[A-Za-z]+(?:'[A-Za-z]+)*", _upper_if_abbreviation, name)

    # Hand the cleaned name back to the caller.
    return name
