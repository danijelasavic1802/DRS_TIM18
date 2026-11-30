"""Konstante (dozvoljene vrednosti) koje se koriste u modelima i validaciji."""
from datetime import datetime, timezone


def utc_now():
    """Trenutno UTC vreme bez vremenske zone (MySQL DATETIME ne cuva zonu)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Role:
    PLANINAR = "PLANINAR"
    AUTOR = "AUTOR"
    ADMIN = "ADMIN"
    ALL = [PLANINAR, AUTOR, ADMIN]


class Gender:
    MUSKI = "M"
    ZENSKI = "Z"
    ALL = [MUSKI, ZENSKI]


class RoleRequestStatus:
    NA_CEKANJU = "NA_CEKANJU"
    ODOBREN = "ODOBREN"
    ODBIJEN = "ODBIJEN"
    ALL = [NA_CEKANJU, ODOBREN, ODBIJEN]


class TrailType:
    KRUZNA = "KRUZNA"
    JEDNOSMERNA = "JEDNOSMERNA"
    USPON_NA_VRH = "USPON_NA_VRH"
    GREBENSKA = "GREBENSKA"
    UZ_REKU = "UZ_REKU"
    ALL = [KRUZNA, JEDNOSMERNA, USPON_NA_VRH, GREBENSKA, UZ_REKU]


class Difficulty:
    LAKA = "LAKA"
    SREDNJA = "SREDNJA"
    ZAHTEVNA = "ZAHTEVNA"
    ALL = [LAKA, SREDNJA, ZAHTEVNA]


class Season:
    PROLECE = "PROLECE"
    LETO = "LETO"
    JESEN = "JESEN"
    ZIMA = "ZIMA"
    CELA_GODINA = "CELA_GODINA"
    ALL = [PROLECE, LETO, JESEN, ZIMA, CELA_GODINA]


class TimeOfDay:
    RANO_JUTRO = "RANO_JUTRO"
    JUTRO = "JUTRO"
    PODNE = "PODNE"
    POPODNE = "POPODNE"
    ALL = [RANO_JUTRO, JUTRO, PODNE, POPODNE]


class WeatherCondition:
    SUNCANO = "SUNCANO"
    OBLACNO = "OBLACNO"
    KISA = "KISA"
    SNEG = "SNEG"
    MAGLA = "MAGLA"
    ALL = [SUNCANO, OBLACNO, KISA, SNEG, MAGLA]


class NotificationType:
    ZAHTEV_ZA_ULOGU = "ZAHTEV_ZA_ULOGU"
    NOVI_PRELAZAK = "NOVI_PRELAZAK"
    NEVREME = "NEVREME"
    ALL = [ZAHTEV_ZA_ULOGU, NOVI_PRELAZAK, NEVREME]
