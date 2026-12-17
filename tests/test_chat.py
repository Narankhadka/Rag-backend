from unittest.mock import AsyncMock, patch

import pytest

from app.services.booking import Draft, book
from app.services.chat import State, respond


@pytest.mark.anyio
async def test_confirm_is_required() -> None:
    draft = Draft(
        full_name="Mina Rai",
        email="mina@example.com",
        date="2099-04-01",
        time="14:00",
    )

    with patch("app.services.booking.session_factory") as factory:
        text, saved = await book(draft, False)

        assert "CONFIRM" in text
        assert not saved
        factory.begin.assert_not_called()


@pytest.mark.anyio
@pytest.mark.parametrize(
    "field,value",
    [
        ("email", "bad"),
        ("date", "2000-01-01"),
        ("date", "2099-02-30"),
        ("time", "25:00"),
        ("full_name", ""),
    ],
)
async def test_invalid_booking(field: str, value: str) -> None:
    draft = Draft(
        full_name="Mina Rai",
        email="mina@example.com",
        date="2099-04-01",
        time="14:00",
        awaiting_confirmation=True,
    )

    setattr(draft, field, value)

    with patch("app.services.booking.session_factory") as factory:
        _, saved = await book(draft, True)

        assert not saved
        factory.begin.assert_not_called()


@pytest.mark.anyio
async def test_cancel_discards_draft() -> None:
    state = State(draft=Draft(full_name="Mina Rai"))

    await respond(AsyncMock(), state, "CANCEL")

    assert state.draft is None
