from .models import CountLine


# Business: saves a counter's quantity for one product in a session.
# The first count creates the line, with expected set to the product's current on_hand and variance set to counted minus expected.
# A recount sets counted and counted_by, recalculates variance as counted minus the line's own expected, and saves the existing line; expected is not changed.
def record_count(session, product, counted, actor):
    """Record a counted quantity; a recount updates the existing line."""
    line, created = CountLine.objects.get_or_create(
        session=session,
        product=product,
        defaults={
            "expected": product.on_hand,
            "counted": counted,
            "variance": counted - product.on_hand,
            "counted_by": actor,
        },
    )
    if not created:
        line.counted = counted
        line.variance = counted - line.expected
        line.counted_by = actor
        line.save()
    return line, created
