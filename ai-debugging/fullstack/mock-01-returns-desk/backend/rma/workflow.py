from django.utils import timezone

from .models import StatusEvent

# The state machine for returns. Each key is a current status, and its set lists the statuses it may move to.
# Refunded, rejected and cancelled have empty sets, so they are final.
ALLOWED_TRANSITIONS = {
    "requested": {"approved", "rejected", "cancelled"},
    "approved": {"received", "cancelled"},
    "received": {"refunded"},
    "refunded": set(),
    "rejected": set(),
    "cancelled": set(),
}

# Transitions that count as a decision. Moving to one of these records decided_at and decided_by.
DECISION_STATUSES = ("approved", "rejected")


# Raised when a status change is not allowed. Carries a message that the view returns to the client.
class TransitionError(Exception):
    def __init__(self, message):
        super().__init__(message)
        self.message = message


# Moves a return to the target status. Rules: the move must be in ALLOWED_TRANSITIONS, and approval requires at
# least one item. On a decision, sets decided_at and decided_by to the actor. Saves the return and writes a
# StatusEvent recording the change.
def apply_transition(ret, target, actor):
    current = ret.status
    if target not in ALLOWED_TRANSITIONS[current]:
        raise TransitionError(f"cannot move from {current} to {target}")
    if target == "approved" and not ret.items.exists():
        raise TransitionError("a return needs at least one item before it can be approved")

    ret.status = target
    if target in DECISION_STATUSES:
        ret.decided_at = timezone.now()
        ret.decided_by = actor
    ret.save()
    StatusEvent.objects.create(ret=ret, from_status=current, to_status=target, actor=actor)
    return ret
