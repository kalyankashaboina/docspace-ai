import unittest

from app.auth.state import is_valid_oauth_state


class OAuthStateTests(unittest.TestCase):
    def test_matching_cookie_state_is_valid(self) -> None:
        self.assertTrue(is_valid_oauth_state("state-token", "state-token"))

    def test_mismatched_cookie_state_is_invalid(self) -> None:
        self.assertFalse(is_valid_oauth_state("callback-token", "cookie-token"))

    def test_missing_cookie_state_is_invalid(self) -> None:
        self.assertFalse(is_valid_oauth_state("state-token", None))


if __name__ == "__main__":
    unittest.main()
