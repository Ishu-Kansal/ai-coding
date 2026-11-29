from django.db import models

# Lifecycle states of a count session: open (counting) -> submitted (awaiting approval) -> approved, or voided at any point before approval.
# LIVE_STATUSES are the states treated as "in progress" (open or submitted).
SESSION_STATUSES = ["open", "submitted", "approved", "voided"]
LIVE_STATUSES = ("open", "submitted")


# A stock item. sku is its unique code; on_hand is the quantity the system believes is in stock; unit_cost_cents (integer cents) values any shortage.
class Product(models.Model):
    sku = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=120)
    on_hand = models.IntegerField(default=0)
    unit_cost_cents = models.IntegerField(default=0)


# A cycle count for one storage location on a scheduled date.
# assigned_to is the counter who records quantities; created_by is who scheduled it.
# approved_by/approved_at and submitted_at are filled in as the session moves through its workflow.
class CountSession(models.Model):
    location = models.CharField(max_length=80)
    scheduled_for = models.DateField()
    assigned_to = models.CharField(max_length=60)
    status = models.CharField(max_length=20, default="open")
    note = models.TextField(blank=True, default="")
    created_by = models.CharField(max_length=60, default="system")
    submitted_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.CharField(max_length=60, blank=True, default="")
    approved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


# One product's count within a session.
# expected is the product's on_hand when it was first counted; counted is the quantity found; variance is counted minus expected.
# The unique_together constraint allows at most one line per product per session.
class CountLine(models.Model):
    session = models.ForeignKey(CountSession, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="count_lines")
    expected = models.IntegerField()
    counted = models.IntegerField()
    variance = models.IntegerField()
    counted_by = models.CharField(max_length=60, default="system")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [("session", "product")]
