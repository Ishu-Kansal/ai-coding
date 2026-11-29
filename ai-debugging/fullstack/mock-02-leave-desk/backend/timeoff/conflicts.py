from .models import ACTIVE_STATUSES, LeaveRequest


# Business logic: looks for an existing request from this employee whose dates overlap
# start..end. Overlap means the existing start_date is on or before end and its end_date
# is on or after start, so sharing even one day, including an endpoint, counts. Only
# pending and approved requests are checked. Rejected and cancelled requests never
# conflict. Returns the first match, or None if there is no overlap.
def find_conflict(employee, start, end):
    """Return an existing request of this employee that shares a day with start..end."""
    return LeaveRequest.objects.filter(
        employee=employee,
        status__in=ACTIVE_STATUSES,
        start_date__lte=end,
        end_date__gte=start,
    ).first()
