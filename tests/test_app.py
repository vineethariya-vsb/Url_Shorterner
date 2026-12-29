import json, os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from app import handler


def call(method, path, body=None, headers=None):
    return handler({"requestContext": {"http": {"method": method}}, "rawPath": path,
                    "headers": headers or {}, "body": json.dumps(body) if body else None})


class ShortenerTest(unittest.TestCase):
    def test_create_redirect_stats(self):
        res = call("POST", "/api/links", {"url": "https://example.com"})
        self.assertEqual(res["statusCode"], 201)
        code = json.loads(res["body"])["code"]
        res = call("GET", "/" + code, headers={"user-agent": "iPhone Mobile",
                                               "cloudfront-viewer-country": "IN"})
        self.assertEqual(res["statusCode"], 302)
        self.assertEqual(res["headers"]["Location"], "https://example.com")
        data = json.loads(call("GET", "/api/stats/" + code)["body"])
        self.assertEqual((data["total"], data["by_device"], data["by_country"]),
                         (1, {"Mobile": 1}, {"IN": 1}))

    def test_rejects_bad_url(self):
        self.assertEqual(call("POST", "/api/links", {"url": "javascript:alert(1)"})["statusCode"], 400)

    def test_duplicate_alias(self):
        body = {"url": "https://example.com", "alias": "mylink"}
        self.assertEqual(call("POST", "/api/links", body)["statusCode"], 201)
        self.assertEqual(call("POST", "/api/links", body)["statusCode"], 409)

    def test_chat(self):
        os.environ.pop("ANTHROPIC_API_KEY", None)
        data = json.loads(call("POST", "/api/chat", {"question": "Why a 302 redirect?"})["body"])
        self.assertEqual(data["source"], "built-in")
        self.assertIn("302", data["answer"])
        self.assertEqual(call("POST", "/api/chat", {"question": ""})["statusCode"], 400)


if __name__ == "__main__":
    unittest.main()
