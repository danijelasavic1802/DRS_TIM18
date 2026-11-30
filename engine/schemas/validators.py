"""Zajednicki validatori i polja sa porukama na srpskom jeziku."""
import re
from datetime import date

from marshmallow import ValidationError, fields

REQUIRED_MSG = {"required": "Polje je obavezno.", "null": "Polje je obavezno."}

# Slova (ukljucujuci č, ć, š, đ, ž), razmak, crtica i apostrof izmedju reci
NAME_RE = re.compile(r"^[^\W\d_]+(?:[ '\-][^\W\d_]+)*$")
STREET_NUMBER_RE = re.compile(r"^(?:\d{1,4}[A-Za-z]?(?:/\d{1,4})?|bb|BB)$")
PASSWORD_LETTER_RE = re.compile(r"[^\W\d_]")
PASSWORD_DIGIT_RE = re.compile(r"\d")


def length(min_len, max_len):
    def _validate(value):
        if len(value) < min_len:
            raise ValidationError("Mora imati bar %d karaktera." % min_len)
        if len(value) > max_len:
            raise ValidationError("Može imati najviše %d karaktera." % max_len)
    return _validate


def name_text(value):
    if not NAME_RE.match(value):
        raise ValidationError("Dozvoljena su samo slova, razmak i crtica.")


def street_number(value):
    if not STREET_NUMBER_RE.match(value):
        raise ValidationError("Unesite ispravan broj (npr. 12, 12a, 12/3 ili bb).")


def strong_password(value):
    if len(value) < 8:
        raise ValidationError("Lozinka mora imati bar 8 karaktera.")
    if len(value) > 64:
        raise ValidationError("Lozinka može imati najviše 64 karaktera.")
    if not PASSWORD_LETTER_RE.search(value) or not PASSWORD_DIGIT_RE.search(value):
        raise ValidationError("Lozinka mora sadržati bar jedno slovo i bar jednu cifru.")


def birth_date(value):
    today = date.today()
    if value > today:
        raise ValidationError("Datum rođenja ne može biti u budućnosti.")
    if value.year < 1900:
        raise ValidationError("Unesite ispravan datum rođenja.")


def one_of(choices):
    def _validate(value):
        if value not in choices:
            raise ValidationError("Neispravna vrednost.")
    return _validate


def required_string(*validators, **kwargs):
    return fields.String(required=True, error_messages=dict(REQUIRED_MSG, invalid="Neispravan tekst."),
                         validate=list(validators), **kwargs)


def required_email():
    return fields.Email(required=True, error_messages=dict(REQUIRED_MSG, invalid="Neispravna email adresa."),
                        validate=[length(5, 120)])


def required_date(*validators):
    return fields.Date(required=True,
                       error_messages=dict(REQUIRED_MSG, invalid="Neispravan datum (format GGGG-MM-DD)."),
                       validate=list(validators))
