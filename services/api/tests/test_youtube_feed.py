from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest

from app.connectors.youtube_feed import (
    HttpYouTubeFeedClient,
    PermanentConnectorError,
    TransientConnectorError,
    parse_feed,
)

FEED = (Path(__file__).parent / "fixtures" / "youtube" / "channel_feed.xml").read_bytes()
CHANNEL = "UCAAAAAAAAAAAAAAAAAAAAAA"


def test_parse_feed_extracts_metadata() -> None:
    videos = parse_feed(FEED)
    assert [v.video_id for v in videos] == ["fictGAAC001", "fictMORN001", "fictUNCE001", "bad"]
    gaac = videos[0]
    assert gaac.title.startswith("Comitê de Alocação Global")
    assert gaac.canonical_url == "https://www.youtube.com/watch?v=fictGAAC001"
    assert gaac.channel_id == CHANNEL
    assert gaac.published_at == datetime(2099, 3, 10, 15, 0, tzinfo=UTC)
    assert gaac.description and "FICTIONAL" in gaac.description
    assert gaac.raw["thumbnail_url"] == "https://i.ytimg.example/fictGAAC001.jpg"
    assert gaac.raw["adapter"] == "youtube_feed"


def test_entry_without_video_id_element_is_kept_for_the_caller_to_skip() -> None:
    xml = b"""<feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015">
    <entry><title>No yt:videoId element (FICTIONAL)</title></entry></feed>"""
    videos = parse_feed(xml)
    assert len(videos) == 1
    assert videos[0].video_id == ""
    assert videos[0].title == "No yt:videoId element (FICTIONAL)"


def test_missing_dates_are_none_not_invented() -> None:
    bad = parse_feed(FEED)[3]
    assert bad.updated_at is None
    assert bad.description is None


@pytest.mark.parametrize("doc", [b"not xml", b"<html><body>hi</body></html>"])
def test_invalid_documents_are_permanent_errors(doc: bytes) -> None:
    with pytest.raises(PermanentConnectorError):
        parse_feed(doc)


def test_entity_expansion_attacks_are_rejected() -> None:
    bomb = b"""<?xml version="1.0"?><!DOCTYPE lolz [<!ENTITY lol "lol"><!ENTITY lol2 "&lol;&lol;">]>
    <feed xmlns="http://www.w3.org/2005/Atom"><title>&lol2;</title></feed>"""
    with pytest.raises(PermanentConnectorError):
        parse_feed(bomb)


def _client(handler: httpx.MockTransport) -> HttpYouTubeFeedClient:
    return HttpYouTubeFeedClient("https://feeds.example/videos.xml", 5, transport=handler)


def test_http_client_sends_channel_id_and_parses() -> None:
    seen: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["channel_id"] = request.url.params["channel_id"]
        return httpx.Response(200, content=FEED)

    videos = _client(httpx.MockTransport(handler)).fetch_channel_videos(CHANNEL)
    assert seen["channel_id"] == CHANNEL
    assert len(videos) == 4


@pytest.mark.parametrize(("code", "exc"), [(500, TransientConnectorError), (503, TransientConnectorError),
                                           (429, TransientConnectorError), (404, PermanentConnectorError),
                                           (403, PermanentConnectorError)])  # fmt: skip
def test_http_errors_are_classified(code: int, exc: type[Exception]) -> None:
    client = _client(httpx.MockTransport(lambda r: httpx.Response(code)))
    with pytest.raises(exc):
        client.fetch_channel_videos(CHANNEL)


def test_network_errors_are_transient() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout("timeout", request=request)

    with pytest.raises(TransientConnectorError):
        _client(httpx.MockTransport(handler)).fetch_channel_videos(CHANNEL)


def test_invalid_channel_id_is_rejected_before_any_request() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("must not be called")

    with pytest.raises(PermanentConnectorError):
        _client(httpx.MockTransport(handler)).fetch_channel_videos("@XP_Oficial")
