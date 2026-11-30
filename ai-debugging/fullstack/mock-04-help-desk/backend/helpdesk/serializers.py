# Converts ticket, comment and history data into plain dicts for JSON responses. Timestamps become ISO-8601 strings.
# Internal helper: formats a datetime as an ISO string, or returns None when it is unset.
def _stamp(value):
    return value.isoformat() if value else None


# Public shape of a ticket: core fields plus due, resolved, created and updated timestamps.
def ticket_to_dict(ticket):
    return {
        "id": ticket.id,
        "title": ticket.title,
        "description": ticket.description,
        "requester": ticket.requester,
        "priority": ticket.priority,
        "status": ticket.status,
        "assignee": ticket.assignee,
        "due_at": _stamp(ticket.due_at),
        "resolved_at": _stamp(ticket.resolved_at),
        "created_by": ticket.created_by,
        "created_at": _stamp(ticket.created_at),
        "updated_at": _stamp(ticket.updated_at),
    }


# Public shape of a comment: author, body, internal flag and creation time.
def comment_to_dict(comment):
    return {
        "id": comment.id,
        "author": comment.author,
        "body": comment.body,
        "internal": comment.internal,
        "created_at": _stamp(comment.created_at),
    }


# Public shape of a history entry: what kind of change, old and new values, actor, and when it happened.
def event_to_dict(event):
    return {
        "id": event.id,
        "kind": event.kind,
        "from_value": event.from_value,
        "to_value": event.to_value,
        "actor": event.actor,
        "created_at": _stamp(event.created_at),
    }


# Detail view of a ticket: the ticket fields plus its comments (oldest first) and its history (newest first).
def ticket_detail_to_dict(ticket):
    data = ticket_to_dict(ticket)
    data["comments"] = [
        comment_to_dict(comment) for comment in ticket.comments.order_by("created_at", "id")
    ]
    data["history"] = [event_to_dict(event) for event in ticket.history.order_by("created_at", "-id")]
    return data
