from jsonschema import Draft202012Validator
from vng_api_common.validators import URNValidator

URN_SCHEMA = {
    "$schema": Draft202012Validator.META_SCHEMA["$id"],
    "title": "UrnSchema",
    "type": "array",
    "items": {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "urn": {
                "type": "string",
                "pattern": URNValidator.urn_pattern,
                "errorMessage": "'{value}' is geen geldige URN.",
            },
        },
        "required": ["urn"],
    },
    "uniqueItems": True,
}
