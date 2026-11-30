# SLA rules: how long each priority has to be resolved, and how the resulting deadline is calculated.
from datetime import timedelta

# Resolution time allowed per priority, in hours: urgent 4, high 12, normal 24, low 72.
SLA_HOURS = {"urgent": 4, "high": 8, "normal": 24, "low": 72}


# Returns the resolution deadline: the creation time plus the SLA hours for that priority.
def due_at_for(created_at, priority):
    """Resolution deadline for a ticket created at `created_at`."""
    return created_at + timedelta(hours=SLA_HOURS[priority])
