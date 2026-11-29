from .models import LIVE_STATUSES, CountSession


# Business: looks for an open or submitted session already scheduled at the same location (ignoring case). Used to stop a second session being scheduled there. Returns the session or None.
def find_conflict(location):
    """A location can only have one session in progress at a time."""
    return CountSession.objects.filter(location__iexact=location, status__in=LIVE_STATUSES).first()


# Business: true when the session is still in progress (open or submitted), meaning it can still be voided.
def is_live(session):
    return session.status in LIVE_STATUSES
