from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

import pytest

from fmql import dates
from fmql.dates import is_sentinel, now, resolve_sentinel, today


def test_today_is_date():
    assert isinstance(today(), date)


def test_now_is_datetime_like():
    n = now()
    assert n.year >= 2026 or n.year > 1970


def test_is_sentinel_accepts():
    assert is_sentinel("today")
    assert is_sentinel("today-7d")
    assert is_sentinel("now+1h")
    assert not is_sentinel("foo")


# The frozen clock: 01:30 local time, five hours ahead of UTC, so the local
# date (14 March) is a day ahead of the UTC date (13 March).
_FROZEN_NOW = datetime(2026, 3, 14, 1, 30, 15, tzinfo=timezone(timedelta(hours=5)))


@pytest.fixture
def frozen_clock(monkeypatch):
    """Freeze the two functions through which `resolve_sentinel` reads the clock."""
    monkeypatch.setattr(dates, "now", lambda: _FROZEN_NOW)
    monkeypatch.setattr(dates, "today", lambda: _FROZEN_NOW.date())


def test_resolve_plain_today(frozen_clock):
    assert resolve_sentinel("today") == date(2026, 3, 14)


def test_resolve_yesterday_tomorrow(frozen_clock):
    assert resolve_sentinel("yesterday") == date(2026, 3, 13)
    assert resolve_sentinel("tomorrow") == date(2026, 3, 15)


def test_resolve_offset_days(frozen_clock):
    assert resolve_sentinel("today-7d") == date(2026, 3, 7)
    assert resolve_sentinel("today+3d") == date(2026, 3, 17)


def test_resolve_offset_weeks(frozen_clock):
    assert resolve_sentinel("today-2w") == date(2026, 2, 28)


@pytest.mark.parametrize(
    "sentinel, delta",
    [
        ("now+30s", timedelta(seconds=30)),
        ("now-5m", -timedelta(minutes=5)),
        ("now+2h", timedelta(hours=2)),
        ("now-1d", -timedelta(days=1)),
    ],
)
def test_resolve_now_offsets(frozen_clock, sentinel, delta):
    resolved = resolve_sentinel(sentinel)
    assert resolved == _FROZEN_NOW + delta
    assert resolved.utcoffset() == _FROZEN_NOW.utcoffset()


def test_resolve_today_plus_hours_counts_from_midnight_utc_of_local_date(frozen_clock):
    # Pinned as it is, though it may be a bug: the hours count from midnight
    # UTC of the local date (14 March), not from local midnight. Here that is
    # 01:00 UTC on 14 March, while one hour after local midnight would be
    # 20:00 UTC on 13 March.
    resolved = resolve_sentinel("today+1h")
    assert resolved == datetime(2026, 3, 14, 1, 0, tzinfo=timezone.utc)
    assert resolved.tzinfo == timezone.utc
