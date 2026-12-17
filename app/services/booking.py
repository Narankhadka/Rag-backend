from datetime import datetime
from zoneinfo import ZoneInfo

from email_validator import EmailNotValidError, validate_email
from pydantic import BaseModel
from sqlalchemy.dialects.postgresql import insert

from app.database import session_factory
from app.models import Interview

NEPAL = ZoneInfo("Asia/Kathmandu")


class Draft(BaseModel):
    full_name: str = ""
    email: str = ""
    date: str = ""
    time: str = ""
    awaiting_confirmation: bool = False


async def book(draft: Draft, confirm: bool) -> tuple[str, bool]:
    missing = [
        field
        for field in ("full_name", "email", "date", "time")
        if not getattr(draft, field)
    ]

    if missing:
        return "Please provide " + ", ".join(missing) + " (Nepal time).", False

    name = " ".join(draft.full_name.split())

    if not 2 <= len(name) <= 120 or not any(c.isalpha() for c in name):
        return "Please correct your full name.", False

    try:
        email = validate_email(
            draft.email,
            check_deliverability=False,
        ).normalized
    except EmailNotValidError:
        return "Please correct your email address.", False

    try:
        slot = datetime.strptime(
            f"{draft.date} {draft.time}",
            "%Y-%m-%d %H:%M",
        )
        slot = slot.replace(tzinfo=NEPAL)
    except ValueError:
        return "Use a valid date and time (YYYY-MM-DD HH:MM).", False

    if slot <= datetime.now(NEPAL):
        return "Choose a future date and time in Nepal.", False

    when = f"{slot:%Y-%m-%d %H:%M} NPT"

    if not (confirm and draft.awaiting_confirmation):
        draft.awaiting_confirmation = True
        return (
            f"{name}, {email}, {when}. "
            "Reply CONFIRM, CANCEL or send corrections.",
            False,
        )

    statement = (
        insert(Interview)
        .values(
            full_name=name,
            email=email,
            starts_at=slot,
        )
        .on_conflict_do_nothing(
            index_elements=[Interview.starts_at]
        )
        .returning(Interview.id)
    )

    async with session_factory.begin() as session:
        booking_id = await session.scalar(statement)

    if booking_id is None:
        draft.time = ""
        draft.awaiting_confirmation = False
        return "That slot is taken. Please choose another time.", False

    return (
        f"Interview booked for {when}. Reference {booking_id}.",
        True,
    )
