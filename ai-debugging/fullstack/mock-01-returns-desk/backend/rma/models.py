from django.db import models

# All statuses a return can hold. Used by the status filter and to validate transition targets.
STATUSES = ["requested", "approved", "received", "refunded", "rejected", "cancelled"]
# Allowed reasons for a return. Used to validate the reason on create and the reason filter.
REASONS = ["damaged", "wrong_item", "not_needed", "other"]


# A customer's return request for one order. Holds the status, the stored refund total in cents,
# who created it, and who decided it (set by approve/reject transitions).
class ReturnRequest(models.Model):
    customer = models.CharField(max_length=120)
    order_number = models.CharField(max_length=40)
    # Defaults to not_needed when the create request does not send a reason.
    reason = models.CharField(max_length=20, default="other")
    note = models.TextField(blank=True, default="")
    # New returns start as "requested".
    status = models.CharField(max_length=20, default="requested")
    # Refund amount in cents. Recalculated from the items whenever an item is added.
    refund_total_cents = models.PositiveIntegerField(default=0)
    # Agent name from the X-Agent header on create. Defaults to "system" if absent.
    created_by = models.CharField(max_length=60, default="system")
    # Agent who approved or rejected the return. Empty until a decision is made.
    decided_by = models.CharField(max_length=60, blank=True, default="")
    # Time of the approve or reject decision. Null until then.
    decided_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


# One product line on a return: SKU, quantity, and unit price in cents.
class ReturnItem(models.Model):
    ret = models.ForeignKey(ReturnRequest, on_delete=models.CASCADE, related_name="items")
    sku = models.CharField(max_length=40)
    quantity = models.PositiveSmallIntegerField()
    unit_price_cents = models.PositiveIntegerField()


# Audit log entry written on every status change: from, to, and the agent who made the change.
# Ordered by id, so entries come back in the order they happened.
class StatusEvent(models.Model):
    ret = models.ForeignKey(ReturnRequest, on_delete=models.CASCADE, related_name="history")
    from_status = models.CharField(max_length=20)
    to_status = models.CharField(max_length=20)
    actor = models.CharField(max_length=60)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]
