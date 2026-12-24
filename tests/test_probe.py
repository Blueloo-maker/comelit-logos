"""Offline unit tests. Run with python -m unittest discover -s tests -v."""
import asyncio
import base64
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest

API = Path(__file__).resolve().parents[1] / "custom_components/comelit_logos/api.py"
spec = importlib.util.spec_from_file_location("probe_api", API)
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)

class Content:
    def __init__(self, value):
        self.data = json.dumps(value).encode()

    async def iter_chunked(self, size):
        yield self.data

class Response:
    def __init__(self, status, value=None, location=""):
        self.status = status
        self.headers = {"Location": location}
        self.content = Content(value)

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        pass

class Session:
    def __init__(self, *, bad_state=False, bad_host=False, status=200):
        self.calls = []
        self.bad_state = bad_state
        self.bad_host = bad_host
        self.status = status
        self.challenge = None

    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        assert kwargs["allow_redirects"] is False
        assert kwargs["ssl"] is True
        if url == api.BASE_URL + api.AUTH:
            auth = kwargs["json"]
            self.challenge = auth["codeChallenge"]
            if self.status == 401:
                return Response(401, {"password": "do-not-export"})
            state = "invalid" if self.bad_state else auth["state"]
            redirect = "https://not-comelit.invalid/callback" if self.bad_host else api.REDIRECT_URI
            return Response(302, location=redirect + "?code=test_code&state=" + state)
        if url == api.BASE_URL + api.TOKEN:
            verifier = kwargs["data"]["code_verifier"]
            challenge = base64.urlsafe_b64encode(
                hashlib.sha256(verifier.encode()).digest()
            ).decode().rstrip("=")
            assert self.challenge == challenge
            return Response(200, {"access_token": "private-token", "refresh_token": "private-refresh"})
        if url == api.BASE_URL + api.DISCOVERY:
            assert kwargs["headers"]["Authorization"] == "bearer private-token"
            return Response(self.status, [
                {"endpointId": "private-id", "friendlyName": "private-name",
                 "capabilities": ["RTCSessionController", "private-unknown", "DoorbellEventSource"],
                 "displayCategories": ["CAMERA", "private-category"], "token": "private-token"},
                {"endpointId": "private-id-2", "capabilities": ["PowerController"],
                 "displayCategories": ["DOOR"]},
            ])
        raise AssertionError("Unexpected request")

class Tests(unittest.IsolatedAsyncioTestCase):
    async def test_report_and_requests(self):
        s = Session()
        report = await api._discover(s, "private-email", "private-password")
        self.assertEqual(report["endpoint_count"], 2)
        self.assertEqual(report["camera_count"], 1)
        self.assertEqual(report["doorbell_count"], 1)
        self.assertEqual(report["power_count"], 1)
        self.assertEqual(report["endpoints"][0]["other_capability_count"], 1)
        self.assertEqual(report["endpoints"][0]["other_category_count"], 1)
        self.assertNotIn("private-", json.dumps(report))
        self.assertEqual([(m, u) for m,u,_ in s.calls], [
            ("POST", api.BASE_URL + api.AUTH),
            ("POST", api.BASE_URL + api.TOKEN),
            ("GET", api.BASE_URL + api.DISCOVERY),
        ])

    async def test_wrong_state_stops_before_token(self):
        s = Session(bad_state=True)
        with self.assertRaises(api.AuthError):
            await api._discover(s, "x", "y")
        self.assertEqual(len(s.calls), 1)

    async def test_wrong_redirect_host_stops_before_token(self):
        s = Session(bad_host=True)
        with self.assertRaises(api.AuthError):
            await api._discover(s, "x", "y")
        self.assertEqual(len(s.calls), 1)

    async def test_unauthorized(self):
        s = Session(status=401)
        with self.assertRaises(api.AuthError) as err:
            await api._discover(s, "x", "y")
        self.assertNotIn("do-not-export", str(err.exception))
        self.assertEqual(len(s.calls), 1)

    async def test_no_physical_commands(self):
        s = Session()
        for method, path in [
            ("PUT", "/servicerest/devicecom/endpoint/x/power"),
            ("PUT", "/servicerest/devicecom/endpoint/x/rtc/offer"),
            ("GET", "https://other.invalid"),
            ("POST", api.DISCOVERY),
        ]:
            with self.assertRaises(api.ProbeError):
                await api._request(s, method, path)
        self.assertEqual(len(s.calls), 0)

    def test_empty_report(self):
        self.assertEqual(api.summarize([])["endpoint_count"], 0)

    def test_invalid_shapes(self):
        for bad in [{}, [None], [{"endpointId":"x", "capabilities": [3]}]]:
            with self.assertRaises(api.ResponseError):
                api.summarize(bad)

if __name__ == "__main__":
    unittest.main()
