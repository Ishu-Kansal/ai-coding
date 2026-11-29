import json

from django.http import JsonResponse
from django.views.decorators.http import require_http_methods

from . import queries, refunds, reports, serializers, validators, workflow
from .models import ReturnItem, ReturnRequest


# Returns the acting agent's name from the X-Agent header. Falls back to "system" when the header is absent.
def get_agent(request):
    return request.headers.get("X-Agent", "system")


# Parses the request body as a JSON object. An empty body counts as {}. Raises ValidationFailed for invalid
# JSON or for JSON that is not an object.
def parse_body(request):
    try:
        data = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        raise validators.ValidationFailed("request body must be valid JSON")
    if not isinstance(data, dict):
        raise validators.ValidationFailed("request body must be a JSON object")
    return data


# Builds the standard error response: a JSON body with an "error" message and the HTTP status (400 by default).
def error(message, status=400):
    return JsonResponse({"error": message}, status=status)


# /api/returns/ endpoint. GET lists returns. POST creates a new return from the validated body, with the
# agent from X-Agent as creator, and responds 201 with the new return.
@require_http_methods(["GET", "POST"])
def returns_collection(request):
    if request.method == "GET":
        return list_returns(request)

    try:
        cleaned = validators.clean_new_return(parse_body(request))
    except validators.ValidationFailed as exc:
        return error(exc.message)

    ret = ReturnRequest.objects.create(created_by=get_agent(request), **cleaned)
    return JsonResponse(serializers.return_to_dict(ret), status=201)


# Handles the GET list. Validates the query parameters, then returns one page of results with the total
# match count, the limit and offset used, and whether more pages exist.
def list_returns(request):
    try:
        params = validators.parse_list_params(request.GET)
    except validators.ValidationFailed as exc:
        return error(exc.message)

    items, total, has_more = queries.list_page(params)
    return JsonResponse(
        {
            "total": total,
            "limit": params["limit"],
            "offset": params["offset"],
            "has_more": has_more,
            "results": [serializers.return_to_dict(ret) for ret in items],
        }
    )


# /api/returns/<id>/ GET. Returns one return with its items and status history. 404 if the id does not exist.
@require_http_methods(["GET"])
def return_detail(request, return_id):
    ret = ReturnRequest.objects.filter(pk=return_id).first()
    if ret is None:
        return error("return not found", 404)
    return JsonResponse(serializers.return_detail(ret))


# /api/returns/<id>/items/ POST. Adds a line item to a return. Checks that the return exists, then validates the
# body, then requires the return to still be "requested" (409 otherwise). Saves the item and recalculates the
# refund total. Responds 201 with the new item.
@require_http_methods(["POST"])
def add_item(request, return_id):
    ret = ReturnRequest.objects.filter(pk=return_id).first()
    if ret is None:
        return error("return not found", 404)

    try:
        cleaned = validators.clean_item(parse_body(request))
    except validators.ValidationFailed as exc:
        return error(exc.message)
    if ret.status != "requested":
        return error("items can only be added while the return is requested", 409)

    item = ReturnItem.objects.create(ret=ret, **cleaned)
    refunds.refresh_refund_total(ret)
    return JsonResponse(serializers.item_to_dict(item), status=201)


# /api/returns/<id>/transition/ POST. Moves the return to the status named in the body's "to" field. Checks
# the body, then runs the workflow. A rejected transition returns 409 with the reason. On success, returns the
# updated return.
@require_http_methods(["POST"])
def transition(request, return_id):
    ret = ReturnRequest.objects.filter(pk=return_id).first()
    if ret is None:
        return error("return not found", 404)

    try:
        target = validators.parse_target_status(parse_body(request))
    except validators.ValidationFailed as exc:
        return error(exc.message)

    try:
        workflow.apply_transition(ret, target, get_agent(request))
    except workflow.TransitionError as exc:
        return error(exc.message, 409)
    return JsonResponse(serializers.return_to_dict(ret))


# /api/returns/summary/ GET. Returns the counts per status, the open count, and the total refunded amount.
# An optional reason query parameter limits the counts to that reason.
@require_http_methods(["GET"])
def summary(request):
    try:
        reason = validators.parse_reason_filter(request.GET.get("reason"))
    except validators.ValidationFailed as exc:
        return error(exc.message)
    return JsonResponse(reports.build_summary(reason))
