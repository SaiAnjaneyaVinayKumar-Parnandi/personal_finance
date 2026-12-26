"""
Personal Finance Management System (PFMS)
Insurance service

Purpose:
    Holds the business rules for insurance policies: adding a policy,
    recording a premium payment, changing the premium amount, grace period or
    auto debit, deactivating and reactivating a policy, and listing policies.
    Each function checks the rules, talks to the database and raises an
    insurance exception with its rule id when a rule is broken.

Notes:
    A policy keeps only its current status; the payment history comes later
    from the Transactions module (INS-R1). The name is cleaned as in COM-R1
    (INS-R2). The policy number must be unique (INS-R4); the service checks
    this first and the database constraint is the safety net. The dates must
    stay in order (INS-R8 to INS-R11). Recording a payment moves the next due
    date by the frequency, and the remarks are always written by the service
    (INS-R14, INS-R16). A policy is never deleted: it is deactivated instead
    (INS-R18, INS-R19).
"""

# Standard library imports
# calendar: gives the number of days in a month, to keep a due day inside a
# short month (rule INS-R16).
import calendar

# date: the Python type of a date, and today's date for the payment and last
# payment checks (INS-R8, INS-R16).
from datetime import date

# Decimal: the exact money type, to check the amount's decimal places (INS-R5).
from decimal import Decimal

# Third-party imports
# select: query builder for reading insurance policies.
from sqlalchemy import select

# IntegrityError: the error the database raises when a constraint is broken,
# such as a duplicate policy number (INS-R4).
from sqlalchemy.exc import IntegrityError

# Session: the type of the database session every service function receives.
from sqlalchemy.orm import Session

# Local imports
# Allowed premium frequencies, used for the due day check (INS-R9) and to move
# the next due date after a payment (INS-R16).
from app.enums.insurance.premium_frequency import PremiumFrequency

# Exceptions the rules raise: not found (404), conflict (409) and
# validation (422).
from app.exceptions.insurance.insurance import (
    InsuranceConflictException,
    InsuranceNotFoundException,
    InsuranceValidationException,
)

# clean_name: cleans the policy name as in COM-R1 (INS-R2).
from app.helpers.names import clean_name

# The insurance table, used to read and change insurance policies.
from app.models.insurance.insurance import Insurance

# The request shapes the service receives, one for each action.
from app.schemas.insurance.insurance import (
    InsuranceActivate,
    InsuranceCreate,
    InsuranceDeactivate,
    InsurancePayment,
    InsuranceUpdate,
)


def build_remarks(last_payment_date: date, next_due_date: date | None) -> str:
    """Return the remark PFMS writes after a policy is created or a payment is
    recorded (rule INS-R14).

    With a next due date: "2026 premium paid on 06-Apr-2026. Next premium due
    on 10-Mar-2027." Without one (the final premium): "Final premium paid on
    10-Mar-2031. No more dues." The year in the first text is the year of the
    last payment date."""

    # A next due date exists: the normal text, with the year of the payment
    # and both dates as DD-Mon-YYYY.
    if next_due_date is not None:
        return (
            f"{last_payment_date.year} premium paid on {last_payment_date.strftime('%d-%b-%Y')}. "
            f"Next premium due on {next_due_date.strftime('%d-%b-%Y')}."
        )

    # No next due date: this was the final premium (rule INS-R14).
    return (
        f"Final premium paid on {last_payment_date.strftime('%d-%b-%Y')}. No more dues."
    )


