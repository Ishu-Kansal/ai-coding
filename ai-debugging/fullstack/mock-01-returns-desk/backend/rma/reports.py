from django.db.models import Count, Sum

from .models import STATUSES, ReturnRequest

# Statuses that count as open, meaning the return still needs work.
OPEN_STATUSES = ("requested", "approved", "received")


# Builds the summary: a count per status (every status is included, with 0 when empty), the open count
# (requested, approved and received combined), and the refunded total. The optional reason limits all of these
# to returns with that reason.
def build_summary(reason=None):
    returns = ReturnRequest.objects.all()
    if reason:
        returns = returns.filter(reason=reason)

    by_status = {status: 0 for status in STATUSES}
    for row in returns.values("status").annotate(n=Count("id")):
        by_status[row["status"]] = row["n"]

    refunded = returns.filter(status="refunded").aggregate(
        total=Sum("refund_total_cents")
    )["total"]
    return {
        "by_status": by_status,
        "open_count": sum(by_status[status] for status in OPEN_STATUSES),
        "refunded_total_cents": refunded or 0,
    }
