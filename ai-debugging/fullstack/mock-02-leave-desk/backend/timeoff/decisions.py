from django.utils import timezone

from .models import ACTIVE_STATUSES


class DecisionError(Exception):
    def __init__(self, message, status):
        super().__init__(message)
        self.message = message
        self.status = status


# Business logic: changes the employee's balance_days by delta in place. A negative delta
# takes days from the balance, and a positive delta gives them back. This does not save the
# employee; the caller is responsible for that.
def adjust_balance(employee, delta):
    """Add delta (negative to take days) to the employee's annual leave balance."""
    employee.balance_days += delta


# Business logic: records a manager's approve or reject decision on a request.
#   - The actor is compared to the employee's username. If they match, the response is 403.
#   - The request must be pending, or the response is 409.
#   - approve: if the leave type is annual, the balance must be at least the request's
#     days, or the response is 409. When the check passes, days are deducted from the
#     balance. Sick and unpaid requests never touch the balance. The status becomes approved.
#   - reject: the status becomes rejected, and the balance is not changed.
# In both cases decided_by is set to the actor and decided_at to the current time. The
# employee (with any balance change) and the request are saved. Returns the updated request.
def decide(leave, decision, actor):
    employee = leave.employee
    if actor == employee.username:
        raise DecisionError("you cannot decide your own request", 403)
    if leave.status != "pending":
        raise DecisionError("only pending requests can be decided", 409)

    if decision == "approve":
        if leave.leave_type == "annual":
            if employee.balance_days < leave.days:
                raise DecisionError("not enough annual leave left", 409)
            adjust_balance(employee, -leave.days)
        leave.status = "approved"
    else:
        leave.status = "rejected"

    leave.decided_by = actor
    leave.decided_at = timezone.now()
    employee.save()
    leave.save()
    return leave


# Business logic: cancels a request.
#   - The actor is compared to the employee's username, not their name. If they do not
#     match, the response is 403.
#   - The request must be pending or approved, or the response is 409.
#   - If the request was approved and its leave type is annual, its days are added back to
#     the balance. A pending request never deducted days, so nothing is refunded for it.
# The status becomes cancelled, and the employee (with any balance change) and the request
# are saved. Returns the updated request.
def cancel(leave, actor):
    employee = leave.employee
    if actor != employee.username:
        raise DecisionError("only the requester can cancel a request", 403)
    if leave.status not in ACTIVE_STATUSES:
        raise DecisionError("only pending or approved requests can be cancelled", 409)

    if leave.status == "approved" and leave.leave_type == "annual":
        adjust_balance(employee, leave.days)
    leave.status = "cancelled"
    employee.save()
    leave.save()
    return leave
