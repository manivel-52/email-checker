ROLE_NAMES = {"info", "admin", "support", "sales"}


def check(email):
    local_part = email.split("@")[0].lower()
    if local_part in ROLE_NAMES:
        return ("risky", "Role-based email address")
    return None
