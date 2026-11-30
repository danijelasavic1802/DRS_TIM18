"""Validacija podataka za registraciju i prijavu (validacija na strani servera)."""
from marshmallow import EXCLUDE, Schema, pre_load

from model.enums import Gender
from schemas import validators as v


class TrimmedSchema(Schema):
    """Sema koja ignorise nepoznata polja i uklanja razmake sa pocetka/kraja teksta."""

    class Meta:
        unknown = EXCLUDE

    @pre_load
    def strip_strings(self, data, **kwargs):
        if not isinstance(data, dict):
            return data
        return {key: (value.strip() if isinstance(value, str) and "password" not in key else value)
                for key, value in data.items()}


class RegisterSchema(TrimmedSchema):
    first_name = v.required_string(v.length(2, 50), v.name_text)
    last_name = v.required_string(v.length(2, 50), v.name_text)
    email = v.required_email()
    password = v.required_string(v.strong_password, load_only=True)
    birth_date = v.required_date(v.birth_date)
    gender = v.required_string(v.one_of(Gender.ALL))
    country = v.required_string(v.length(2, 60), v.name_text)
    street = v.required_string(v.length(2, 100))
    street_number = v.required_string(v.street_number)

    @pre_load
    def normalize_email(self, data, **kwargs):
        if isinstance(data, dict) and isinstance(data.get("email"), str):
            data["email"] = data["email"].strip().lower()
        return data


class LoginSchema(TrimmedSchema):
    email = v.required_email()
    password = v.required_string(v.length(1, 64), load_only=True)

    @pre_load
    def normalize_email(self, data, **kwargs):
        if isinstance(data, dict) and isinstance(data.get("email"), str):
            data["email"] = data["email"].strip().lower()
        return data
