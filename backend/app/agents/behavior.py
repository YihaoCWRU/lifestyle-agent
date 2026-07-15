class BehaviorSignalAggregator:
    minimum_evidence = 3

    def derive(
        self,
        event_type: str,
        place_category: str | None,
        from_transport: str | None,
        to_transport: str | None,
        recurring_count: int,
    ) -> list[str]:
        if recurring_count < self.minimum_evidence:
            return []
        if event_type == "transport_changed" and (from_transport or "").lower() == "walking" and (to_transport or "").lower() in {"taxi", "driving"}:
            return ["distance_too_far"]
        if event_type == "recommendation_ignored" and place_category:
            return ["too_crowded"]
        if event_type in {"place_clicked", "category_selected"} and place_category:
            return ["positive_preference_signal"]
        if event_type == "plan_ended_early":
            return ["energy_mismatch"]
        return []
