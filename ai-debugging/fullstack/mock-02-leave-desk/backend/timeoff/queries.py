import math

from django.db.models import Count, Q, Sum

from .models import LeaveRequest


# Business logic: builds the filtered, ordered list of requests.
# employee_id, status, leave_type, and department each narrow the set when they are set, and
# all of them combine with AND. Results are ordered by start_date, then id.
def filter_requests(params):
    filters = {}
    if params["employee_id"] is not None:
        filters["employee_id"] = params["employee_id"]
    if params["status"]:
        filters["status"] = params["status"]
    if params["leave_type"]:
        filters["leave_type"] = params["leave_type"]
    if params["department"]:
        filters["employee__department"] = params["department"]
    return (
        LeaveRequest.objects.select_related("employee")
        .filter(**filters)
        .order_by("start_date", "id")
    )


# Business logic: returns one page of the filtered requests along with paging metadata.
# total is the full count of matching requests. pages is total divided by per_page, rounded
# up. The offset is (page - 1) * per_page, and the page's items are returned as a list.
# The result is (items, total, pages).
def list_page(params):
    leaves = filter_requests(params)
    total = leaves.count()
    pages = math.ceil(total / params["per_page"])
    offset = (params["page"] - 1) * params["per_page"]
    items = list(leaves[offset:offset + params["per_page"]])
    return items, total, pages


# Business logic: returns approved requests that cover the given date, meaning
# start_date <= day <= end_date. Pending, rejected and cancelled requests are excluded.
# Results are sorted by employee name, then id.
def who_is_out(day):
    return (
        LeaveRequest.objects.filter(
            status="approved", start_date__lte=day, end_date__gte=day
        )
        .select_related("employee")
        .order_by("employee__name", "id")
    )


# Business logic: builds the per-department summary for requests whose start_date falls in
# the given year. Requests are grouped by department, and for each group:
#   - approved_days: the sum of days on approved requests, or 0 if there are none.
#   - people_out: the number of different employees with at least one approved request.
#   - requests: counts of pending, approved, rejected, and cancelled requests.
# Groups are sorted by department name.
def department_summary(year):
    rows = (
        LeaveRequest.objects.filter(start_date__year=year)
        .values("employee__department")
        .annotate(
            approved_days=Sum("days", filter=Q(status="approved")),
            people_out=Count("employee", distinct=True, filter=Q(status="approved")),
            pending=Count("id", filter=Q(status="pending")),
            approved=Count("id", filter=Q(status="approved")),
            rejected=Count("id", filter=Q(status="rejected")),
            cancelled=Count("id", filter=Q(status="cancelled")),
        )
        .order_by("employee__department")
    )
    return [
        {
            "department": row["employee__department"],
            "approved_days": row["approved_days"] or 0,
            "people_out": row["people_out"],
            "requests": {
                "pending": row["pending"],
                "approved": row["approved"],
                "rejected": row["rejected"],
                "cancelled": row["cancelled"],
            },
        }
        for row in rows
    ]
