def _minutes(value):
    hour, minute = map(int, str(value).split(":")[:2])
    return hour * 60 + minute

def format_duration(value):
    if value is None:
        return "Unknown"
    minutes = int(value)
    return f"{minutes // 60}h {minutes % 60:02d}m"

def build_connection_candidates(first_trains, second_trains, hub_code,
                                first_date, second_date, travel_class,
                                min_transfer_hours=2, max_transfer_hours=12):
    """Build two-leg candidates from actual timetable search results."""
    day_offset = (int(second_date[8:10]) - int(first_date[8:10]))
    # Use real calendar arithmetic across month/year boundaries.
    from datetime import date
    day_offset = (date.fromisoformat(second_date) - date.fromisoformat(first_date)).days

    candidates = []
    for first in first_trains:
        if travel_class not in (first.get("classes") or []):
            continue
        first_start = _minutes(first.get("departure_time", "00:00"))
        first_duration = int(first.get("duration_minutes") or 0)
        first_arrival = first_start + first_duration

        for second in second_trains:
            if travel_class not in (second.get("classes") or []):
                continue
            second_departure = day_offset * 1440 + _minutes(second.get("departure_time", "00:00"))
            transfer = second_departure - first_arrival
            if min_transfer_hours * 60 <= transfer <= max_transfer_hours * 60:
                second_duration = int(second.get("duration_minutes") or 0)
                total = first_duration + transfer + second_duration
                candidates.append({
                    "Interchange": second.get("from_station_name") or hub_code,
                    "Interchange code": hub_code,
                    "First date": first_date,
                    "Train 1 no.": first.get("train_number", ""),
                    "Train 1": first.get("extended_train_name") or first.get("train_name", ""),
                    "Leg 1 timing": f"{first.get('departure_time','')} → {first.get('arrival_time','')}",
                    "Second date": second_date,
                    "Train 2 no.": second.get("train_number", ""),
                    "Train 2": second.get("extended_train_name") or second.get("train_name", ""),
                    "Leg 2 timing": f"{second.get('departure_time','')} → {second.get('arrival_time','')}",
                    "Transfer": format_duration(transfer),
                    "Total journey": format_duration(total),
                    "Class": travel_class,
                    "Seat status": "Not checked (free plan)",
                    "_total_minutes": total,
                    "_transfer_minutes": transfer,
                })
    return candidates
