"""Live validation of the public YouTube feed of the confirmed XP channel (no mocks).

This is a manual, opt-in external integration check. It is never run by CI, which keeps using
fixtures and mocks. It needs no credentials, API key or paid service, and reads only the public
Atom feed through the implemented connector (``HttpYouTubeFeedClient``). It never downloads video,
audio or captions.

Usage (from services/api, with network access to www.youtube.com):

    # 1. Fetch + classify only (no database needed)
    uv run python -m app.tools.live_feed_check

    # 2. Also persist into a LOCAL dev/test database and run the sync twice (idempotency)
    export DATABASE_URL=postgresql+psycopg://moi:moi@localhost:5432/moi
    uv run alembic upgrade head
    uv run python -m app.tools.live_feed_check --persist

    # In the Docker stack:
    docker compose run --rm api python -m app.tools.live_feed_check --persist

The report is JSON on stdout (and ``--output`` if given). It contains only the HTTP status, UTC
times, counts and public video metadata. No request/response headers, cookies or tokens are
recorded. If the network is blocked, it reports the failing stage (DNS, proxy/firewall, TLS,
timeout, HTTP) and exits with a non-zero status: a blocked call is never reported as a pass.
"""

import argparse
import json
import logging
import re
import socket
import sys
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlsplit

import httpx
from sqlalchemy import func, select

from app.connectors.youtube_feed import ConnectorError, DiscoveredVideo, HttpYouTubeFeedClient
from app.core.config import get_settings
from app.services.gaac_classifier import CLASSIFIER_VERSION, classify

XP_CHANNEL_ID = "UCf15n72n6pV0RK6-GOi1s1Q"  # confirmed by the product owner on 2026-12-18
REFERENCE_VIDEO_ID = "cl-REGQonsU"  # "Comitê de Alocação Global | Dezembro 2026", per the PO
INSTITUTION_NAME = "XP Investimentos"
SOURCE_NAME = "XP GAAC (YouTube)"


class HttpStatusRecorder(logging.Handler):
    """Captures the HTTP status that httpx itself logs for each request, so the connector runs
    exactly as in production (same transport, same proxy/TLS environment handling). Only the
    method, scheme/host/path, status and time are kept: no headers, cookies or bodies."""

    _LINE = re.compile(r'HTTP Request: (?P<method>\S+) (?P<url>\S+) "(?P<proto>\S+) (?P<status>\d{3})')

    def __init__(self) -> None:
        super().__init__(level=logging.INFO)
        self.responses: list[dict[str, Any]] = []

    def emit(self, record: logging.LogRecord) -> None:
        m = self._LINE.search(record.getMessage())
        if m:
            url = urlsplit(m["url"])
            self.responses.append(
                {
                    "method": m["method"],
                    "url": f"{url.scheme}://{url.hostname}{url.path}",
                    "status": int(m["status"]),
                    "at_utc": _now(),
                }
            )


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def diagnose(exc: BaseException, url: str) -> dict[str, Any]:
    """Best-effort description of where a failed request stopped. Never retries or bypasses."""
    host = urlsplit(url).hostname or ""
    chain: list[str] = []
    cur: BaseException | None = exc
    while cur is not None and len(chain) < 6:
        chain.append(f"{type(cur).__name__}: {str(cur)[:300]}")
        cur = cur.__cause__ or cur.__context__
    text = " | ".join(chain).lower()
    try:
        dns: Any = sorted({info[4][0] for info in socket.getaddrinfo(host, 443)})[:4]
    except OSError as dns_exc:
        dns = f"unresolved ({type(dns_exc).__name__})"
    if "proxy" in text or "403 forbidden" in text:
        stage = "proxy/firewall"
    elif "certificate" in text or "ssl" in text or "tls" in text:
        stage = "tls"
    elif "timeout" in text or "timed out" in text:
        stage = "timeout"
    elif "name or service not known" in text or "getaddrinfo" in text or "nodename" in text:
        stage = "dns"
    elif "http " in text:
        stage = "http"
    else:
        stage = "unknown"
    return {"stage": stage, "host": host, "local_dns": dns, "error_chain": chain}


def video_report(video: DiscoveredVideo) -> dict[str, Any]:
    return {
        "video_id": video.video_id,
        "title": video.title,
        "published_at": _iso(video.published_at),
        "channel_id": video.channel_id,
    }