def create_insurance(session: Session, insurance_details: InsuranceCreate) -> Insurance:
    """Add an insurance policy and return it.

    Rules checked: the name is cleaned and has 1 to 100 characters (INS-R2),
    the policy number has 1 to 30 characters and is unique (INS-R4), the
    amount is above 0 with at most 2 decimals (INS-R5), the grace period is 0
    to 90 (INS-R12), the dates are in order and match the frequency (INS-R8 to
    INS-R11). The remarks are written by the service (INS-R14) and a new
    policy is always active (INS-R15). Raises InsuranceValidationException or
    InsuranceConflictException when a rule is broken."""

    # Clean and check the name with the shared rules (COM-R1).
    name = clean_name(insurance_details.insurance_name)

    # Check that the insurance name is not empty (rule INS-R2).
    if not name:
        raise InsuranceValidationException("INS-R2: Insurance Name cannot be empty.")

    # Check that the insurance name is at most 100 characters (rule INS-R2).
    if len(name) > 100:
        raise InsuranceValidationException(
            "INS-R2: Insurance Name cannot be longer than 100 characters."
        )

    # Clean the policy number: spaces at both ends removed, repeated spaces
    # collapsed to one, and capitals, so the same policy cannot be entered twice
    # in different cases (rule INS-R4).
    policy_num = " ".join(insurance_details.policy_number.split()).upper()

    # Check that the policy number is not empty (rule INS-R4).
    if not policy_num:
        raise InsuranceValidationException("INS-R4: Policy Number cannot be empty.")

    # Check that the policy number is at most 30 characters (rule INS-R4).
    if len(policy_num) > 30:
        raise InsuranceValidationException(
            "INS-R4: Policy Number cannot be more than 30 characters."
        )

    # The premium amount must be greater than 0 (rule INS-R5).
    if insurance_details.premium_amount <= 0:
        raise InsuranceValidationException(
            "INS-R5: Premium amount must be greater than 0."
        )

    # The premium amount cannot be more than 9999999999.99, the most the column
    # can hold (rule INS-R5).
    if insurance_details.premium_amount > Decimal("9999999999.99"):
        raise InsuranceValidationException(
            "INS-R5: Premium amount cannot be more than 9999999999.99."
        )

    # This check comes before the decimal places check on purpose: quantize()
    # fails on a very large amount.
    # The premium amount can have at most 2 decimal places (rule INS-R5).
    if insurance_details.premium_amount != insurance_details.premium_amount.quantize(
        Decimal("0.01")
    ):
        raise InsuranceValidationException(
            "INS-R5: Premium amount can have at most 2 decimal places."
        )

    # The grace period is optional; when given, it must be from 0 to 90 days
    # (rule INS-R12).
    if insurance_details.grace_period_days is not None:
        # A grace period below 0 or above 90 days is refused.
        if (
            insurance_details.grace_period_days < 0
            or insurance_details.grace_period_days > 90
        ):
            raise InsuranceValidationException(
                "INS-R12: Grace period must be from 0 to 90 days."
            )

    # The last payment date cannot be a future date (rule INS-R8).
    if insurance_details.last_payment_date > date.today():
        raise InsuranceValidationException(
            "INS-R8: Last payment date cannot be in the future."
        )

    # The last payment date cannot be earlier than the start date (rule INS-R8).
    if insurance_details.last_payment_date < insurance_details.start_date:
        raise InsuranceValidationException(
            "INS-R8: Last payment date cannot be before the start of the Insurance."
        )

    # A One-Time policy has no more premiums and no payout: it has no premium end
    # date, no maturity date, and its next due date is the renewal date
    # (rules INS-R9 to INS-R11).
    if insurance_details.premium_frequency == PremiumFrequency.ONE_TIME:
        # A One-Time policy cannot have a premium end date (rule INS-R10).
        if insurance_details.premium_end_date is not None:
            raise InsuranceValidationException(
                "INS-R10: A One-Time policy cannot have a premium end date."
            )

        # A One-Time policy cannot have a maturity date (rule INS-R11).
        if insurance_details.maturity_date is not None:
            raise InsuranceValidationException(
                "INS-R11: A One-Time policy cannot have a maturity date."
            )

        # A One-Time policy needs a next due date, its renewal date (rule INS-R9).
        if insurance_details.next_due_date is None:
            raise InsuranceValidationException(
                "INS-R9: A One-Time policy needs a next due date, its renewal date."
            )

    # A Monthly, Quarterly or Half-Yearly policy must fall due on day 1 to 28, so a
    # short month never changes the due day (rule INS-R9).
    if insurance_details.premium_frequency in (
        PremiumFrequency.HALF_YEARLY,
        PremiumFrequency.QUARTERLY,
        PremiumFrequency.MONTHLY,
    ):
        if insurance_details.next_due_date is not None:
            if insurance_details.next_due_date.day > 28:
                raise InsuranceValidationException(
                    "INS-R9: The due day of a Monthly, Quarterly or Half-Yearly policy must be from 1 to 28."
                )

    # When given, the next due date must be later than the last payment date
    # (rule INS-R9).
    if (
        insurance_details.next_due_date is not None
        and insurance_details.next_due_date <= insurance_details.last_payment_date
    ):
        raise InsuranceValidationException(
            "INS-R9: Next due date must be later than the last payment date."
        )

    # The next due date can be blank only when the premium end date is given,
    # because blank means no more premiums are due (rule INS-R9).
    if (
        insurance_details.next_due_date is None
        and insurance_details.premium_end_date is None
    ):
        raise InsuranceValidationException(
            "INS-R9: Next due date can be blank only when the premium end date is given."
        )

    # When both are given, the premium end date cannot be earlier than the next
    # due date: the last premium is due on the end date itself (rule INS-R10).
    if (
        insurance_details.next_due_date is not None
        and insurance_details.premium_end_date is not None
    ) and insurance_details.premium_end_date < insurance_details.next_due_date:
        raise InsuranceValidationException(
            "INS-R10: Premium end date cannot be earlier than the next due date."
        )

    # When both are given, the maturity date cannot be earlier than the premium
    # end date (rule INS-R11).
    if (
        insurance_details.premium_end_date is not None
        and insurance_details.maturity_date is not None
    ) and insurance_details.maturity_date < insurance_details.premium_end_date:
        raise InsuranceValidationException(
            "INS-R11: Maturity date cannot be earlier than the premium end date."
        )

    # The same policy number cannot be added twice (rule INS-R4). The service
    # checks first for a clear message; the database constraint is the safety net.
    query = select(Insurance).where(Insurance.policy_number == policy_num)

    # Run the query and get the existing policy, or None if there is none.
    result = session.execute(query).scalar_one_or_none()

    # A policy with this number already exists (rule INS-R4).
    if result is not None:
        raise InsuranceConflictException(
            f"INS-R4: Policy number '{policy_num}' already exists"
        )

    # Build the new policy with the cleaned values. The remarks are written by PFMS
    # (rule INS-R14) and a new policy is always active (rule INS-R15).
    new_insurance = Insurance(
        insurance_name=name,
        insurance_type=insurance_details.insurance_type,
        policy_number=policy_num,
        premium_amount=insurance_details.premium_amount,
        premium_frequency=insurance_details.premium_frequency,
        start_date=insurance_details.start_date,
        premium_end_date=insurance_details.premium_end_date,
        maturity_date=insurance_details.maturity_date,
        grace_period_days=insurance_details.grace_period_days,
        last_payment_date=insurance_details.last_payment_date,
        next_due_date=insurance_details.next_due_date,
        is_auto_debit=insurance_details.is_auto_debit,
        remarks=build_remarks(
            insurance_details.last_payment_date, insurance_details.next_due_date
        ),
        is_active=True,
    )

    # Add the new policy to the session; nothing is saved until the commit below.
    session.add(new_insurance)

    # Save the policy. If two requests get past the duplicate check above at the
    # same time, the database's unique constraint raises IntegrityError; undo the
    # failed save and report the same conflict (rule INS-R4).
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise InsuranceConflictException(
            f"INS-R4: Policy number '{policy_num}' already exists"
        ) from None

    # Reload the saved policy so the generated insurance id is filled in.
    session.refresh(new_insurance)

    # Hand the new policy back to the caller.
    return new_insurance


