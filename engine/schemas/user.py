"""Validacija izmene profila i promene lozinke."""
from marshmallow import ValidationError, pre_load, validates_schema

from model.enums import Gender
from schemas import validators as v
from schemas.auth import TrimmedSchema


class ProfileUpdateSchema(TrimmedSchema):
    first_name = v.required_string(v.length(2, 50), v.name_text)
    last_name = v.required_string(v.length(2, 50), v.name_text)
    email = v.required_email()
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


class PasswordChangeSchema(TrimmedSchema):
    current_password = v.required_string(v.length(1, 64), load_only=True)
    new_password = v.required_string(v.strong_password, load_only=True)

    @validates_schema
    def different_password(self, data, **kwargs):
        if data.get("current_password") and data.get("current_password") == data.get("new_password"):
            raise ValidationError("Nova lozinka mora biti različita od trenutne.", "new_password")
