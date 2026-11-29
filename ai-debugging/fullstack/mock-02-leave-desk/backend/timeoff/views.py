import json

from django.http import JsonResponse
from django.views.decorators.http import require_http_methods

from . import conflicts, decisions, queries, serializers, validators
from .models import Employee, LeaveRequest


# Business logic: the acting user is read from the X-User header. If the header is
# missing, the actor is "system". The value is stored as created_by on new requests and
# as decided_by on decisions. Both decide() and cancel() compare it to the employee's
# username.
def get_actor(request):
    return request.headers.get("X-User", "system")


# Business logic: decodes the request body as JSON. An empty body is treated as {}.
# Invalid JSON, or JSON that is not an object (such as a list or a number), raises
# ValidationFailed, which the callers turn into a 400 response.
def parse_body(request):
    try:
        data = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        raise validators.ValidationFailed("request body must be valid JSON")
    if not isinstance(data, dict):
        raise validators.ValidationFailed("request body must be a JSON object")
    return data


# Business logic: builds the standard error body {"error": message} with the given
# HTTP status. The default status is 400.
def error(message, status=400):
    return JsonResponse({"error": message}, status=status)


# Business logic: GET returns one employee by primary key, including their
# balance_days. Returns 404 if no employee has that id.
@require_http_methods(["GET"])
def employee_detail(request, employee_id):
    employee = Employee.objects.filter(pk=employee_id).first()
    if employee is None:
        return error("employee not found", 404)
    return JsonResponse(serializers.employee_to_dict(employee))


# Business logic: GET is handed to list_leave.
# POST creates a leave request:
#   1. The body is validated and normalized by clean_new_request. days is the number of
#      Monday-Friday days in the range.
#   2. The employee must exist, or the response is 404.
#   3. If the dates overlap any existing request for that employee, the response is 409.
#      The overlap check does not look at status, so rejected and cancelled requests
#      also block new dates.
#   4. Otherwise a LeaveRequest is created with the model default status ("pending") and
#      created_by set to the actor. The employee's balance is not checked or changed here.
#      Balance changes happen only when the request is approved.
#   5. The new request is returned with status 201.
@require_http_methods(["GET", "POST"])
def leave_collection(request):
    if request.method == "GET":
        return list_leave(request)

    try:
        cleaned = validators.clean_new_request(parse_body(request))
        print(cleaned)
    except validators.ValidationFailed as exc:
        return error(exc.message)

    employee = Employee.objects.filter(pk=cleaned.pop("employee_id")).first()
    if employee is None:
        return error("employee not found", 404)
    if conflicts.find_conflict(employee, cleaned["start_date"], cleaned["end_date"]):
        return error("the dates overlap another request", 409)

    leave = LeaveRequest.objects.create(employee=employee, created_by=get_actor(request), **cleaned)
    return JsonResponse(serializers.leave_to_dict(leave), status=201)


# Business logic: paginated list of leave requests.
# Filters come from the query string: status, leave_type, employee_id, and department.
# Paging uses page (default 1) and page_size (default 5, max 20), which is returned as
# per_page. pages is the total count divided by per_page, rounded up. The response holds
# total, page, per_page, pages, and the results for the requested page.
def list_leave(request):
    try:
        params = validators.parse_list_params(request.GET)
        print(params)
    except validators.ValidationFailed as exc:
        return error(exc.message)

    items, total, pages = queries.list_page(params)
    return JsonResponse(
        {
            "total": total,
            "page": params["page"],
            "per_page": params["per_page"],
            "pages": pages,
            "results": [serializers.leave_to_dict(leave) for leave in items],
        }
    )


# Business logic: POST records a manager decision of "approve" or "reject" on a request.
# The request must exist (404 otherwise), and the decision must be one of those two values.
# The rules for who may decide, and what an approval does to the balance, are in
# decisions.decide. Returns the updated request, or the error that decisions.decide raised.
@require_http_methods(["POST"])
def decide(request, leave_id):
    leave = LeaveRequest.objects.select_related("employee").filter(pk=leave_id).first()
    if leave is None:
        return error("request not found", 404)

    try:
        decision = validators.parse_decision(parse_body(request))
    except validators.ValidationFailed as exc:
        return error(exc.message)

    try:
        decisions.decide(leave, decision, get_actor(request))
    except decisions.DecisionError as exc:
        return error(exc.message, exc.status)
    return JsonResponse(serializers.leave_to_dict(leave))


# Business logic: POST cancels a request. The request must exist (404 otherwise). The
# requester check and the status rules are in decisions.cancel, which raises a
# DecisionError on failure. On success the updated request is returned.
@require_http_methods(["POST"])
def cancel(request, leave_id):
    leave = LeaveRequest.objects.select_related("employee").filter(pk=leave_id).first()
    if leave is None:
        return error("request not found", 404)

    try:
        decisions.cancel(leave, get_actor(request))
    except decisions.DecisionError as exc:
        return error(exc.message, exc.status)
    return JsonResponse(serializers.leave_to_dict(leave))


# Business logic: GET lists everyone who is out on the required date (YYYY-MM-DD).
# A request counts if its status is pending or approved and the date falls between its
# start_date and end_date, inclusive on both ends. Results are sorted by employee name,
# then id.
@require_http_methods(["GET"])
def who_is_out(request):
    try:
        day = validators.parse_on_date(request.GET)
    except validators.ValidationFailed as exc:
        return error(exc.message)

    leaves = queries.who_is_out(day)
    return JsonResponse(
        {"date": day.isoformat(), "results": [serializers.leave_to_dict(leave) for leave in leaves]}
    )


# Business logic: GET returns the per-department summary for the required year (the
# year of each request's start_date). The year is parsed as an integer and is not
# range-checked. The aggregation is in queries.department_summary.
@require_http_methods(["GET"])
def summary(request):
    try:
        year = validators.parse_year(request.GET)
    except validators.ValidationFailed as exc:
        return error(exc.message)
    return JsonResponse({"year": year, "departments": queries.department_summary(year)})