def get_required_insurance(
    session: Session, insurance_id: int, rule_id: str
) -> Insurance:
    """Return the insurance policy with the given id; raise
    InsuranceNotFoundException if it does not exist.

    The rule_id (for example "INS-R16") starts the message, so the error points
    to the rule of the action that asked for the policy (rule COM-R3)."""

    # Build a query that selects the row of the insurance table with the given id.
    query = select(Insurance).where(Insurance.insurance_id == insurance_id)

    # Run the query and get the one matching policy, or None if there is none.
    result = session.execute(query).scalar_one_or_none()

    # The policy must exist; the message starts with the rule of the caller.
    if result is None:
        raise InsuranceNotFoundException(
            f"{rule_id}: Insurance policy with ID {insurance_id} doesn't exist."
        )

    # Hand the policy back to the caller.
    return result


def get_insurance_by_id(session: Session, insurance_id: int) -> Insurance:
    """Return the insurance policy with the given id, active or inactive.

    Raises InsuranceNotFoundException when the policy does not exist
    (rule INS-R21)."""

    # Find the policy; a missing policy is reported with rule INS-R21.
    result = get_required_insurance(session, insurance_id, "INS-R21")

    # Hand the policy back to the caller.
    return result


def get_all_insurances(
    session: Session, include_inactive: bool = False
) -> list[Insurance]:
    """Return the insurance policies, ordered by next due date.

    Only active policies are returned unless include_inactive is true. The
    earliest next due date comes first and policies with no next due date come
    last (rule INS-R20)."""

    # Read the policies ordered by next due date, earliest first, with policies
    # that have no next due date last (rule INS-R20).
    query = select(Insurance).order_by(Insurance.next_due_date.asc().nulls_last())

    # Only active policies are listed unless the caller asks for the inactive ones
    # too (rule INS-R20).
    if not include_inactive:
        query = query.where(Insurance.is_active.is_(True))

    # Run the query and return every policy found.
    result = list(session.execute(query).scalars().all())

    # Hand the list back to the caller.
    return result


