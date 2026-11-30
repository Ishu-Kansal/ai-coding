# Ticket business operations: create, edit, change status, and comment. Each change is recorded in history.
from django.db import transaction
from django.utils import timezone

from . import sla, workflow
from .models import Comment, HistoryEvent, Ticket


# Raised when a business rule blocks an operation. Carries a client-facing message and an HTTP-style status.
# Rule conflicts use status 409.
class TicketError(Exception):
    def __init__(self, message, status):
        super().__init__(message)
        self.message = message
        self.status = status


# Appends a history entry for a change: its kind, the old and new values, and the actor who made it.
def record_event(ticket, kind, old, new, actor):
    HistoryEvent.objects.create(ticket=ticket, kind=kind, from_value=old, to_value=new, actor=actor)


# Creates a new ticket. created_at is the current time, and due_at comes from the SLA for its priority.
# The actor becomes created_by. An optional idempotency key is stored with the ticket.
def create_ticket(cleaned, actor, key=None):
    created_at = timezone.now()
    return Ticket.objects.create(
        created_by=actor,
        created_at=created_at,
        due_at=sla.due_at_for(created_at, cleaned["priority"]),
        idempotency_key=key,
        **cleaned,
    )


# Applies field changes to a ticket. Closed tickets are refused with 409.
# A priority change or an assignee change each writes a history entry. All writes happen in one transaction.
# A priority change also recalculates due_at from the ticket's original created_at.
def update_ticket(ticket, changes, actor):
    if ticket.status == "closed":
        raise TicketError("closed tickets cannot be edited", 409)
    with transaction.atomic():
        for kind in ("priority", "assignee"):
            if kind in changes:
                record_event(ticket, kind, getattr(ticket, kind), changes[kind], actor)
        for field, value in changes.items():
            setattr(ticket, field, value)
        if "priority" in changes:
            ticket.due_at = sla.due_at_for(ticket.created_at, ticket.priority)
        ticket.save()


# Moves a ticket to a new status if the workflow allows that move, otherwise refused with 409.
# Resolving requires an assignee and stamps resolved_at with the current time.
# Reopening a resolved ticket (resolved to open) clears resolved_at.
# The status change is written to history in the same transaction as the save.
def change_status(ticket, target, actor):
    if not workflow.can_move(ticket.status, target):
        raise TicketError(f"cannot move a {ticket.status} ticket to {target}", 409)
    if target == "resolved" and not ticket.assignee:
        raise TicketError("assign the ticket before resolving it", 409)
    with transaction.atomic():
        record_event(ticket, "status", ticket.status, target, actor)
        if target == "resolved":
            ticket.resolved_at = timezone.now()
        elif ticket.status == "resolved" and target == "open":
            ticket.resolved_at = None
        ticket.status = target
        ticket.save()


# Adds a comment to a ticket. Closed tickets are refused with 409.
# If a waiting ticket gets a public comment from its requester, it moves to in_progress and history records that.
# The comment and any status change are saved in one transaction. Returns the new comment.
def add_comment(ticket, author, body, internal):
    if ticket.status == "closed":
        raise TicketError("closed tickets cannot be commented on", 409)
    with transaction.atomic():
        comment = Comment.objects.create(ticket=ticket, author=author, body=body, internal=internal)
        if ticket.status == "waiting" and not internal and author == ticket.requester:
            record_event(ticket, "status", "waiting", "in_progress", author)
            ticket.status = "in_progress"
            ticket.save()
    return comment
