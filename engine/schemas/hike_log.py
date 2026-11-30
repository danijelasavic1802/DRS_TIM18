"""Validacija zapisa u dnevniku prelazaka."""
from datetime import date

from marshmallow import ValidationError

from model.enums import WeatherCondition
from schemas import validators as v
from schemas.auth import TrimmedSchema
from schemas.trail import number


def hike_date(value):
    if value > date.today():
        raise ValidationError("Datum prelaska ne može biti u budućnosti.")
    if value.year < 1950:
        raise ValidationError("Unesite ispravan datum prelaska.")


class HikeLogSchema(TrimmedSchema):
    hike_date = v.required_date(hike_date)
    duration_min = number("int", 1, 14 * 24 * 60)      # vreme prelaska: sati * 60 + minuti
    distance_km = number("float", 0.1, 500)
    weather = v.required_string(v.one_of(WeatherCondition.ALL))
