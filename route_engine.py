def _mins(hhmm):
    h, m = map(int, hhmm.split(":")[:2])
    return h * 60 + m

def build_connection_candidates(leg1_trains, leg2_trains, hub_name, hub_code,
                                date1, date2, travel_class,
                                min_transfer_hours=2, max_transfer_hours=12):
    """Build timetable-based two-leg candidates; does not claim seat availability."""
    results = []
    day_gap = (date2_obj := __import__("datetime").date.fromisoformat(date2)) - __import__("datetime").date.fromisoformat(date1)
    day_offset = day_gap.days
    for first in leg1_trains:
        if travel_class not in first.get("classes", []): continue
        first_departure = _mins(first.get("departure_time", "00:00"))
        first_duration = int(first.get("duration_minutes") or 0)
        first_arrival_abs = first_departure + first_duration
        for second in leg2_trains:
            if travel_class not in second.get("classes", []): continue
            second_departure_abs = day_offset * 1440 + _mins(second.get("departure_time", "00:00"))
            transfer = second_departure_abs - first_arrival_abs
            if min_transfer_hours * 60 <= transfer <= max_transfer_hours * 60:
                second_duration = int(second.get("duration_minutes") or 0)
                results.append({
                    "Interchange": f"{hub_name} ({hub_code})",
                    "First date": date1,
                    "Train 1": f"{first.get('train_number')} {first.get('train_name','')}",
                    "Leg 1 time": f"{first.get('departure_time')} → {first.get('arrival_time')}",
                    "Second date": date2,
                    "Train 2": f"{second.get('train_number')} {second.get('train_name','')}",
                    "Leg 2 time": f"{second.get('departure_time')} → {second.get('arrival_time')}",
                    "Transfer (hours)": round(transfer / 60, 1),
                    "Total duration (hours)": round((first_duration + transfer + second_duration) / 60, 1),
                    "Class": travel_class,
                    "Availability": "Not live-checked",
                    "total_duration_minutes": first_duration + transfer + second_duration,
                    "transfer_minutes": transfer,
                })
    return results
