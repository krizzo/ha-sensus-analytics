"""Tests for Sensus Analytics API."""
import pytest
from custom_components.sensus_analytics.api import SensusApiClient


@pytest.mark.asyncio
async def test_api_authenticate_success(hass, aioclient_mock):
    """Test successful authentication."""
    # Fake a successful login redirect
    aioclient_mock.post(
        "https://my-spf.sensus-analytics.com/login.html",
        status=200,
        url="https://my-spf.sensus-analytics.com/dashboard"  # Redirected
    )

    client = SensusApiClient("spf", "user", "pass", aioclient_mock)
    assert await client.async_authenticate() is True


@pytest.mark.asyncio
async def test_api_authenticate_failure(hass, aioclient_mock):
    """Test failed authentication."""
    # Fake staying on the login page (failure)
    aioclient_mock.post(
        "https://my-spf.sensus-analytics.com/login.html",
        status=200,
        url="https://my-spf.sensus-analytics.com/login.html"
    )

    client = SensusApiClient("spf", "user", "wrong-pass", aioclient_mock)
    assert await client.async_authenticate() is False