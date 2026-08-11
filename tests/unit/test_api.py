"""Unit tests for the Sensus Analytics API client.

Every test here is self-contained: the aiohttp session is replaced with a
``MagicMock`` so no network calls or Home Assistant machinery are needed.
The ``hass`` fixture is intentionally absent from all signatures.

API flow confirmed from browser capture (my-spf.sensus-analytics.com):
  - Auth:  POST /j_spring_security_check  {j_username, j_password}
  - Data:  POST /account/details  {accountNumber, meterTypeByValue}
           POST /{commodity}/widget/byPage  {widgetIds:["usage"], deviceId, ...}
"""
from __future__ import annotations

import asyncio

import pytest
import yarl
from unittest.mock import AsyncMock, MagicMock, call

from custom_components.sensus_analytics.api import SensusApiClient, SensusApiError


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

BASE    = "https://my-spf.sensus-analytics.com"
CLIENT  = (BASE, "u", "p")  # (base_url, username, password) shorthand


def _make_auth_session(status: int, final_url: str) -> MagicMock:
    """Mock session whose POST response lands on *final_url* (login flow only)."""
    response = MagicMock()
    response.status = status
    response.url = yarl.URL(final_url)
    session = MagicMock()
    session.post = AsyncMock(return_value=response)
    return session


def _make_post_response(status: int, payload: object) -> MagicMock:
    """Return a mock POST response with the given status and JSON payload."""
    response = MagicMock()
    response.status = status
    response.raise_for_status = MagicMock()
    response.json = AsyncMock(return_value=payload)
    response.url = yarl.URL(BASE)
    return response


def _account_details_payload(device_ids: list[str], account_number: str = "16401901") -> dict:
    """Minimal /account/details response shape."""
    return {
        "operationSuccess": True,
        "account": {"accountNumber": account_number},
        "devices": {d: {"label": "House"} for d in device_ids},
        "deviceIdList": device_ids,
    }


def _usage_widget_payload(device_id: str, commodity: str, value: float, unit: str) -> dict:
    """Minimal /{commodity}/widget/byPage usage response shape."""
    return {
        "operationSuccess": True,
        "widgetList": [{
            "id": "usage",
            "data": {"summary": value, "from": unit, "deviceId": device_id},
            "commodity": commodity,
        }],
    }


# ---------------------------------------------------------------------------
# async_authenticate — success / failure / error paths
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_authenticate_success():
    """Redirect away from /login → True."""
    session = _make_auth_session(200, f"{BASE}/main.html")
    assert await SensusApiClient(BASE, "user", "pass", session).async_authenticate() is True


@pytest.mark.asyncio
async def test_authenticate_stays_on_login_page():
    """Staying on /login after POST → False."""
    session = _make_auth_session(200, f"{BASE}/login.html")
    assert await SensusApiClient(BASE, "user", "wrong", session).async_authenticate() is False


@pytest.mark.asyncio
async def test_authenticate_connection_error():
    """Network error is caught and returns False without propagating."""
    session = MagicMock()
    session.post = AsyncMock(side_effect=OSError("connection refused"))
    assert await SensusApiClient(BASE, "u", "p", session).async_authenticate() is False


@pytest.mark.asyncio
async def test_authenticate_timeout_returns_false():
    """Timeout during login is caught and returns False."""
    session = MagicMock()
    session.post = AsyncMock(side_effect=asyncio.TimeoutError())
    assert await SensusApiClient(BASE, "u", "p", session).async_authenticate() is False


# ---------------------------------------------------------------------------
# async_authenticate — payload & endpoint contract
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_authenticate_posts_to_correct_endpoint():
    """POST must target /j_spring_security_check (confirmed from browser capture)."""
    session = _make_auth_session(200, f"{BASE}/main.html")
    await SensusApiClient(BASE, "u", "p", session).async_authenticate()

    posted_url: str = session.post.call_args[0][0]
    assert posted_url == f"{BASE}/j_spring_security_check"


@pytest.mark.asyncio
async def test_authenticate_payload_fields():
    """POST body must carry j_username and j_password (Spring Security field names)."""
    session = _make_auth_session(200, f"{BASE}/main.html")
    await SensusApiClient(BASE, "myuser", "mypass", session).async_authenticate()

    payload: dict = session.post.call_args.kwargs["data"]
    assert payload["j_username"] == "myuser"
    assert payload["j_password"] == "mypass"
    assert "rememberMe" not in payload  # not sent by the portal


