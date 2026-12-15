"""
Unit tests for the shared name helper (rule COM-R1).

clean_name() is pure text cleaning with no database, so these tests use no
fixtures and run instantly.
"""

# Third-party imports
import pytest

# Local imports
from app.helpers.names import ABBREVIATIONS, clean_name


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        # Spaces: trimmed at both ends, inner runs collapsed to one.
        ("  credit   card  ", "Credit Card"),
        # InitCap from any case.
        ("SALARY", "Salary"),
        ("medical", "Medical"),
        ("hOmE lOaN", "Home Loan"),
        # A capital after "-" and "/" too.
        ("e-commerce", "E-Commerce"),
        ("E-COMMERCE", "E-Commerce"),
        ("food/groceries", "Food/Groceries"),
        # Known abbreviations stay in capitals, in any position.
        ("home loan emi", "Home Loan EMI"),
        ("HOME LOAN EMI", "Home Loan EMI"),
        ("hdfc credit card", "HDFC Credit Card"),
        ("emi/loan", "EMI/Loan"),
        ("loan-emi", "Loan-EMI"),
        # A word that only contains an abbreviation is not changed.
        ("emily", "Emily"),
        ("lice", "Lice"),
        ("DTH", "DTH"),
        ("IT REFUND", "IT Refund"),
        ("FD INTEREST", "FD Interest"),
        ("OTT SUBSCRIPTION", "OTT Subscription"),
        ("ATM WITHDRAWAL", "ATM Withdrawal"),
        ("SMS CHARGES", "SMS Charges"),
        ("AUTO/CAB", "Auto/Cab"),
        ("tea/coffee", "Tea/Coffee"),
    ],
)
def test_clean_name(raw, expected):
    """COM-R1: the name is cleaned to one stored form."""
    assert clean_name(raw) == expected


def test_clean_name_blank_stays_blank():
    """Blank input becomes empty; the service then rejects it with its own rule."""
    assert clean_name("   ") == ""


def test_clean_name_is_idempotent():
    """Cleaning a cleaned name changes nothing, so re-saving is safe."""
    once = clean_name("  home   LOAN emi ")
    assert clean_name(once) == once


def test_abbreviations_are_stored_in_capitals():
    """Every entry in the list is upper case, or it could never match."""
    assert all(word == word.upper() for word in ABBREVIATIONS)
