from django.db.models import Q

from .models import ReturnRequest

# Sort order for each sort option. Newest and oldest order by id. Highest refund orders by refund total, with id
# as the tiebreaker.
ORDERINGS = {
    "newest": ("-id",),
    "oldest": ("id",),
    "refund_desc": ("-refund_total_cents", "id"),
}


# Builds the filtered queryset for the list. Excludes cancelled returns only when no status is given. Then applies
# the optional reason and text filters. The text filter is one Q expression combining three conditions with |: a
# term matching any one of customer, order number or note is enough.
def filter_returns(params):
    if params["status"]:
        returns = ReturnRequest.objects.filter(status=params["status"])
    else:
        returns = ReturnRequest.objects.exclude(status="cancelled")
    if params["reason"]:
        returns = returns.filter(reason=params["reason"])
    if params["q"]:
        term = params["q"]
        returns = returns.filter(
            Q(customer__icontains=term)
            | Q(order_number__icontains=term)
            | Q(note__icontains=term)
        )
    return returns


# Returns one page of the filtered, sorted list as (items, total, has_more). total is the count before paging.
# has_more is true when rows exist beyond this page.
def list_page(params):
    returns = filter_returns(params).order_by(*ORDERINGS[params["sort"]])
    total = returns.count()
    offset, limit = params["offset"], params["limit"]
    items = list(returns[offset:offset + limit])
    has_more = offset + len(items) < total
    return items, total, has_more