def add_months(start_date: date, months: int) -> date:
    """Return the date that is the given number of months after start_date.

    When the target month is shorter than the day of start_date, the last day
    of that month is used (29-Feb-2028 plus 12 months is 28-Feb-2029)."""

    # Count the months from the start of the year of start_date, then add the
    # months to move (a month number from 0 to 11, plus any extra years).
    total_months = start_date.month - 1 + months

    # The new year: every 12 months moves the date one year ahead.
    new_year = start_date.year + total_months // 12

    # The new month, from 1 to 12.
    new_month = total_months % 12 + 1

    # The number of days in the new month (28 to 31).
    last_day = calendar.monthrange(new_year, new_month)[1]

    # Keep the due day, but never past the last day of a shorter month.
    new_day = min(start_date.day, last_day)

    # Hand the new date back to the caller.
    return date(new_year, new_month, new_day)


def record_insurance_payment(
    session: Session, payment_details: InsurancePayment
) -> Insurance:
    """Record a premium payment, move the next due date and return the policy.

    Rules checked: the policy exists (INS-R16), it is active (INS-R18) and has
    a next due date left (INS-R16), the payment date is not in the future and
    is later than the last payment date (INS-R16). For a One-Time policy the
    user gives the new renewal date; for the other frequencies PFMS moves the
    next due date itself and the next due date becomes blank after the last
    premium (INS-R16). The remarks are rewritten (INS-R14).
    Raises InsuranceNotFoundException, InsuranceConflictException or
    InsuranceValidationException when a rule is broken."""

    # Find the policy; a missing policy is reported with rule INS-R16.
    policy = get_required_insurance(session, payment_details.insurance_id, "INS-R16")

    # An inactive policy takes no more payments (rule INS-R18).
    if not policy.is_active:
        raise InsuranceConflictException(
            f"INS-R18: Insurance policy with ID {policy.insurance_id} is inactive."
        )

    # A policy with no next due date has no premium left to pay (rule INS-R16).
    if policy.next_due_date is None:
        raise InsuranceConflictException(
            f"INS-R16: All premiums of insurance policy with ID {policy.insurance_id} are already paid."
        )

    # The payment date cannot be a future date (rule INS-R16).
    if payment_details.payment_date > date.today():
        raise InsuranceValidationException(
            "INS-R16: Payment date cannot be in the future."
        )

    # The payment date must be later than the last payment date (rule INS-R16).
    if payment_details.payment_date <= policy.last_payment_date:
        raise InsuranceValidationException(
            "INS-R16: Payment date must be later than the last payment date."
        )

    # A One-Time policy has no fixed step, so the user gives the new renewal date
    # with the payment (rule INS-R16).
    if policy.premium_frequency == PremiumFrequency.ONE_TIME:
        if payment_details.new_next_due_date is None:
            raise InsuranceValidationException(
                "INS-R16: A One-Time policy needs the new renewal date with the payment."
            )

        # The new renewal date must be later than the payment date (rule INS-R16).
        if payment_details.new_next_due_date <= payment_details.payment_date:
            raise InsuranceValidationException(
                "INS-R16: The new renewal date must be later than the payment date."
            )

        # For a One-Time policy the next due date is the renewal date from the user.
        moved_due_date = payment_details.new_next_due_date

    else:
        # For the other frequencies PFMS moves the next due date itself, so a renewal
        # date from the user is refused (rule INS-R16).
        if payment_details.new_next_due_date is not None:
            raise InsuranceValidationException(
                "INS-R16: The next due date of this policy moves automatically; do not send a new renewal date."
            )

        # Months to move the next due date for each frequency (rule INS-R16).
        months_step = {
            PremiumFrequency.MONTHLY: 1,
            PremiumFrequency.QUARTERLY: 3,
            PremiumFrequency.HALF_YEARLY: 6,
            PremiumFrequency.YEARLY: 12,
        }

        # Move from the OLD next due date, not the payment date (rule INS-R16).
        moved_due_date = add_months(
            policy.next_due_date, months_step[policy.premium_frequency]
        )

        # A moved date that is not later than the payment date means
        # the policy has probably lapsed (rule INS-R16).
        if moved_due_date <= payment_details.payment_date:
            raise InsuranceConflictException(
                "INS-R16: The next due date after this payment would not be later than the payment date; the policy may have lapsed."
            )

        # After the last premium there is no next due date left (rule INS-R16).
        if (
            policy.premium_end_date is not None
            and moved_due_date > policy.premium_end_date
        ):
            # Blank means no more premiums are due.
            moved_due_date = None

    # Save the payment date and the new next due date on the policy (rule INS-R16).
    policy.last_payment_date = payment_details.payment_date
    policy.next_due_date = moved_due_date

    # Rewrite the remarks with the new dates (rule INS-R14).
    policy.remarks = build_remarks(policy.last_payment_date, policy.next_due_date)

    # Save the payment; if the database refuses the dates, undo it (rule INS-R16).
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise InsuranceConflictException(
            "INS-R16: The payment could not be saved because the dates are not valid for this policy."
        ) from None

    session.refresh(policy)

    return policy


