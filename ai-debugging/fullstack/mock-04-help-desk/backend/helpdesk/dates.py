# Date helpers that convert calendar dates into UTC datetime boundaries for filtering and reporting.
from datetime import datetime, time, timedelta, timezone


# Returns midnight UTC at the start of the given calendar day as a timezone-aware datetime.
def day_start(day):
    return datetime.combine(day, time.min, tzinfo=timezone.utc)


# Converts a pair of calendar dates into a UTC datetime range [low, high).
# low is the start of first_day; high is the start of the day after last_day, so last_day is fully inside the range.
# Either end is None when its date is missing, which leaves that side of the range open.
def day_bounds(first_day, last_day):
    """Half-open datetime range [low, high) covering whole UTC days, both days included; either end may be None."""
    low = day_start(first_day) if first_day else None
    high = day_start(last_day + timedelta(days=1)) if last_day else None
    return low, high
