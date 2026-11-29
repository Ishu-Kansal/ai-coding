"""Who may act on a count session and which status moves are allowed."""

# Allowed status moves. An open session can go to submitted or voided; a submitted session can go to approved or voided. Approved and voided have no moves.
TRANSITIONS = {
    "open": {"submitted", "voided"},
    "submitted": {"approved", "voided"},
}


# Raised when a workflow rule is broken; carries the client message and the HTTP status (403 for a wrong person, 409 for a wrong session state).
class WorkflowError(Exception):
    def __init__(self, message, status):
        super().__init__(message)
        self.message = message
        self.status = status


# Business: true when the acting user is the counter for this session. The comparison is made against the session's assigned_to field.
def is_assigned(session, actor):
    return actor == session.assigned_to


# Business: only the session's counter may record counts or submit. Raises 403 for anyone else.
def require_counter(session, actor):
    if not is_assigned(session, actor):
        raise WorkflowError("only the assigned counter can do this", 403)


# Business: separation of duties. The counter may not approve their own count, so this raises 403 when the actor is the counter.
def forbid_counter(session, actor):
    if is_assigned(session, actor):
        raise WorkflowError("the counter cannot approve their own count", 403)


# Business: counts can only be recorded while the session is open. Raises 409 otherwise.
def require_open(session):
    if session.status != "open":
        raise WorkflowError("the session is not open", 409)


# Purpose: checks that the session's current status may change to target, according to TRANSITIONS.
# Raises 409 when the move is not allowed. It does not change the session; the caller sets the new status.
def move(session, target):
    if target not in TRANSITIONS.get(session.status, set()):
        raise WorkflowError(f"cannot move a {session.status} session to {target}", 409)
