# Ticket search and paging: builds filtered, sorted, paginated ticket lists from validated query parameters.
from django.db.models import Case, IntegerField, Q, Value, When
from django.utils import timezone

from . import dates
from .models import DONE_STATUSES, PRIORITIES, Ticket

# Numeric rank for each priority, used to sort by urgency. Urgent gets 0 and low gets 3,
# so ascending order puts the most urgent tickets first.
PRIORITY_RANK = Case(
    *[When(priority=name, then=Value(rank)) for rank, name in enumerate(reversed(PRIORITIES))],
    output_field=IntegerField(),
)

# Sort options: "newest" = most recently created first, "due" = soonest due first,
# "priority" = most urgent first, then soonest due. id is the final tie-breaker in every case.
SORTS = {
    "newest": ("-created_at", "id"),
    "due": ("due_at", "id"),
    "priority": ("rank", "due_at", "id"),
}


# Applies each optional search filter that is present and returns the matching tickets.
# Status and priority are exact matches. assignee "none" means unassigned. Text search is a
# case-insensitive match on title or description. Created dates use dates.day_bounds.
# overdue means past due and not yet resolved or closed.
def filter_tickets(params):
    tickets = Ticket.objects.all()
    if params["statuses"]:
        tickets = tickets.filter(status__in=params["statuses"])
    if params["priority"]:
        tickets = tickets.filter(priority=params["priority"])
    if params["assignee"] == "none":
        tickets = tickets.filter(assignee="")
    elif params["assignee"]:
        tickets = tickets.filter(assignee=params["assignee"])
    if params["requester"]:
        tickets = tickets.filter(requester=params["requester"])
    if params["q"]:
        tickets = tickets.filter(
            Q(title__icontains=params["q"]) | Q(description__icontains=params["q"])
        )
    low, high = dates.day_bounds(params["created_from"], params["created_to"])
    if low:
        tickets = tickets.filter(created_at__gte=low)
    if high:
        tickets = tickets.filter(created_at__lt=high)
    if params["overdue"]:
        tickets = tickets.filter(due_at__lt=timezone.now()).exclude(status__in=DONE_STATUSES)
    return tickets


# Returns one page of filtered and sorted tickets, plus the total match count and the total page count.
# The page count rounds up, and the page number selects the slice of per_page items to return.
def list_page(params):
    tickets = filter_tickets(params).annotate(rank=PRIORITY_RANK).order_by(*SORTS[params["sort"]])
    total = tickets.count()
    pages = (total + params["per_page"] - 1) // params["per_page"]
    start = (params["page"] - 1) * params["per_page"]
    return list(tickets[start : start + params["per_page"]]), total, pages
