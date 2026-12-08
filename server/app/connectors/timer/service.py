from datetime import datetime

from app.connectors.base import Action, Context, Event, Param, Service

WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
OUTPUTS = ("date", "time", "weekday")


def tick(now: datetime) -> Event:
    date = now.strftime("%Y-%m-%d")
    time = now.strftime("%H:%M")
    return Event(id=f"{date}T{time}", data={"date": date, "time": time, "weekday": WEEKDAYS[now.weekday()]})


class EveryNMinutes(Action):
    name = "every_n_minutes"
    description = "Se déclenche toutes les N minutes"
    params = (Param("minutes", "integer", "Intervalle en minutes, de 1 à 1440"),)
    outputs = OUTPUTS

    def validate(self, values: dict) -> list[str]:
        errors = super().validate(values)
        if not errors and not 1 <= values["minutes"] <= 1440:
            errors.append("minutes: must be between 1 and 1440")
        return errors

    def check(self, values: dict, context: Context) -> list[Event]:
        minutes_since_1970 = int(context.now.timestamp()) // 60
        if minutes_since_1970 % values["minutes"] != 0:
            return []
        return [tick(context.now)]


class DailyAt(Action):
    name = "daily_at"
    description = "Se déclenche chaque jour à l'heure donnée"
    params = (Param("time", "time", "Heure au format HH:MM"),)
    outputs = OUTPUTS

    def check(self, values: dict, context: Context) -> list[Event]:
        if context.now.strftime("%H:%M") != values["time"]:
            return []
        return [tick(context.now)]


service = Service(
    name="timer",
    description="Déclencheurs liés à l'heure",
    actions=(EveryNMinutes(), DailyAt()),
)
