# Business logic: converts an Employee into the API shape: id, name, username, department,
# and balance_days. Values are passed through unchanged.
def employee_to_dict(employee):
    return {
        "id": employee.id,
        "name": employee.name,
        "username": employee.username,
        "department": employee.department,
        "balance_days": employee.balance_days,
    }


# Business logic: converts a LeaveRequest into the API shape. Dates are ISO strings.
# decided_at is an ISO string, or None if the request has not been decided. employee_name
# and department come from the linked employee. days is the stored value, not recalculated
# here.
def leave_to_dict(leave):
    return {
        "id": leave.id,
        "employee_id": leave.employee_id,
        "employee_name": leave.employee.name,
        "department": leave.employee.department,
        "leave_type": leave.leave_type,
        "start_date": leave.start_date.isoformat(),
        "end_date": leave.end_date.isoformat(),
        "days": leave.days,
        "reason": leave.reason,
        "status": leave.status,
        "created_by": leave.created_by,
        "decided_by": leave.decided_by,
        "decided_at": leave.decided_at.isoformat() if leave.decided_at else None,
        "created_at": leave.created_at.isoformat(),
    }