@pytest.mark.asyncio
async def test_authenticate_session_is_shared():
    """The same session instance is used for auth and data calls (cookie sharing)."""
    session = _make_auth_session(200, f"{BASE}/main.html")
    client = SensusApiClient(BASE, "u", "p", session)
    assert client._session is session
    await client.async_authenticate()
    assert session.post.call_count == 1


# ---------------------------------------------------------------------------
# async_get_data — happy path
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_get_data_returns_all_meters():
    """async_get_data fetches account/details then usage widget per device/commodity."""
    water_details  = _account_details_payload(["93799790", "92871681"])
    electric_details = _account_details_payload(["1N6040028599"])
    water_culinary = _usage_widget_payload("93799790",  "water",    2819.0, "GAL")
    water_yard     = _usage_widget_payload("92871681",  "water",    5730.0, "GAL")
    electric       = _usage_widget_payload("1N6040028599", "electric", 1362.0, "KWH")

    # POST responses in call order: account/details(water), byPage×2, account/details(electric), byPage×1
    session = MagicMock()
    session.post = AsyncMock(side_effect=[
        _make_post_response(200, water_details),
        _make_post_response(200, water_culinary),
        _make_post_response(200, water_yard),
        _make_post_response(200, electric_details),
        _make_post_response(200, electric),
    ])

    result = await SensusApiClient(BASE, "u", "p", session).async_get_data()

    assert len(result) == 3
    meter_ids = {m["meter_id"] for m in result}
    assert meter_ids == {"93799790", "92871681", "1N6040028599"}


@pytest.mark.asyncio
async def test_get_data_meter_fields():
    """Each meter dict has meter_id, service_type, reading, unit, commodity, label."""
    details = _account_details_payload(["93799790"])
    widget  = _usage_widget_payload("93799790", "water", 2819.0, "GAL")

    session = MagicMock()
    # water commodity: account/details + byPage; electric: account/details returns no devices
    session.post = AsyncMock(side_effect=[
        _make_post_response(200, details),
        _make_post_response(200, widget),
        _make_post_response(200, _account_details_payload([])),
    ])

    result = await SensusApiClient(BASE, "u", "p", session).async_get_data()
    assert len(result) == 1
    meter = result[0]
    assert meter["meter_id"]     == "93799790"
    assert meter["service_type"] == "Water"
    assert meter["reading"]      == 2819.0
    assert meter["unit"]         == "GAL"
    assert meter["commodity"]    == "water"


@pytest.mark.asyncio
async def test_get_data_empty_when_no_devices():
    """If both commodities return no devices, result is an empty list."""
    empty = _account_details_payload([])
    session = MagicMock()
    session.post = AsyncMock(return_value=_make_post_response(200, empty))

    result = await SensusApiClient(BASE, "u", "p", session).async_get_data()
    assert result == []


# ---------------------------------------------------------------------------
# async_get_data — error paths
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_get_data_401_on_account_details_raises_auth_error():
    """HTTP 401 on /account/details raises SensusApiError signalling session expiry."""
    resp = _make_post_response(401, {})
    session = MagicMock()
    session.post = AsyncMock(return_value=resp)

    with pytest.raises(SensusApiError, match="Authentication expired"):
        await SensusApiClient(BASE, "u", "p", session).async_get_data()


@pytest.mark.asyncio
async def test_get_data_403_on_widget_raises_auth_error():
    """HTTP 403 on widget/byPage raises SensusApiError signalling session expiry."""
    details = _account_details_payload(["93799790"])
    widget_resp = _make_post_response(403, {})

    session = MagicMock()
    session.post = AsyncMock(side_effect=[
        _make_post_response(200, details),
        widget_resp,
    ])

    with pytest.raises(SensusApiError, match="Authentication expired"):
        await SensusApiClient(BASE, "u", "p", session).async_get_data()


@pytest.mark.asyncio
async def test_get_data_timeout_raises_api_error():
    """Timeout on /account/details raises SensusApiError."""
    session = MagicMock()
    session.post = AsyncMock(side_effect=asyncio.TimeoutError())

    with pytest.raises(SensusApiError, match="Timeout"):
        await SensusApiClient(BASE, "u", "p", session).async_get_data()
