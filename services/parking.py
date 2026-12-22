from datetime import datetime, timedelta

def get_parking_info(cleaning_day, start_hour, end_hour):

    now = datetime.now()

    today_weekday = now.weekday() + 1
    current_hour = now.hour

    days_until = (cleaning_day - today_weekday) % 7

    next_cleaning = now + timedelta(days=days_until)

    status = "🟢 Parkering tillåten"
    status_class = "green"
    parking_allowed_again = None

    if days_until == 0:

        if current_hour < start_hour:
            status = "🟠 Städning senare idag"
            status_class = "orange"

        elif start_hour <= current_hour < end_hour:
            status = "🔴 Parkeringsförbud idag"
            status_class = "red"

            parking_allowed_again = f"Idag {end_hour:02d}:00"

        else:
            next_cleaning = now + timedelta(days=7)

    elif days_until == 1:
        status = "🟠 Städning imorgon"
        status_class = "orange"

    move_date = next_cleaning - timedelta(days=1)

    return {
        "status": status,
        "status_class": status_class,
        "cleaning_date": next_cleaning.strftime("%d/%m/%Y"),
        "move_date": move_date.strftime("%d/%m/%Y"),
        "parking_allowed_again": parking_allowed_again
    }