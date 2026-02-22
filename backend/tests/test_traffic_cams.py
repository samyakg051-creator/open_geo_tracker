import pytest
from unittest.mock import AsyncMock, MagicMock, patch


@pytest.mark.asyncio
async def test_capture_frame_returns_dict_on_success():
    """Happy path: valid camera response returns image dict."""
    mock_response = MagicMock()
    mock_response.content = b"\xff\xd8\xff"  # minimal JPEG magic bytes
    mock_response.raise_for_status = MagicMock()

    with patch("ingestion.traffic_cams.httpx.AsyncClient") as MockClient:
        instance = MockClient.return_value.__aenter__.return_value
        instance.get = AsyncMock(return_value=mock_response)

        from ingestion.traffic_cams import capture_frame
        result = await capture_frame("LA_405")

    assert result is not None
    assert "image_bytes" in result
    assert "lat" in result
    assert "lon" in result
    assert result["image_bytes"] == b"\xff\xd8\xff"
    assert result["lat"] == 33.9425
    assert result["lon"] == -118.4081


@pytest.mark.asyncio
async def test_capture_frame_returns_none_on_timeout():
    """Timeout should return None, not raise."""
    import httpx

    with patch("ingestion.traffic_cams.httpx.AsyncClient") as MockClient:
        instance = MockClient.return_value.__aenter__.return_value
        instance.get = AsyncMock(side_effect=httpx.TimeoutException("timeout"))

        from ingestion.traffic_cams import capture_frame
        result = await capture_frame("LA_405")

    assert result is None


@pytest.mark.asyncio
async def test_capture_frame_returns_none_on_http_error():
    """HTTP error status should return None."""
    import httpx

    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock(
        side_effect=httpx.HTTPStatusError("404", request=MagicMock(), response=MagicMock(status_code=404))
    )

    with patch("ingestion.traffic_cams.httpx.AsyncClient") as MockClient:
        instance = MockClient.return_value.__aenter__.return_value
        instance.get = AsyncMock(return_value=mock_response)

        from ingestion.traffic_cams import capture_frame
        result = await capture_frame("LA_405")

    assert result is None


@pytest.mark.asyncio
async def test_capture_frame_returns_none_for_unknown_camera():
    """Unknown camera_id should return None immediately."""
    from ingestion.traffic_cams import capture_frame
    result = await capture_frame("NONEXISTENT_CAM")
    assert result is None
