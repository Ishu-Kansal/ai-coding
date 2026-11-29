from datetime import datetime

from . import dates
from .models import LEAVE_TYPES, STATUSES

DEFAULT_PER_PAGE = 5
MAX_PER_PAGE = 20
DECISIONS = ("approve", "reject")


class ValidationFailed(Exception):
    def __init__(self, message):
        super().__init__(message)
        self.message = message


# Business logic: converts a value to an int for numeric fields. Booleans are rejected,
# since True and False would otherwise pass as 1 and 0. Values that int() cannot convert,
# such as None or non-numeric text, raise ValidationFailed with "<name> must be an integer".
# Note that int() truncates floats, so 3.7 becomes 3.
def _int_value(value, name):
    if isinstance(value, bool):
        raise ValidationFailed(f"{name} must be an integer")
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ValidationFailed(f"{name} must be an integer")


# Business logic: parses a YYYY-MM-DD string into a date. A missing value or a value in any
# other format raises ValidationFailed naming the field.
def parse_date(value, name):
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        raise ValidationFailed(f"{name} must be formatted as YYYY-MM-DD")


# Business logic: validates and normalizes a new leave request body. The checks, in order:
#   - leave_type must be annual, sick, or unpaid.
#   - start_date and end_date must be YYYY-MM-DD dates, and end_date cannot be before
#     start_date.
#   - days is dates.count_weekdays(start, end), which counts start and end when they are
#     weekdays. A range with no weekdays in it, such as a weekend, gives 0 and is rejected.
#   - reason is optional, must be a string if given, and is stripped of surrounding space.
#   - employee_id must be an integer.
# Returns the cleaned fields as a dict, with employee_id still included for the caller.
def clean_new_request(data):
    leave_type = data.get("leave_type")
    if leave_type not in LEAVE_TYPES:
        raise ValidationFailed(f"leave_type must be one of {LEAVE_TYPES}")
    start = parse_date(data.get("start_date"), "start_date")
    end = parse_date(data.get("end_date"), "end_date")
    if end < start:
        raise ValidationFailed("end_date cannot be before start_date")
    days = dates.count_weekdays(start, end)
    if days < 1:
        raise ValidationFailed("the range contains no working days")
    reason = data.get("reason", "")
    if not isinstance(reason, str):
        raise ValidationFailed("reason must be a string")
    return {
        "employee_id": _int_value(data.get("employee_id"), "employee_id"),
        "leave_type": leave_type,
        "start_date": start,
        "end_date": end,
        "days": days,
        "reason": reason.strip(),
    }


# Business logic: accepts the decision field only if it is "approve" or "reject".
# Returns the value, or raises ValidationFailed.
def parse_decision(data):
    decision = data.get("decision")
    if decision not in DECISIONS:
        raise ValidationFailed(f"decision must be one of {list(DECISIONS)}")
    return decision


# Business logic: validates the list query parameters and fills in defaults.
#   - status and leave_type are optional. An empty value means no filter. A non-empty
#     value must be a known value.
#   - employee_id is optional and must be an integer when given.
#   - department is optional. Surrounding space is stripped, and an empty value means
#     no filter.
#   - page defaults to 1 and must be at least 1.
#   - per_page defaults to 5 and must be between 1 and 20.
# Returns the cleaned filters and paging values as a dict.
def parse_list_params(params):
    status = params.get("status") or None
    if status and status not in STATUSES:
        raise ValidationFailed(f"status must be one of {STATUSES}")
    leave_type = params.get("leave_type") or None
    if leave_type and leave_type not in LEAVE_TYPES:
        raise ValidationFailed(f"leave_type must be one of {LEAVE_TYPES}")
    employee_id = params.get("employee_id")
    page = _int_value(params.get("page", 1), "page")
    per_page = _int_value(params.get("per_page", DEFAULT_PER_PAGE), "per_page")
    if page < 1:
        raise ValidationFailed("page must be positive")
    if per_page < 1 or per_page > MAX_PER_PAGE:
        raise ValidationFailed(f"per_page must be between 1 and {MAX_PER_PAGE}")
    return {
        "employee_id": _int_value(employee_id, "employee_id") if employee_id else None,
        "status": status,
        "leave_type": leave_type,
        "department": (params.get("department") or "").strip(),
        "page": page,
        "per_page": per_page,
    }


# Business logic: parses the required "date" query parameter as YYYY-MM-DD.
def parse_on_date(params):
    return parse_date(params.get("date"), "date")


# Business logic: parses the required "year" query parameter as an integer. The value is
# not checked against any range.
def parse_year(params):
    return _int_value(params.get("year"), "year")