def update_insurance(session: Session, insurance_details: InsuranceUpdate) -> Insurance:
    """Change the premium amount, grace period or auto debit of a policy.

    Rules checked: the policy exists (INS-R17) and is active (INS-R18), at
    least one field is sent and at least one value really changes (INS-R17),
    and each new value follows its own rule: amount above 0 with at most 2
    decimals and within the maximum (INS-R5), grace period 0 to 90 (INS-R12).
    Raises InsuranceNotFoundException, InsuranceConflictException or
    InsuranceValidationException when a rule is broken."""

    # Find the policy; a missing policy is reported with rule INS-R17.
    insurance = get_required_insurance(
        session, insurance_details.insurance_id, "INS-R17"
    )

    # An inactive policy cannot be changed; it can only be reactivated (rule INS-R18).
    if not insurance.is_active:
        raise InsuranceConflictException(
            f"INS-R18: Insurance policy with ID {insurance.insurance_id} is inactive."
        )

    # At least one field must be sent (rule INS-R17).
    if (
        insurance_details.premium_amount is None
        and insurance_details.grace_period_days is None
        and insurance_details.is_auto_debit is None
    ):
        raise InsuranceConflictException(
            "INS-R17: Send at least one of premium amount, grace period or auto debit to change."
        )

    # A new premium amount must follow the amount rules (rule INS-R5).
    if insurance_details.premium_amount is not None:
        if insurance_details.premium_amount <= 0:
            raise InsuranceValidationException(
                "INS-R5: Premium amount must be greater than 0."
            )

        # The amount cannot be more than the column allows (rule INS-R5).
        if insurance_details.premium_amount > Decimal("9999999999.99"):
            raise InsuranceValidationException(
                "INS-R5: Premium amount cannot be more than 9999999999.99."
            )

        # The amount can have at most 2 decimal places (rule INS-R5).
        if (
            insurance_details.premium_amount
            != insurance_details.premium_amount.quantize(Decimal("0.01"))
        ):
            raise InsuranceValidationException(
                "INS-R5: Premium amount can have at most 2 decimal places."
            )

    # A new grace period must follow the grace period rule (rule INS-R12).
    if insurance_details.grace_period_days is not None:

        # The grace period must be from 0 to 90 days (rule INS-R12).
        if (
            insurance_details.grace_period_days < 0
            or insurance_details.grace_period_days > 90
        ):
            raise InsuranceValidationException(
                "INS-R12: Grace period must be from 0 to 90 days."
            )

    # At least one value must really change (rule INS-R17).
    if (
        (
            insurance_details.premium_amount is None
            or insurance_details.premium_amount == insurance.premium_amount
        )
        and (
            insurance_details.grace_period_days is None
            or insurance_details.grace_period_days == insurance.grace_period_days
        )
        and (
            insurance_details.is_auto_debit is None
            or insurance_details.is_auto_debit == insurance.is_auto_debit
        )
    ):
        raise InsuranceConflictException(
            "INS-R17: The values sent are the same as the stored values; nothing to change."
        )

    # Change only the fields that were sent (rule INS-R17).
    if insurance_details.premium_amount is not None:
        insurance.premium_amount = insurance_details.premium_amount

    if insurance_details.grace_period_days is not None:
        insurance.grace_period_days = insurance_details.grace_period_days

    if insurance_details.is_auto_debit is not None:
        insurance.is_auto_debit = insurance_details.is_auto_debit

    # Save the changes; if the database refuses them, undo (rule INS-R17).
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise InsuranceConflictException(
            "INS-R17: The changes could not be saved because the values are not valid for this policy."
        ) from None

    session.refresh(insurance)

    return insurance


