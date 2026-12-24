"""One-shot Comelit discovery. No door, camera, or event commands.

Authentication adapted from Comelit Intercom 0.3.5, MIT license.
Copyright (c) 2026 Jorge Pereira. See LICENSE.
"""
from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import secrets
from datetime import datetime, timezone
from urllib.parse import parse_qs, urlparse

import aiohttp

BASE_URL = 'https://api.comelitgroup.com'
CLIENT_ID = 'kgDV0WRlQcSF4jPsz887lOTPyVVtP7Oh'
REDIRECT_URI = 'https://app.comelitgroup.com/oauth_redirect/comelit'
AUTH = "/o-auth-2/auth"
TOKEN = "/o-auth-2/token"
DISCOVERY = "/servicerest/devicecom/endpoints/discovery"
ALLOWED = {("POST", AUTH), ("POST", TOKEN), ("GET", DISCOVERY)}
KNOWN_CAPABILITIES = ("RTCSessionController", "PowerController", "DoorbellEventSource")
KNOWN_CATEGORIES = ("CAMERA", "DOOR", "SMARTLOCK", "DOORBELL")
MAX_BODY = 2 * 1024 * 1024

class ProbeError(Exception):
    """Safe error message; never contains response data."""
    key = "cannot_connect"

class AuthError(ProbeError):
    key = "invalid_auth"

class ResponseError(ProbeError):
    key = "invalid_response"

async def _request(session, method, path, **kwargs):
    if (method, path) not in ALLOWED:
        raise ProbeError("Request not permitted by this test")
    try:
        async with session.request(
            method, BASE_URL + path, allow_redirects=False, ssl=True,
            timeout=aiohttp.ClientTimeout(total=25), **kwargs
        ) as response:
            if path == AUTH and response.status in (301, 302, 303, 307, 308):
                return {"location": response.headers.get("Location", "")}
            if response.status in (401, 403) or (
                response.status == 400 and path in (AUTH, TOKEN)
            ):
                raise AuthError("Authorization rejected")
            if not 200 <= response.status < 300:
                raise ProbeError(f"Comelit HTTP {response.status}")
            body = bytearray()
            async for chunk in response.content.iter_chunked(16384):
                body.extend(chunk)
                if len(body) > MAX_BODY:
                    raise ResponseError("Response too large")
            try:
                return json.loads(body)
            except (ValueError, UnicodeError):
                raise ResponseError("Invalid response") from None
    except (aiohttp.ClientError, TimeoutError, ValueError):
        raise ProbeError("Connection failed") from None

def summarize(data):
    """Keep only fixed capability/category names, counts and ordinal indices."""
    if not isinstance(data, list) or len(data) > 500:
        raise ResponseError("Invalid discovery response")
    rows = []
    for i, item in enumerate(data, 1):
        if not isinstance(item, dict) or not isinstance(item.get("endpointId"), str):
            raise ResponseError("Invalid endpoint")
        caps = item.get("capabilities", [])
        cats = item.get("displayCategories", [])
        if not all(
            isinstance(xs, list) and all(isinstance(x, str) for x in xs)
            for xs in (caps, cats)
        ):
            raise ResponseError("Invalid capabilities or categories")
        rows.append({
            "endpoint": i,
            "capabilities": [x for x in KNOWN_CAPABILITIES if x in caps],
            "categories": [x for x in KNOWN_CATEGORIES if x in cats],
            "other_capability_count": len(set(caps) - set(KNOWN_CAPABILITIES)),
            "other_category_count": len(set(cats) - set(KNOWN_CATEGORIES)),
        })
    return {
        "endpoint_count": len(rows),
        "camera_count": sum("RTCSessionController" in r["capabilities"] for r in rows),
        "power_count": sum("PowerController" in r["capabilities"] for r in rows),
        "doorbell_count": sum("DoorbellEventSource" in r["capabilities"] for r in rows),
        "endpoints": rows,
    }

async def _discover(session, email, password):
    verifier = secrets.token_urlsafe(32)
    challenge = base64.urlsafe_b64encode(
        hashlib.sha256(verifier.encode()).digest()
    ).decode().rstrip("=")
    state = secrets.token_urlsafe(16)
    auth = await _request(
        session, "POST", AUTH,
        json={
            "username": email, "password": password, "responseType": "code",
            "clientId": CLIENT_ID, "redirectUri": REDIRECT_URI, "scope": "all",
            "state": state, "codeChallenge": challenge,
            "codeChallengeMethod": "S256",
        },
    )
    location = auth.get("location") if isinstance(auth, dict) else None
    if not isinstance(location, str):
        raise AuthError("No authorization code returned")
    try:
        parsed = urlparse(location)
        expected = urlparse(REDIRECT_URI)
        query = parse_qs(parsed.query)
    except ValueError:
        raise AuthError("Invalid authorization redirect") from None
    if (
        (parsed.scheme, parsed.netloc, parsed.path)
        != (expected.scheme, expected.netloc, expected.path)
        or query.get("state") != [state]
        or len(query.get("code", [])) != 1
    ):
        raise AuthError("Invalid authorization redirect")
    token_response = await _request(
        session, "POST", TOKEN,
        data={
            "grant_type": "authorization_code", "client_id": CLIENT_ID,
            "redirect_uri": REDIRECT_URI, "scope": "all",
            "code": query["code"][0], "code_verifier": verifier,
        },
    )
    token = token_response.get("access_token") if isinstance(token_response, dict) else None
    if not isinstance(token, str) or not token or any(c in token for c in "\r\n"):
        raise AuthError("No valid access token")
    data = await _request(
        session, "GET", DISCOVERY,
        headers={"Authorization": f"bearer {token}", "User-Agent": "okhttp/4.12.0"},
    )
    report = summarize(data)
    report["checked_at_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    return report

async def run_probe(email: str, password: str) -> dict:
    """Authenticate once, discover once, close session; no disk writes."""
    try:
        async with asyncio.timeout(80):
            async with aiohttp.ClientSession(trust_env=False) as session:
                return await _discover(session, email, password)
    except TimeoutError:
        raise ProbeError("Test timed out") from None
