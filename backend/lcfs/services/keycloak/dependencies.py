from fastapi import HTTPException


def parse_external_username(user_token):
    identity_provider = user_token.get("identity_provider")
    if identity_provider == "idir":
        return user_token.get("idir_username", "").lower()
    elif identity_provider == "bceidbusiness":
        return user_token.get("bceid_username", "").lower()
    raise HTTPException(status_code=401, detail="Unknown or missing identity provider.")


BCEID_BUSINESS_GUID_MAX_LENGTH = 64
BCEID_BUSINESS_NAME_MAX_LENGTH = 500


def _clean_claim(value, max_length, upper=False):
    if not isinstance(value, str):
        return None
    value = value.strip()
    if upper:
        value = value.upper()
    return value[:max_length] or None


def parse_bceid_business(user_token):
    """
    Return the (business GUID, business name) claims of a BCeID business token.

    The GUID is stripped and upper-cased so it compares the same way however
    the identity provider formats it. Both values are cut to their column
    lengths so a malformed claim can never fail the login history insert.
    IDIR tokens, and tokens without the claims, return (None, None).
    """
    if user_token.get("identity_provider") != "bceidbusiness":
        return None, None
    return (
        _clean_claim(
            user_token.get("bceid_business_guid"),
            BCEID_BUSINESS_GUID_MAX_LENGTH,
            upper=True,
        ),
        _clean_claim(
            user_token.get("bceid_business_name"), BCEID_BUSINESS_NAME_MAX_LENGTH
        ),
    )
