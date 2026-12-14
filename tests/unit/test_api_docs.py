import unittest

from fastapi.testclient import TestClient

from main import app


class ApiDocsTests(unittest.TestCase):
    def test_swagger_ui_and_openapi_schema_are_available(self) -> None:
        client = TestClient(app)
        docs_response = client.get("/docs")
        openapi_response = client.get("/openapi.json")
        client.close()

        self.assertEqual(docs_response.status_code, 200)
        self.assertIn("text/html", docs_response.headers["content-type"])
        self.assertIn("/openapi.json", docs_response.text)
        self.assertEqual(openapi_response.status_code, 200)
        self.assertIn("/health", openapi_response.json()["paths"])


if __name__ == "__main__":
    unittest.main()
