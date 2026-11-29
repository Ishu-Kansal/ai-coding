# Restocking fee rate, as a whole percent of the subtotal. Applied only to returns with reason "not_needed".
RESTOCK_FEE_PERCENT = 10


# Restocking fee for a subtotal, in cents. Integer math: the result is rounded down to the whole cent.
def restock_fee_cents(subtotal):
    """Restock fee for a subtotal, in cents."""
    return (subtotal * RESTOCK_FEE_PERCENT + 50) // 100


# Calculates the refund for a return. The subtotal is the sum of quantity times unit price over all items.
# For reason "not_needed" the restocking fee is subtracted. For every other reason the full subtotal is refunded.
def compute_refund_total(ret):
    subtotal = sum(item.quantity * item.unit_price_cents for item in ret.items.all())
    if ret.reason == "not_needed":
        return subtotal - restock_fee_cents(subtotal)
    return subtotal


# Recalculates the return's stored refund total and saves it, along with updated_at. Called after an item is added.
def refresh_refund_total(ret):
    ret.refund_total_cents = compute_refund_total(ret)
    ret.save(update_fields=["refund_total_cents", "updated_at"])
    return ret
