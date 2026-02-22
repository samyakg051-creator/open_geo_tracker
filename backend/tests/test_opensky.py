import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, MagicMock, patch


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _make_state(icao="abc123", callsign="UAL123", country="US", lon=-118.25, lat=34.05,
                alt=10000.0, vel=250.0, heading=90.0):
    """Return a minimal OpenSky state vector list."""
    row = [None] * 17
    row[0] = icao
    row[1] = callsign
    row[2] = country
    row[5] = lon
    row[6] = lat
    row[7] = alt
    row[9] = vel
    row[10] = heading
    return row


# --------------------------------------------------------------------------- #
# Tests
# --------------------------------------------------------------------------- #
@pytest.mark.asyncio
async def test_fetch_aircraft_returns_list_on_valid_response():
    """Happy path: valid OpenSky response returns parsed aircraft list."""
    mock_response = MagicMock()
    mock_response.json.return_value = {"states": [_make_state()]}
    mock_response.raise_for_status = MagicMock()

    with patch("ingestion.opensky.httpx.AsyncClient") as MockClient:
        instance = MockClient.return_value.__aenter__.return_value
        instance.send = AsyncMock(return_value=mock_response)
        instance.build_request = MagicMock(return_value=MagicMock())

        from ingestion.opensky import fetch_aircraft
        result = await fetch_aircraft()

    assert isinstance(result, list)
    assert len(result) == 1
    assert result[0].callsign == "UAL123"
    assert result[0].latitude == 34.05
    assert result[0].longitude == -118.25


@pytest.mark.asyncio
async def test_fetch_aircraft_returns_empty_on_network_error():
    """Network failure should return empty list, not raise."""
    import httpx

    with patch("ingestion.opensky.httpx.AsyncClient") as MockClient:
        instance = MockClient.return_value.__aenter__.return_value
        instance.build_request = MagicMock(return_value=MagicMock())
        instance.send = AsyncMock(side_effect=httpx.TimeoutException("timeout"))

        from ingestion.opensky import fetch_aircraft
        result = await fetch_aircraft()

    assert result == []


@pytest.mark.asyncio
async def test_fetch_aircraft_skips_null_coordinates():
    """States with null lat or lon must be silently skipped."""
    states = [
        _make_state(lat=None),        # null lat
        _make_state(lon=None),        # null lon
        _make_state(lat=34.05, lon=-118.25),  # valid
    ]
    mock_response = MagicMock()
    mock_response.json.return_value = {"states": states}
    mock_response.raise_for_status = MagicMock()

    with patch("ingestion.opensky.httpx.AsyncClient") as MockClient:
        instance = MockClient.return_value.__aenter__.return_value
        instance.send = AsyncMock(return_value=mock_response)
        instance.build_request = MagicMock(return_value=MagicMock())

        from ingestion.opensky import fetch_aircraft
        result = await fetch_aircraft()

    assert len(result) == 1


@pytest.mark.asyncio
async def test_fetch_aircraft_returns_empty_on_empty_states():
    """An API response with no states should return an empty list."""
    mock_response = MagicMock()
    mock_response.json.return_value = {"states": []}
    mock_response.raise_for_status = MagicMock()

    with patch("ingestion.opensky.httpx.AsyncClient") as MockClient:
        instance = MockClient.return_value.__aenter__.return_value
        instance.send = AsyncMock(return_value=mock_response)
        instance.build_request = MagicMock(return_value=MagicMock())

        from ingestion.opensky import fetch_aircraft
        result = await fetch_aircraft()

    assert result == []
