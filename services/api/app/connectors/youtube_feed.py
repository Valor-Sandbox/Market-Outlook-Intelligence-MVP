"""YouTube discovery through the channel's public Atom feed (no API key).

Product-owner decision D2 (2026-12-18): no YouTube Data API key; the keyless feed is
acceptable even though it only lists the channel's ~15 most recent uploads. Consequence:
the daily sync must keep running, or a monthly GAAC video can fall out of the window.

Only public metadata is read. Nothing here downloads video, audio or captions.
"""

import logging
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Protocol
from xml.etree.ElementTree import Element

import httpx
from defusedxml import ElementTree as SafeET

logger = logging.getLogger(__name__)

CHANNEL_ID_RE = re.compile(r"^UC[A-Za-z0-9_-]{22}$")
VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
    "media": "http://search.yahoo.com/mrss/",
}
ADAPTER_NAME = "youtube_feed"


class ConnectorError(Exception):
    code = "connector_error"
    transient = False


class TransientConnectorError(ConnectorError):
    """Network trouble, timeouts, 429 or 5xx: safe to retry with backoff."""

    code = "transient_connector_error"
    transient = True


class PermanentConnectorError(ConnectorError):
    """Bad channel, 404, unparseable feed: retrying will not help; needs a human."""

    code = "permanent_connector_error"


@dataclass(frozen=True)
class DiscoveredVideo:
    video_id: str
    channel_id: str | None
    title: str
    description: str | None
    published_at: datetime | None
    updated_at: datetime | None
    author_name: str | None
    raw: Mapping[str, Any] = field(default_factory=dict)

    @property
    def canonical_url(self) -> str:
        return canonical_video_url(self.video_id)


def canonical_video_url(video_id: str) -> str:
    return f"https://www.youtube.com/watch?v={video_id}"


class YouTubeFeedClient(Protocol):
    def fetch_channel_videos(self, channel_id: str) -> list[DiscoveredVideo]: ...


def _text(el: Element, path: str) -> str | None:
    found = el.find(path, NS)
    return found.text if found is not None and found.text is not None else None


def _dt(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else None  # never invent a timezone


def parse_feed(xml: bytes | str) -> list[DiscoveredVideo]:
    """Parse a YouTube channel Atom feed. Every entry is returned, including those with a
    missing or invalid video id (video_id is then "" or the raw value), so the sync counts
    them as discovered and reports them as skipped with a reason."""
    try:
        root = SafeET.fromstring(xml)
    except Exception as exc:  # defusedxml raises several parse/security error types
        raise PermanentConnectorError(f"Feed is not valid XML ({type(exc).__name__})") from exc
    if root.tag != f"{{{NS['atom']}}}feed":
        raise PermanentConnectorError("Document is not an Atom feed")
    videos: list[DiscoveredVideo] = []
    for entry in root.findall("atom:entry", NS):
        video_id = (_text(entry, "yt:videoId") or "").strip()
        title = (_text(entry, "atom:title") or "").strip()
        description = _text(entry, "media:group/media:description")
        raw = {
            "adapter": ADAPTER_NAME,
            "video_id": video_id,
            "channel_id": _text(entry, "yt:channelId"),
            "title": title,
            "description": description,
            "published": _text(entry, "atom:published"),
            "updated": _text(entry, "atom:updated"),
            "author_name": _text(entry, "atom:author/atom:name"),
            "author_uri": _text(entry, "atom:author/atom:uri"),
            "thumbnail_url": (
                thumb.get("url")
                if (thumb := entry.find("media:group/media:thumbnail", NS)) is not None
                else None
            ),
        }
        videos.append(
            DiscoveredVideo(
                video_id=video_id,
                channel_id=raw["channel_id"],
                title=title,
                description=description,
                published_at=_dt(raw["published"]),
                updated_at=_dt(raw["updated"]),
                author_name=raw["author_name"],
                raw=raw,
            )
        )
    return videos


class HttpYouTubeFeedClient:
    def __init__(self, base_url: str, timeout_seconds: float, transport: httpx.BaseTransport | None = None):
        self._base_url = base_url
        self._timeout = timeout_seconds
        self._transport = transport

    def fetch_channel_videos(self, channel_id: str) -> list[DiscoveredVideo]:
        if not CHANNEL_ID_RE.match(channel_id):
            raise PermanentConnectorError("Invalid YouTube channel id")
        try:
            with httpx.Client(
                timeout=self._timeout,
                transport=self._transport,
                headers={"User-Agent": "market-outlook-intelligence/0.1"},
                follow_redirects=True,
            ) as client:
                resp = client.get(self._base_url, params={"channel_id": channel_id})
        except httpx.HTTPError as exc:
            raise TransientConnectorError(f"Feed request failed ({type(exc).__name__})") from exc
        if resp.status_code == 429 or resp.status_code >= 500:
            raise TransientConnectorError(f"Feed returned HTTP {resp.status_code}")
        if resp.status_code != 200:
            raise PermanentConnectorError(f"Feed returned HTTP {resp.status_code}")
        return parse_feed(resp.content)
