import secrets


def is_valid_oauth_state(state: str, cookie_state: str | None) -> bool:
    if cookie_state is None:
        return False

    return secrets.compare_digest(
        state.encode("utf-8"),
        cookie_state.encode("utf-8"),
    )
