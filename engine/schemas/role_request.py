from schemas import validators as v
from schemas.auth import TrimmedSchema


class RejectRequestSchema(TrimmedSchema):
    reason = v.required_string(v.length(5, 500))
