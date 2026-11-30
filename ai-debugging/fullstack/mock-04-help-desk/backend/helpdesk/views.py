# HTTP layer: maps each request to a ticket operation and returns JSON. Validation and business errors
# become JSON error responses.
import json

from django.http import JsonResponse
from django.views.decorators.http import require_http_methods

from . import queries, reports, serializers, tickets, validators
from .models import Ticket


# Identifies who is acting from the X-Agent header. Defaults to "system" when the header is absent.
def get_actor(request):
    return request.headers.get("X-Agent", "system")


# Reads the request body as a JSON object. An empty body is treated as {}.
# Malformed JSON or a non-object body is rejected with a validation error.
def parse_body(request):
    try:
        data = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        raise validators.ValidationFailed("request body must be valid JSON")
    if not isinstance(data, dict):
        raise validators.ValidationFailed("request body must be a JSON object")
    return data


# Builds a JSON error response with the given message. Status defaults to 400.
def error(message, status=400):
    return JsonResponse({"error": message}, status=status)


# Looks up a ticket by id. Returns None when no ticket matches.
def find_ticket(ticket_id):
    return Ticket.objects.filter(pk=ticket_id).first()


# GET lists tickets. POST creates a ticket (201). If X-Idempotency-Key matches an existing ticket,
# that ticket is returned as-is (200) instead of creating a duplicate.
@require_http_methods(["GET", "POST"])
def ticket_collection(request):
    if request.method == "GET":
        return list_tickets(request)

    try:
        cleaned = validators.clean_new_ticket(parse_body(request))
    except validators.ValidationFailed as exc:
        return error(exc.message)

    key = (request.headers.get("Idempotency-Key") or "").strip() or None
    if key:
        existing = Ticket.objects.filter(idempotency_key=key).first()
        if existing:
            return JsonResponse(serializers.ticket_to_dict(existing))

    ticket = tickets.create_ticket(cleaned, get_actor(request), key)
    return JsonResponse(serializers.ticket_to_dict(ticket), status=201)


# Returns one page of tickets with the total count, current page, per-page size, page count and results.
def list_tickets(request):
    try:
        params = validators.parse_list_params(request.GET)
    except validators.ValidationFailed as exc:
        return error(exc.message)

    items, total, pages = queries.list_page(params)
    return JsonResponse(
        {
            "total": total,
            "page": params["page"],
            "per_page": params["per_page"],
            "pages": pages,
            "results": [serializers.ticket_to_dict(ticket) for ticket in items],
        }
    )


# GET returns one ticket with its comments and history. PATCH applies validated edits and returns the ticket.
# Returns 404 when the ticket does not exist.
@require_http_methods(["GET", "PATCH"])
def ticket_item(request, ticket_id):
    ticket = find_ticket(ticket_id)
    if ticket is None:
        return error("ticket not found", 404)
    if request.method == "GET":
        return JsonResponse(serializers.ticket_detail_to_dict(ticket))

    try:
        changes = validators.clean_ticket_update(parse_body(request), ticket)
        tickets.update_ticket(ticket, changes, get_actor(request))
    except validators.ValidationFailed as exc:
        return error(exc.message)
    except tickets.TicketError as exc:
        return error(exc.message, exc.status)
    return JsonResponse(serializers.ticket_to_dict(ticket))


# Changes a ticket's status using the requested target from the body. Returns the updated ticket.
# Returns 404 when the ticket does not exist.
@require_http_methods(["POST"])
def change_status(request, ticket_id):
    ticket = find_ticket(ticket_id)
    if ticket is None:
        return error("ticket not found", 404)
    try:
        target = validators.parse_status(parse_body(request))
        tickets.change_status(ticket, target, get_actor(request))
    except validators.ValidationFailed as exc:
        return error(exc.message)
    except tickets.TicketError as exc:
        return error(exc.message, exc.status)
    return JsonResponse(serializers.ticket_to_dict(ticket))


# Adds a comment to a ticket from the request body and returns it (201).
# Returns 404 when the ticket does not exist.
@require_http_methods(["POST"])
def add_comment(request, ticket_id):
    ticket = find_ticket(ticket_id)
    if ticket is None:
        return error("ticket not found", 404)
    try:
        body, internal = validators.parse_comment(parse_body(request))
        comment = tickets.add_comment(ticket, get_actor(request), body, internal)
    except validators.ValidationFailed as exc:
        return error(exc.message)
    except tickets.TicketError as exc:
        return error(exc.message, exc.status)
    return JsonResponse(serializers.comment_to_dict(comment), status=201)


# Returns the per-priority SLA report for the "from" and "to" dates in the query string.
@require_http_methods(["GET"])
def report(request):
    try:
        start, end = validators.parse_range(request.GET)
    except validators.ValidationFailed as exc:
        return error(exc.message)
    return JsonResponse(
        {"from": start.isoformat(), "to": end.isoformat(), "priorities": reports.sla_report(start, end)}
    )
