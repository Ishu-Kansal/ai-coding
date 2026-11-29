from .models import REASONS, STATUSES

# Page size when the client does not send a limit. The largest limit a client may request.
DEFAULT_LIMIT = 4
MAX_LIMIT = 25
# Sort values accepted on the list endpoint.
SORT_OPTIONS = ["newest", "oldest", "refund_desc"]


# Raised when input fails validation. The message goes back to the client as the error text.
class ValidationFailed(Exception):
    def __init__(self, message):
        super().__init__(message)
        self.message = message


# Requires the field to be a non-empty string. Returns the value with surrounding whitespace removed.
def _required_text(data, field):
    value = data.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValidationFailed(f"{field} is required")
    return value.strip()


# Requires the field to be an integer. Booleans are rejected even though Python treats them as integers.
def _int_value(data, field):
    value = data.get(field)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationFailed(f"{field} must be an integer")
    return value


# Validates the body for creating a return. customer and order_number are required. reason is optional but
# must be a known reason if sent. note is optional, must be a string, and is trimmed. Returns only the fields
# that were provided.
def clean_new_return(data):
    cleaned = {
        "customer": _required_text(data, "customer"),
        "order_number": _required_text(data, "order_number"),
    }
    if "reason" in data:
        if data["reason"] not in REASONS:
            raise ValidationFailed(f"reason must be one of {REASONS}")
        cleaned["reason"] = data["reason"]
    if "note" in data:
        if not isinstance(data["note"], str):
            raise ValidationFailed("note must be a string")
        cleaned["note"] = data["note"].strip()
    return cleaned


# Validates the body for adding an item. sku is required. quantity must be an integer from 1 to 20.
# unit_price_cents must be an integer of 0 or more.
def clean_item(data):
    sku = _required_text(data, "sku")
    quantity = _int_value(data, "quantity")
    if quantity < 1 or quantity > 20:
        raise ValidationFailed("quantity must be between 1 and 20")
    unit_price = _int_value(data, "unit_price_cents")
    if unit_price < 0:
        raise ValidationFailed("unit_price_cents cannot be negative")
    return {"sku": sku, "quantity": quantity, "unit_price_cents": unit_price}


# Reads the "to" field from a transition body. It must be one of the known statuses. This only checks the name;
# whether the move is allowed is decided by the workflow.
def parse_target_status(data):
    target = data.get("to")
    if target not in STATUSES:
        raise ValidationFailed(f"to must be one of {STATUSES}")
    return target


# Validates the reason query parameter. An empty value means no filter and returns None. Any other value must
# be a known reason.
def parse_reason_filter(value):
    if value and value not in REASONS:
        raise ValidationFailed(f"reason must be one of {REASONS}")
    return value or None


# Validates the list query parameters and fills in defaults. status is optional and must be a known status.
# sort defaults to newest. limit defaults to DEFAULT_LIMIT and must be 1 to MAX_LIMIT. The offset is read from
# the "skip" parameter, defaults to 0, and cannot be negative. q is optional and trimmed. Returns a dict the
# query layer can use directly.
def parse_list_params(params):
    status = params.get("status") or None
    if status and status not in STATUSES:
        raise ValidationFailed(f"status must be one of {STATUSES}")
    sort = params.get("sort", "newest")
    if sort not in SORT_OPTIONS:
        raise ValidationFailed(f"sort must be one of {SORT_OPTIONS}")
    try:
        limit = int(params.get("limit", DEFAULT_LIMIT))
        offset = int(params.get("offset", 0))
    except ValueError:
        raise ValidationFailed("limit and offset must be integers")
    if limit < 1 or limit > MAX_LIMIT:
        raise ValidationFailed(f"limit must be between 1 and {MAX_LIMIT}")
    if offset < 0:
        raise ValidationFailed("offset cannot be negative")
    return {
        "status": status,
        "reason": parse_reason_filter(params.get("reason")),
        "q": (params.get("q") or "").strip(),
        "sort": sort,
        "limit": limit,
        "offset": offset,
    }