def deactivate_insurance(
    session: Session, insurance_details: InsuranceDeactivate
) -> Insurance:
    """Deactivate a policy; an already inactive policy is refused.

    Rules checked: the policy exists (INS-R18) and is active (INS-R18).
    The policy is never deleted; it only becomes inactive (INS-R19).
    Raises InsuranceNotFoundException or InsuranceConflictException when a
    rule is broken."""

    # Find the policy; a missing policy is reported with rule INS-R18.
    insurance = get_required_insurance(
        session, insurance_details.insurance_id, "INS-R18"
    )

    # A policy that is already inactive cannot be deactivated again (rule INS-R18).
    if not insurance.is_active:
        raise InsuranceConflictException(
            f"INS-R18: Insurance policy with ID {insurance.insurance_id} is already inactive."
        )

    # Deactivate the policy; it is never deleted (rules INS-R18 and INS-R19).
    insurance.is_active = False

    # Save the change; if the database refuses it, undo (rule INS-R18).
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise InsuranceConflictException(
            "INS-R18: The policy could not be deactivated."
        ) from None

    # Reload the insurance with the latest database values.
    session.refresh(insurance)

    # Hand the deactivated insurance back to the caller.
    return insurance


def activate_insurance(
    session: Session, insurance_details: InsuranceActivate
) -> Insurance:
    """Reactivate a policy; an already active policy is refused.

    Rules checked: the policy exists (INS-R18) and is inactive (INS-R18).
    The policy is never deleted; it only becomes active again (INS-R19).
    Raises InsuranceNotFoundException or InsuranceConflictException when a
    rule is broken."""

    # Find the policy; a missing policy is reported with rule INS-R18.
    insurance = get_required_insurance(
        session, insurance_details.insurance_id, "INS-R18"
    )

    # A policy that is already active cannot be activated again (rule INS-R18).
    if insurance.is_active:
        raise InsuranceConflictException(
            f"INS-R18: Insurance policy with ID {insurance.insurance_id} is already active."
        )

    # Reactivate the policy (rule INS-R18).
    insurance.is_active = True

    # Save the change; if the database refuses it, undo (rule INS-R18).
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise InsuranceConflictException(
            "INS-R18: The policy could not be activated."
        ) from None

    # Reload the insurance with the latest database values.
    session.refresh(insurance)

    # Hand the activated insurance back to the caller.
    return insurance
