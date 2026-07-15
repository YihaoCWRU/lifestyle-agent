from dataclasses import dataclass

@dataclass
class CalendarResult:
    available_slots: list[dict]

class CalendarAgent:
    def get_availability(self, start: str, end: str, busy_blocks: list[dict] | None = None) -> CalendarResult:
        window_start, window_end = self._minutes(start), self._minutes(end)
        if window_end <= window_start:
            raise ValueError("Planning window must have a positive duration")
        blocks: list[tuple[int, int]] = []
        for block in busy_blocks or []:
            try:
                block_start, block_end = self._minutes(block["start"]), self._minutes(block["end"])
            except (KeyError, TypeError, ValueError):
                continue
            block_start, block_end = max(window_start, block_start), min(window_end, block_end)
            if block_end > block_start:
                blocks.append((block_start, block_end))
        merged = self._merge(sorted(blocks))
        cursor = window_start
        slots: list[dict] = []
        for block_start, block_end in merged:
            if block_start > cursor:
                slots.append(self._slot(cursor, block_start))
            cursor = max(cursor, block_end)
        if cursor < window_end:
            slots.append(self._slot(cursor, window_end))
        if not slots:
            raise ValueError("No free time remains in the planning window")
        slots.sort(key=lambda slot: slot["duration_minutes"], reverse=True)
        return CalendarResult(available_slots=slots)

    def _minutes(self, value: str) -> int:
        hour, minute = [int(part) for part in value.split(":")]
        if not 0 <= hour <= 23 or not 0 <= minute <= 59:
            raise ValueError("Invalid local time")
        return hour * 60 + minute

    def _merge(self, blocks: list[tuple[int, int]]) -> list[tuple[int, int]]:
        merged: list[tuple[int, int]] = []
        for start, end in blocks:
            if merged and start <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], end))
            else:
                merged.append((start, end))
        return merged

    def _slot(self, start: int, end: int) -> dict:
        return {"start": self._format(start), "end": self._format(end), "duration_minutes": end - start}

    def _format(self, value: int) -> str:
        return f"{value // 60:02d}:{value % 60:02d}"
