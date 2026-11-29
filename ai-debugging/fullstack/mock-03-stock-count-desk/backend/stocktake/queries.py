from django.db.models import Q
from django.db.models.functions import Lower

from .models import CountSession

# Maps each allowed sort option to its database ordering. Ties are broken by id.
SORTS = {
    "scheduled": ("scheduled_for", "id"),
    "scheduled_desc": ("-scheduled_for", "id"),
    "location": (Lower("location"), "id"),
}


# Business: narrows the session list by the requested filters. With no status filter, voided sessions are excluded.
# Location is an exact match ignoring case; assigned_to is an exact match.
# scheduled_from/scheduled_to bound scheduled_for; q is a case-insensitive text match on location or note.
def filter_sessions(params):
    sessions = CountSession.objects.all()
    if params["status"]:
        sessions = sessions.filter(status=params["status"])
    else:
        sessions = sessions.exclude(status="voided")
    if params["location"]:
        sessions = sessions.filter(location__iexact=params["location"])
    if params["assigned_to"]:
        sessions = sessions.filter(assigned_to=params["assigned_to"])
    if params["scheduled_from"]:
        sessions = sessions.filter(scheduled_for__gte=params["scheduled_from"])
    if params["scheduled_to"]:
        sessions = sessions.filter(scheduled_for__lte=params["scheduled_to"])
    if params["q"]:
        sessions = sessions.filter(
            Q(location__icontains=params["q"]) | Q(note__icontains=params["q"])
        )
    return sessions


# Purpose: applies the filters and sort, then returns the requested page of sessions, the total number of matches, and the page count (rounded up).
def list_page(params):
    sessions = filter_sessions(params).order_by(*SORTS[params["sort"]])
    total = sessions.count()
    pages = (total + params["per_page"] - 1) // params["per_page"]
    start = (params["page"] - 1) * params["per_page"]
    return list(sessions[start : start + params["per_page"]]), total, pages
