from django.db import transaction
from django.utils import timezone

from . import workflow
from .conflicts import is_live


# Business: the counter sends the session for approval.
# Requires the actor to be the counter, the status move to be allowed, and at least one count line to exist.
# Then records status "submitted" and the submission time.
def submit(session, actor):
    workflow.require_counter(session, actor)
    workflow.move(session, "submitted")
    if not session.lines.exists():
        raise workflow.WorkflowError("nothing has been counted yet", 409)
    session.status = "submitted"
    session.submitted_at = timezone.now()
    session.save(update_fields=["status", "submitted_at"])


# Business: a reviewer approves a submitted session. Blocks the counter from approving their own count.
# In one database transaction, sets each product's on_hand to the line's counted quantity,
# then marks the session approved with the approver and the time.
def approve(session, actor):
    workflow.forbid_counter(session, actor)
    workflow.move(session, "approved")
    with transaction.atomic():
        for line in session.lines.select_related("product"):
            product = line.product
            product.on_hand = line.counted
            product.save(update_fields=["on_hand"])
        session.status = "approved"
        session.approved_by = actor
        session.approved_at = timezone.now()
        session.save(update_fields=["status", "approved_by", "approved_at"])


# Business: cancels a session that is still in progress (open or submitted). Approved or already voided sessions are rejected with 409. Stock levels are left unchanged.
def void(session):
    if not is_live(session):
        raise workflow.WorkflowError(f"a {session.status} session cannot be voided", 409)
    workflow.move(session, "voided")
    session.status = "voided"
    session.save(update_fields=["status"])
