from datetime import date, timedelta


def next_send(run_date: str) -> str:
    run_day = date.fromisoformat(run_date)
    year = run_day.year
    month = run_day.month + 1
    if month == 13:
        month = 1
        year = year + 1
    first_day = date(year, month, 1)
    days_ahead = (7 - first_day.weekday()) % 7
    send_day = first_day + timedelta(days=days_ahead)
    return send_day.isoformat()
