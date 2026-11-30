# Status workflow: the statuses a ticket may move to from each current status. Closed tickets cannot move.
TRANSITIONS = {
    "open": {"in_progress", "resolved"},
    "in_progress": {"open", "waiting", "resolved"},
    "waiting": {"in_progress", "resolved"},
    "resolved": {"open", "closed"},
    "closed": set(),
}


# True when the target status is one of the allowed next statuses for the current status.
def can_move(current, target):
    return target in TRANSITIONS.get(current, set())
