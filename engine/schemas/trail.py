"""Validacija podataka o stazi, oceni i komentaru (validacija na strani servera)."""
import json
import re

from marshmallow import ValidationError, fields, pre_load, validates_schema

from model.enums import Difficulty, Season, TimeOfDay, TrailType
from schemas import validators as v
from schemas.auth import TrimmedSchema

GROUP_SIZE_RE = re.compile(r"^(\d{1,2})(?:-(\d{1,2}))?$")
MOUNTAIN_RE = re.compile(r"^[^\W\d_]+(?:[ '\-.][^\W\d_]+)*$")


def number(kind, min_value, max_value, required=True):
    field_class = fields.Integer if kind == "int" else fields.Float
    messages = dict(v.REQUIRED_MSG, invalid="Unesite ispravan broj.")
    if kind == "int":
        messages["invalid"] = "Unesite ceo broj."

    def _range(value):
        if value < min_value or value > max_value:
            raise ValidationError("Vrednost mora biti između %s i %s." % (min_value, max_value))

    return field_class(required=required, error_messages=messages, validate=[_range])


def boolean():
    return fields.Boolean(load_default=False, truthy={"true", "1", "on", True}, falsy={"false", "0", "", False},
                          error_messages={"invalid": "Neispravna vrednost."})


def mountain_name(value):
    if not MOUNTAIN_RE.match(value):
        raise ValidationError("Dozvoljena su samo slova, razmak i crtica.")


def group_size(value):
    match = GROUP_SIZE_RE.match(value)
    if not match:
        raise ValidationError("Unesite broj osoba (npr. 4) ili raspon (npr. 2-8).")
    low = int(match.group(1))
    high = int(match.group(2) or low)
    if low < 1 or high > 50 or low > high:
        raise ValidationError("Raspon mora biti od 1 do 50 osoba (manji broj prvi).")


class TrailSchema(TrimmedSchema):
    name = v.required_string(v.length(3, 150))
    mountain_range = v.required_string(v.length(2, 80), mountain_name)
    trail_type = v.required_string(v.one_of(TrailType.ALL))
    length_km = number("float", 0.1, 500)
    elevation_gain_m = number("int", 0, 9000)
    highest_point_m = number("int", 1, 8849)
    peak_latitude = number("float", -90, 90)
    peak_longitude = number("float", -180, 180)
    season = v.required_string(v.one_of(Season.ALL))
    start_time_of_day = v.required_string(v.one_of(TimeOfDay.ALL))
    estimated_duration_min = number("int", 10, 14 * 24 * 60)
    difficulty = v.required_string(v.one_of(Difficulty.ALL))
    recommended_group_size = v.required_string(group_size)
    equipment = v.required_string(v.length(2, 2000))
    steps = fields.List(
        fields.String(validate=[v.length(3, 1000)], error_messages={"invalid": "Neispravan opis deonice."}),
        required=True,
        error_messages=dict(v.REQUIRED_MSG, invalid="Neispravna lista deonica."),
    )
    is_marked = boolean()
    has_water_source = boolean()
    has_mountain_hut = boolean()
    kid_friendly = boolean()
    pets_allowed = boolean()

    @pre_load
    def parse_form(self, data, **kwargs):
        """Forma stize kao multipart/form-data, pa su deonice poslate kao JSON tekst."""
        data = dict(data)
        steps = data.get("steps")
        if isinstance(steps, str):
            try:
                data["steps"] = json.loads(steps)
            except ValueError:
                data["steps"] = None
        if isinstance(data.get("steps"), list):
            data["steps"] = [s.strip() if isinstance(s, str) else s for s in data["steps"]]
        if isinstance(data.get("recommended_group_size"), str):
            data["recommended_group_size"] = data["recommended_group_size"].replace(" ", "")
        return data

    @validates_schema(skip_on_field_errors=False)
    def check_steps(self, data, **kwargs):
        steps = data.get("steps")
        if steps is not None and not 1 <= len(steps) <= 30:
            raise ValidationError("Unesite od 1 do 30 deonica.", "steps")
        if data.get("elevation_gain_m") is not None and data.get("highest_point_m") is not None \
                and data["elevation_gain_m"] > data["highest_point_m"] * 4:
            raise ValidationError("Ukupan uspon deluje nerealno za ovu visinu vrha.", "elevation_gain_m")


class RatingSchema(TrimmedSchema):
    value = fields.Integer(required=True, error_messages=dict(v.REQUIRED_MSG, invalid="Ocena mora biti ceo broj."),
                           validate=[v.one_of([1, 2, 3, 4, 5])])


class CommentSchema(TrimmedSchema):
    title = v.required_string(v.length(2, 120))
    text = v.required_string(v.length(2, 2000))
