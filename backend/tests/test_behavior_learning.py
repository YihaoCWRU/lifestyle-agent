from app.agents.behavior import BehaviorSignalAggregator


def test_single_implicit_event_does_not_produce_a_learning_signal():
    assert BehaviorSignalAggregator().derive("place_clicked", "cafe", None, None, recurring_count=1) == []


def test_recurring_transport_switch_from_walking_to_taxi_prioritizes_distance_fit():
    tags = BehaviorSignalAggregator().derive("transport_changed", None, "walking", "taxi", recurring_count=3)

    assert tags == ["distance_too_far"]


def test_recurring_ignored_category_returns_a_bounded_signal():
    tags = BehaviorSignalAggregator().derive("recommendation_ignored", "museum", None, None, recurring_count=3)

    assert tags == ["too_crowded"]
