from __future__ import annotations

from .models import FormField, PhoneGroup
from .normalizer import normalize


def group_phone_fields(fields: list[FormField]) -> PhoneGroup:
    country_code = None
    number = None
    for field in fields:
        text = normalize(f"{field.question} {field.context}")
        if any(token in text for token in ("country code", "calling code", "dialing code", "dialling code", "isd")):
            country_code = field
        elif field.kind.value == "phone" or any(token in text for token in ("phone number", "mobile number", "telephone number", "mobile phone")):
            number = field
    return PhoneGroup(country_code=country_code, number=number)
