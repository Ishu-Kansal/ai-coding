import json

from django.http import JsonResponse
from django.views.decorators.http import require_http_methods

from . import approval, conflicts, counts, queries, reports, serializers, validators, workflow
from .models import CountSession, Product


# Business: the acting staff member is named in the X-Staff header; defaults to "system" when the header is missing.
def get_actor(request):
    return request.headers.get("X-Staff", "system")


# Purpose: parses the JSON request body into a dict; raises ValidationFailed for invalid JSON or a body that is not a JSON object.
def parse_body(request):
    try:
        data = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        raise validators.ValidationFailed("request body must be valid JSON")
    if not isinstance(data, dict):
        raise validators.ValidationFailed("request body must be a JSON object")
    return data


# Purpose: builds the standard {"error": message} JSON response with the given HTTP status (default 400).
def error(message, status=400):
    return JsonResponse({"error": message}, status=status)


# Purpose: looks up a CountSession by its id; returns None when no such session exists.
def find_session(session_id):
    return CountSession.objects.filter(pk=session_id).first()


# Endpoint /api/sessions/. GET lists sessions. POST schedules a new open count session for a location.
# The input is validated first, and a location that already has an open or submitted session is rejected (409).
# The assigned counter defaults to the acting user.
@require_http_methods(["GET", "POST"])
def session_collection(request):
    if request.method == "GET":
        return list_sessions(request)

    try:
        cleaned = validators.clean_new_session(parse_body(request))
    except validators.ValidationFailed as exc:
        return error(exc.message)

    if conflicts.find_conflict(cleaned["location"]):
        return error("this location already has a session in progress", 409)

    actor = get_actor(request)
    assigned_to = cleaned.pop("assigned_to") or actor
    session = CountSession.objects.create(assigned_to=assigned_to, created_by=actor, **cleaned)
    return JsonResponse(serializers.session_to_dict(session), status=201)


# Endpoint GET /api/sessions/. Validates the filter, sort and paging query parameters, then returns one page of matching sessions with the total match count and page count.
def list_sessions(request):
    try:
        params = validators.parse_list_params(request.GET)
        # print('params', params)
    except validators.ValidationFailed as exc:
        return error(exc.message)

    items, total, pages = queries.list_page(params)
    return JsonResponse(
        {
            "total": total,
            "page": params["page"],
            "per_page": params["per_page"],
            "pages": pages,
            "results": [serializers.session_to_dict(session) for session in items],
        }
    )


# Endpoint GET /api/sessions/<id>/. Returns the session together with its count lines (sorted by sku), or 404 when the session does not exist.
@require_http_methods(["GET"])
def session_detail(request, session_id):
    session = find_session(session_id)
    if session is None:
        return error("session not found", 404)
    return JsonResponse(serializers.session_detail_to_dict(session))


# Endpoint POST /api/sessions/<id>/lines/. Records a counter's quantity for one product in the session.
# Only the session's counter may do this, and only while the session is open.
# Returns 201 when a new line is created for the product and 200 when an existing line is recounted.
@require_http_methods(["POST"])
def record_line(request, session_id):
    session = find_session(session_id)
    if session is None:
        return error("session not found", 404)

    try:
        sku, counted = validators.parse_count(parse_body(request))
    except validators.ValidationFailed as exc:
        return error(exc.message)

    product = Product.objects.filter(sku=sku).first()
    if product is None:
        return error("product not found", 404)

    actor = get_actor(request)
    try:
        workflow.require_counter(session, actor)
        workflow.require_open(session)
    except workflow.WorkflowError as exc:
        return error(exc.message, exc.status)

    line, created = counts.record_count(session, product, counted, actor)
    return JsonResponse(serializers.line_to_dict(line), status=201 if created else 200)


# Endpoint POST /api/sessions/<id>/submit/. The counter sends a finished count to review. Delegates the rule checks and the status change to approval.submit.
@require_http_methods(["POST"])
def submit(request, session_id):
    session = find_session(session_id)
    if session is None:
        return error("session not found", 404)
    try:
        approval.submit(session, get_actor(request))
    except workflow.WorkflowError as exc:
        return error(exc.message, exc.status)
    return JsonResponse(serializers.session_to_dict(session))


# Endpoint POST /api/sessions/<id>/approve/. A reviewer other than the counter approves a submitted session,
# which applies the counted results to stock. Delegates the rule checks and the stock update to approval.approve.
@require_http_methods(["POST"])
def approve(request, session_id):
    session = find_session(session_id)
    if session is None:
        return error("session not found", 404)
    try:
        approval.approve(session, get_actor(request))
    except workflow.WorkflowError as exc:
        return error(exc.message, exc.status)
    return JsonResponse(serializers.session_to_dict(session))


# Endpoint POST /api/sessions/<id>/void/. Cancels a session that is still open or submitted. Stock levels are not changed. Delegates the checks to approval.void.
@require_http_methods(["POST"])
def void(request, session_id):
    session = find_session(session_id)
    if session is None:
        return error("session not found", 404)
    try:
        approval.void(session)
    except workflow.WorkflowError as exc:
        return error(exc.message, exc.status)
    return JsonResponse(serializers.session_to_dict(session))


# Endpoint GET /api/summary/. Validates the from/to date range and returns the per-location shortage report for approved sessions in that range.
@require_http_methods(["GET"])
def summary(request):
    try:
        start, end = validators.parse_range(request.GET)
    except validators.ValidationFailed as exc:
        return error(exc.message)
    return JsonResponse(
        {
            "from": start.isoformat(),
            "to": end.isoformat(),
            "locations": reports.location_summary(start, end),
        }
    )
