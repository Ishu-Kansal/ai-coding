from datetime import timedelta


# Business logic: counts Monday-to-Friday days from start to end, both included.
# A range where start and end are the same weekday gives 1. Weekends are skipped.
# Public holidays are not excluded.
def count_weekdays(start, end):
    """Number of Monday-to-Friday days from start to end."""
    total = 0
    day = start
    while day <= end:
        if day.weekday() < 5:
            total += 1
        day += timedelta(days=1)
    return total
