import pytest

from app.domain import InvalidStatusTransition, ParcelStatus, check_transition

PENDING, PACKED, SHIPPED, DELIVERED, CANCELLED = ParcelStatus

# Written out from the assignment, not derived from TRANSITIONS, so a wrong
# edit to the table fails here.
ALLOWED = [
    (PENDING, PACKED),
    (PACKED, SHIPPED),
    (SHIPPED, DELIVERED),
    (PENDING, CANCELLED),
    (PACKED, CANCELLED),
]
# Every other pair: skipping a step, going back, cancelling after shipping,
# leaving a final status, and "changing" to the same status.
REJECTED = [(a, b) for a in ParcelStatus for b in ParcelStatus if (a, b) not in ALLOWED]


@pytest.mark.parametrize(("current", "requested"), ALLOWED)
def test_allowed_transition_passes(current, requested):
    check_transition(current, requested)


@pytest.mark.parametrize(("current", "requested"), REJECTED)
def test_rejected_transition_raises(current, requested):
    with pytest.raises(InvalidStatusTransition):
        check_transition(current, requested)


def test_error_message_names_the_allowed_statuses():
    with pytest.raises(InvalidStatusTransition, match="Allowed: PACKED, CANCELLED"):
        check_transition(PENDING, SHIPPED)
    with pytest.raises(InvalidStatusTransition, match="DELIVERED is final"):
        check_transition(DELIVERED, CANCELLED)
