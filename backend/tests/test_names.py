"""
Unit tests for the shared name helper (rule COM-R1).

clean_name() is pure text cleaning with no database, so these tests use no
fixtures and run instantly.
"""

# Third-party imports
import pytest

# Local imports
from app.helpers.names import ABBREVIATIONS, clean_merchant_text, clean_name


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
        # Insurer abbreviations (INS-R2).
        ("plic", "PLIC"),
        ("tata aia", "Tata AIA"),
        ("SBI LIFE", "SBI Life"),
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


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        # Spaces: trimmed at both ends, inner runs collapsed to one.
        ("  srinivas   &  sons  ", "Srinivas & Sons"),
        # InitCap from any case.
        ("SRINIVAS & SONS", "Srinivas & Sons"),
        ("amazon", "Amazon"),
        # A capital after "-" and "/" too; digits are kept.
        ("d-mart", "D-Mart"),
        ("D-MART", "D-Mart"),
        ("7-eleven", "7-Eleven"),
        ("food/groceries", "Food/Groceries"),
        # MER-R1: a letter after an apostrophe stays in lower case.
        ("domino's", "Domino's"),
        ("DOMINO'S", "Domino's"),
        ("nature's basket", "Nature's Basket"),
        # A word with an apostrophe is never an abbreviation.
        ("it's", "It's"),
        ("IT'S A SHOP", "It's A Shop"),
        # Known abbreviations stay in capitals, for whole words only.
        ("sbi atm", "SBI ATM"),
        ("hdfc bank atm", "HDFC Bank ATM"),
        ("hp petrol pump", "HP Petrol Pump"),
        ("tgspdcl (electricity)", "TGSPDCL (Electricity)"),
        ("hmwssb (water)", "HMWSSB (Water)"),
        ("it refund", "IT Refund"),
        ("emily", "Emily"),
        # Punctuation allowed by MER-R2 and MER-R3 is kept.
        ("sri sai medicals pvt. ltd.", "Sri Sai Medicals Pvt. Ltd."),
        ("bandlaguda jagir (main road)", "Bandlaguda Jagir (Main Road)"),
    ],
)
def test_clean_merchant_text(raw, expected):
    """MER-R1: a merchant name or location is cleaned to one stored form."""
    assert clean_merchant_text(raw) == expected


def test_clean_merchant_text_blank_stays_blank():
    """Blank input becomes empty; the service then stores a blank location as NULL
    (MER-R3) or rejects a blank name (MER-R2)."""
    assert clean_merchant_text("   ") == ""


def test_clean_merchant_text_is_idempotent():
    """Cleaning a cleaned value changes nothing, so re-saving is safe."""
    once = clean_merchant_text("  dOMINO'S   sbi atm ")
    assert clean_merchant_text(once) == once


def test_clean_name_is_unchanged_for_apostrophes():
    """The shared clean_name keeps its old behaviour; only merchants differ."""
    assert clean_name("domino's") == "Domino'S"