def fetch_and_classify(
    channel_id: str, reference_id: str, transport: httpx.BaseTransport | None
) -> dict[str, Any]:
    settings = get_settings()
    client = HttpYouTubeFeedClient(settings.youtube_feed_base_url, settings.http_timeout_seconds, transport)
    report: dict[str, Any] = {
        "started_at_utc": _now(),
        "feed_url": f"{settings.youtube_feed_base_url}?channel_id={channel_id}",
        "classifier_version": CLASSIFIER_VERSION,
    }
    recorder = HttpStatusRecorder()
    httpx_logger = logging.getLogger("httpx")
    previous_level = httpx_logger.level
    httpx_logger.addHandler(recorder)
    httpx_logger.setLevel(logging.INFO)
    try:
        videos = client.fetch_channel_videos(channel_id)
    except ConnectorError as exc:
        report.update(
            result="FAILED - feed not reachable; this is NOT a passed validation",
            connector_error=exc.code,
            http=recorder.responses,
            diagnosis=diagnose(exc, settings.youtube_feed_base_url),
        )
        return report
    finally:
        httpx_logger.removeHandler(recorder)
        httpx_logger.setLevel(previous_level)
    report["http"] = recorder.responses
    report["entries"] = len(videos)
    report["items"] = [video_report(v) for v in videos]
    ref = next((v for v in videos if v.video_id == reference_id), None)
    if ref is None:
        dates = [v.published_at for v in videos if v.published_at]
        report["reference"] = {
            "video_id": reference_id,
            "found": False,
            "oldest_entry_published_at": _iso(min(dates)) if dates else None,
            "note": "Not in the feed. Compare its publication date with the oldest entry to tell whether "
            "it left the ~15-entry window; check channel_ids above for a channel mismatch.",
        }
    else:
        result = classify(ref.title, ref.description)
        report["reference"] = {
            **video_report(ref),
            "found": True,
            "classification": {
                "status": result.status,
                "reason": result.reason,
                "version": result.version,
                "signals": [s.as_dict() for s in result.signals],
            },
        }
    report["classification_summary"] = {
        v.video_id: classify(v.title, v.description).status for v in videos if v.video_id
    }
    report["result"] = "FETCHED"
    return report


def persist_and_sync_twice(channel_id: str, reference_id: str) -> dict[str, Any]:
    """Register the source in a LOCAL database if absent (never changes an existing one) and
    run the real sync twice through the same code path as the API/worker."""
    from app.db.session import get_sessionmaker
    from app.models.content import ContentItem
    from app.models.registry import Institution, Source
    from app.schemas.registry import SourceScopeConfig
    from app.services.source_sync import run_sync

    settings = get_settings()
    out: dict[str, Any] = {}
    with get_sessionmaker()() as db:
        source = db.scalars(
            select(Source).where(Source.source_type == "youtube", Source.external_source_id == channel_id)
        ).first()
        if source is None:
            inst = db.scalars(select(Institution).where(Institution.name == INSTITUTION_NAME)).first()
            if inst is None:
                inst = Institution(name=INSTITUTION_NAME, country="BR")
                db.add(inst)
                db.flush()
            source = Source(
                institution_id=inst.id,
                name=SOURCE_NAME,
                source_type="youtube",
                source_url=f"https://www.youtube.com/channel/{channel_id}",
                external_source_id=channel_id,
                content_types=["committee_transcript"],
                scope_config=SourceScopeConfig().model_dump(),
                is_active=True,
            )
            db.add(source)
            db.commit()
            out["source"] = "created in local database"
        else:
            out["source"] = "already registered; left unchanged"
        out["source_id"] = str(source.id)

        runs: list[dict[str, Any]] = []
        for attempt in (1, 2):
            client = HttpYouTubeFeedClient(settings.youtube_feed_base_url, settings.http_timeout_seconds)
            try:
                log = run_sync(db, source.id, client)
            except ConnectorError as exc:
                runs.append({"run": attempt, "status": "failed", "error": exc.code})
                break
            run: dict[str, Any] = {
                "run": attempt,
                "status": log.status,
                "discovered": log.items_discovered,
                "new": log.items_new,
                "updated": log.items_updated,
                "skipped": log.items_skipped,
                "failed": log.items_failed,
                "new_by_relevance": (log.metadata_ or {}).get("new_by_relevance"),
                "issues": (log.metadata_ or {}).get("issues"),
            }
            runs.append(run)
        out["sync_runs"] = runs
        total = db.scalar(
            select(func.count()).select_from(ContentItem).where(ContentItem.source_id == source.id)
        )
        distinct = db.scalar(
            select(func.count(func.distinct(ContentItem.external_id))).where(
                ContentItem.source_id == source.id
            )
        )
        out["content_items_for_source"] = {"rows": total, "distinct_video_ids": distinct}
        item = db.scalars(
            select(ContentItem).where(
                ContentItem.source_id == source.id, ContentItem.external_id == reference_id
            )
        ).first()
        out["reference_record"] = (
            None
            if item is None
            else {
                "id": str(item.id),
                "external_id": item.external_id,
                "canonical_url": item.canonical_url,
                "title": item.title,
                "published_at": _iso(item.published_at),
                "relevance_status": item.relevance_status,
                "relevance_reason": item.relevance_reason,
                "classifier_version": item.classifier_version,
                "ingestion_status": item.ingestion_status,
                "content_type": item.content_type,
                "first_seen": _iso(item.created_at),
                "last_seen_at": _iso(item.last_seen_at),
            }
        )
    return out


def main(argv: list[str] | None = None, transport: httpx.BaseTransport | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0] if __doc__ else None)
    parser.add_argument("--channel-id", default=XP_CHANNEL_ID)
    parser.add_argument("--reference-video", default=REFERENCE_VIDEO_ID)
    parser.add_argument("--persist", action="store_true", help="also sync twice into the local DATABASE_URL")
    parser.add_argument("--output", help="also write the JSON report to this file")
    args = parser.parse_args(argv)

    report = fetch_and_classify(args.channel_id, args.reference_video, transport)
    if args.persist and report.get("result") == "FETCHED":
        report["persistence"] = persist_and_sync_twice(args.channel_id, args.reference_video)
    report["finished_at_utc"] = _now()
    text = json.dumps(report, ensure_ascii=False, indent=2)
    print(text)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    return 0 if report.get("result") == "FETCHED" else 2


if __name__ == "__main__":
    sys.exit(main())
