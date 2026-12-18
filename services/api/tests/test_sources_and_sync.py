"""Phase 1 acceptance: source registry, GAAC discovery, idempotent ingestion, sync logs, triage."""

import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_feed_client
from app.connectors.youtube_feed import (
    DiscoveredVideo,
    PermanentConnectorError,
    TransientConnectorError,
    parse_feed,
)
from app.models.content import ContentItem
from app.models.governance import AuditEvent

Headers = Callable[..., dict[str, str]]
CHANNEL = "UCAAAAAAAAAAAAAAAAAAAAAA"
FEED = (Path(__file__).parent / "fixtures" / "youtube" / "channel_feed.xml").read_bytes()


class FakeFeed:
    def __init__(self, videos: list[DiscoveredVideo] | None = None, error: Exception | None = None):
        self.videos = videos if videos is not None else parse_feed(FEED)
        self.error = error
        self.calls: list[str] = []

    def fetch_channel_videos(self, channel_id: str) -> list[DiscoveredVideo]:
        self.calls.append(channel_id)
        if self.error:
            raise self.error
        return list(self.videos)


@pytest.fixture
def admin(auth_headers: Headers) -> dict[str, str]:
    return auth_headers("administrator")


@pytest.fixture
def feed(client: TestClient) -> FakeFeed:
    fake = FakeFeed()
    client.app.dependency_overrides[get_feed_client] = lambda: fake  # type: ignore[attr-defined]
    return fake


def _create_source(client: TestClient, admin: dict[str, str], **overrides: Any) -> dict[str, Any]:
    inst = client.post(
        "/api/v1/institutions",
        headers=admin,
        json={"name": f"FICTIONAL Institution {uuid.uuid4().hex[:6]}", "country": "BR"},
    )
    assert inst.status_code == 201, inst.text
    body = {
        "institution_id": inst.json()["id"],
        "name": "FICTIONAL GAAC channel",
        "source_type": "youtube",
        "source_url": f"https://www.youtube.com/channel/{CHANNEL}",
        "external_source_id": CHANNEL,
        "content_types": ["committee_transcript"],
        "is_active": True,
        **overrides,
    }
    resp = client.post("/api/v1/sources", headers=admin, json=body)
    assert resp.status_code == 201, resp.text
    created: dict[str, Any] = resp.json()
    return created


def _sync(client: TestClient, admin: dict[str, str], source_id: str) -> dict[str, Any]:
    resp = client.post(f"/api/v1/sources/{source_id}/sync", headers=admin)
    assert resp.status_code == 200, resp.text
    log: dict[str, Any] = resp.json()
    return log


# --- registry --------------------------------------------------------------------------


def test_admin_configures_source_without_code_changes(
    client: TestClient, admin: dict[str, str], db_session: Session
) -> None:
    src = _create_source(client, admin, is_active=False)
    assert src["is_active"] is False
    assert src["scope_config"]["discovery"] == "youtube_feed"
    assert src["scope_config"]["default_content_type"] == "committee_transcript"

    resp = client.patch(f"/api/v1/sources/{src['id']}", headers=admin, json={"is_active": True})
    assert resp.json()["is_active"] is True
    resp = client.patch(f"/api/v1/sources/{src['id']}", headers=admin, json={"is_active": False})
    assert resp.json()["is_active"] is False

    actions = db_session.scalars(select(AuditEvent.action).order_by(AuditEvent.occurred_at)).all()
    assert actions[-4:] == ["institution.created", "source.created", "source.activated", "source.deactivated"]
    listed = client.get("/api/v1/sources", headers=admin).json()
    assert listed["total"] == 1


@pytest.mark.parametrize(
    "overrides",
    [
        {"external_source_id": "@XP_Oficial"},
        {"external_source_id": None},
        {"source_url": "http://youtube.com/channel/" + CHANNEL},
        {"source_url": "https://evil.example/@XP_Oficial"},
        {"scope_config": {"unknown_key": True}},
        {"priority": 9},
    ],
)
def test_invalid_youtube_source_is_rejected(
    client: TestClient, admin: dict[str, str], overrides: dict[str, Any]
) -> None:
    inst = client.post("/api/v1/institutions", headers=admin, json={"name": "FICTIONAL Bank"}).json()
    body = {
        "institution_id": inst["id"],
        "name": "x",
        "source_type": "youtube",
        "source_url": f"https://www.youtube.com/channel/{CHANNEL}",
        "external_source_id": CHANNEL,
        **overrides,
    }
    assert client.post("/api/v1/sources", headers=admin, json=body).status_code == 422


def test_patch_cannot_make_source_invalid(client: TestClient, admin: dict[str, str]) -> None:
    src = _create_source(client, admin)
    resp = client.patch(f"/api/v1/sources/{src['id']}", headers=admin, json={"external_source_id": "bad"})
    assert resp.status_code == 422


def test_duplicate_institution_and_source_conflict(client: TestClient, admin: dict[str, str]) -> None:
    src = _create_source(client, admin)
    inst = client.get(f"/api/v1/institutions/{src['institution_id']}", headers=admin).json()
    assert client.post("/api/v1/institutions", headers=admin, json={"name": inst["name"]}).status_code == 409
    dup = {k: src[k] for k in ("institution_id", "name", "source_type", "source_url", "external_source_id")}
    assert client.post("/api/v1/sources", headers=admin, json=dup).status_code == 409


# --- sync ------------------------------------------------------------------------------


def test_sync_discovers_classifies_and_logs_counts(
    client: TestClient, admin: dict[str, str], feed: FakeFeed, db_session: Session
) -> None:
    src = _create_source(client, admin)
    log = _sync(client, admin, src["id"])
    assert feed.calls == [CHANNEL]
    assert log["status"] == "success"
    assert (log["items_discovered"], log["items_new"], log["items_updated"], log["items_skipped"],
            log["items_failed"]) == (4, 3, 0, 1, 0)  # fmt: skip
    assert log["metadata"]["new_by_relevance"] == {"relevant": 1, "irrelevant": 1, "uncertain": 1}
    assert log["metadata"]["issues"] == [
        {"video_id": "bad", "outcome": "skipped", "note": "invalid video id"}
    ]

    items = {i.external_id: i for i in db_session.scalars(select(ContentItem)).all()}
    gaac, morning, unsure = items["fictGAAC001"], items["fictMORN001"], items["fictUNCE001"]
    assert gaac.canonical_url == "https://www.youtube.com/watch?v=fictGAAC001"
    assert (gaac.relevance_status, gaac.ingestion_status, gaac.content_type) == (
        "relevant", "captured", "committee_transcript",
    )  # fmt: skip
    assert gaac.classifier_version == "gaac-rules-1.2"
    assert "Strong GAAC signal" in (gaac.relevance_reason or "")
    assert gaac.relevance_signals and gaac.original_metadata["video_id"] == "fictGAAC001"
    # Generic XP macro content is not treated as GAAC and is not captured for processing.
    assert (morning.relevance_status, morning.ingestion_status, morning.content_type) == (
        "irrelevant", "discovered", "other",
    )  # fmt: skip
    assert (unsure.relevance_status, unsure.ingestion_status) == ("uncertain", "discovered")

    src_after = client.get(f"/api/v1/sources/{src['id']}", headers=admin).json()
    assert src_after["last_synced_at"] is not None


MISSING_ID_FEED = f"""<?xml version="1.0" encoding="UTF-8"?>
<!-- FICTIONAL TEST FEED: one valid entry, one without a yt:videoId element, one with an empty one. -->
<feed xmlns:yt="http://www.youtube.com/xml/schemas/2015" xmlns:media="http://search.yahoo.com/mrss/"
      xmlns="http://www.w3.org/2005/Atom">
 <entry>
  <yt:videoId>fictGAAC002</yt:videoId><yt:channelId>{CHANNEL}</yt:channelId>
  <title>Comitê de Alocação Global | Abril 2099 (FICTIONAL)</title>
  <published>2099-04-10T15:00:00+00:00</published>
 </entry>
 <entry>
  <yt:channelId>{CHANNEL}</yt:channelId>
  <title>Entry without any yt:videoId element (FICTIONAL)</title>
 </entry>
 <entry>
  <yt:videoId>  </yt:videoId><yt:channelId>{CHANNEL}</yt:channelId>
  <title>Entry with an empty yt:videoId (FICTIONAL)</title>
 </entry>
</feed>""".encode()


def test_entries_without_video_id_are_counted_as_discovered_and_skipped(
    client: TestClient, admin: dict[str, str], feed: FakeFeed, db_session: Session
) -> None:
    """Every feed entry is accounted for: discovered = new + updated + skipped + failed."""
    feed.videos = parse_feed(MISSING_ID_FEED)
    src = _create_source(client, admin)
    log = _sync(client, admin, src["id"])
    assert log["status"] == "success"
    assert (log["items_discovered"], log["items_new"], log["items_updated"], log["items_skipped"],
            log["items_failed"]) == (3, 1, 0, 2, 0)  # fmt: skip
    assert log["items_discovered"] == (
        log["items_new"] + log["items_updated"] + log["items_skipped"] + log["items_failed"]
    )
    assert log["metadata"]["issues"] == [
        {"video_id": "", "outcome": "skipped", "note": "missing video id"},
        {"video_id": "", "outcome": "skipped", "note": "missing video id"},
    ]
    assert [i.external_id for i in db_session.scalars(select(ContentItem)).all()] == ["fictGAAC002"]

    # Mixed with the main fixture (invalid id "bad"): the aggregate counters still add up.
    feed.videos = parse_feed(FEED) + parse_feed(MISSING_ID_FEED)
    again = _sync(client, admin, src["id"])
    assert (again["items_discovered"], again["items_new"], again["items_skipped"], again["items_failed"]) == (
        7, 3, 4, 0,
    )  # fmt: skip
    notes = sorted(i["note"] for i in again["metadata"]["issues"])
    assert notes == ["invalid video id", "missing video id", "missing video id"]


def test_rerun_is_idempotent_and_preserves_original_capture(
    client: TestClient, admin: dict[str, str], feed: FakeFeed, db_session: Session
) -> None:
    src = _create_source(client, admin)
    _sync(client, admin, src["id"])
    second = _sync(client, admin, src["id"])
    assert (second["items_new"], second["items_updated"], second["items_skipped"]) == (0, 0, 4)
    assert db_session.scalar(select(func.count()).select_from(ContentItem)) == 3

    v = feed.videos[0]
    feed.videos[0] = DiscoveredVideo(
        video_id=v.video_id, channel_id=v.channel_id, title=v.title + " [editado]", description=v.description,
        published_at=v.published_at, updated_at=v.updated_at, author_name=v.author_name,
        raw={**v.raw, "title": v.title + " [editado]"},
    )  # fmt: skip
    third = _sync(client, admin, src["id"])
    assert (third["items_new"], third["items_updated"]) == (0, 1)
    db_session.expire_all()
    item = db_session.scalars(select(ContentItem).where(ContentItem.external_id == v.video_id)).one()
    assert item.original_metadata["title"] == v.title  # first capture untouched
    assert item.metadata_["title"].endswith("[editado]")
    assert item.title == v.title
    assert item.relevance_status == "relevant"  # no silent re-classification
    assert db_session.scalar(select(func.count()).select_from(ContentItem)) == 3


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("thumbnail_url", "https://i.ytimg.example/fictGAAC001-v2.jpg"),
        ("updated", "2099-03-11T09:00:00+00:00"),
    ],
)
def test_non_text_metadata_change_updates_latest_metadata_only(
    client: TestClient, admin: dict[str, str], feed: FakeFeed, db_session: Session, field: str, value: str
) -> None:
    """Regression (Phase 1 review): a change in any feed field, not only title/description,
    refreshes metadata_; original_metadata, title and classification stay immutable."""
    src = _create_source(client, admin)
    _sync(client, admin, src["id"])
    v = feed.videos[0]
    assert v.raw[field] != value
    feed.videos[0] = DiscoveredVideo(
        video_id=v.video_id, channel_id=v.channel_id, title=v.title, description=v.description,
        published_at=v.published_at, updated_at=v.updated_at, author_name=v.author_name,
        raw={**v.raw, field: value},
    )  # fmt: skip
    second = _sync(client, admin, src["id"])
    assert (second["items_discovered"], second["items_new"], second["items_updated"], second["items_skipped"],
            second["items_failed"]) == (4, 0, 1, 3, 0)  # fmt: skip
    db_session.expire_all()
    item = db_session.scalars(select(ContentItem).where(ContentItem.external_id == v.video_id)).one()
    assert item.metadata_[field] == value
    assert item.original_metadata[field] == v.raw[field]
    assert item.original_metadata == dict(v.raw)
    assert (item.title, item.relevance_status, item.classifier_version) == (
        v.title, "relevant", "gaac-rules-1.2",
    )  # fmt: skip
    third = _sync(client, admin, src["id"])  # same payload again: nothing to update
    assert (third["items_new"], third["items_updated"], third["items_skipped"]) == (0, 0, 4)
    assert db_session.scalar(select(func.count()).select_from(ContentItem)) == 3


def test_one_failing_item_does_not_stop_the_sync(
    client: TestClient, admin: dict[str, str], feed: FakeFeed, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.services import source_sync

    real = source_sync.classify

    def flaky(title: str | None, *args: Any, **kwargs: Any) -> Any:
        if title and "COPOM" in title:
            raise RuntimeError("boom")
        return real(title, *args, **kwargs)

    monkeypatch.setattr(source_sync, "classify", flaky)
    src = _create_source(client, admin)
    log = _sync(client, admin, src["id"])
    assert log["status"] == "partial"
    assert (log["items_new"], log["items_failed"]) == (2, 1)
    assert {"video_id": "fictMORN001", "outcome": "failed", "error": "RuntimeError"} in log["metadata"][
        "issues"
    ]

    monkeypatch.setattr(source_sync, "classify", real)
    retry = _sync(client, admin, src["id"])  # the failed item is picked up on the next run
    assert (retry["items_new"], retry["items_failed"], retry["status"]) == (1, 0, "success")


def test_entries_from_another_channel_are_skipped(
    client: TestClient, admin: dict[str, str], feed: FakeFeed
) -> None:
    v = feed.videos[0]
    feed.videos = [
        DiscoveredVideo(v.video_id, "UCBBBBBBBBBBBBBBBBBBBBBB", v.title, None, None, None, None, v.raw)
    ]
    log = _sync(client, admin, _create_source(client, admin)["id"])
    assert (log["items_new"], log["items_skipped"]) == (0, 1)


@pytest.mark.parametrize(
    ("error", "code", "retryable"),
    [
        (TransientConnectorError("Feed returned HTTP 503"), "transient_connector_error", True),
        (PermanentConnectorError("Feed returned HTTP 404"), "permanent_connector_error", False),
    ],
)
def test_connector_failure_is_logged_not_raised(
    client: TestClient, admin: dict[str, str], feed: FakeFeed, error: Exception, code: str, retryable: bool
) -> None:
    feed.error = error
    log = _sync(client, admin, _create_source(client, admin)["id"])
    assert log["status"] == "failed"
    assert log["error_code"] == code
    assert log["metadata"] == {"retryable": retryable}
    runs = client.get("/api/v1/sync-runs", headers=admin).json()
    assert runs["total"] == 1 and runs["items"][0]["id"] == log["id"]


def test_inactive_source_cannot_be_synced(client: TestClient, admin: dict[str, str], feed: FakeFeed) -> None:
    src = _create_source(client, admin, is_active=False)
    assert client.post(f"/api/v1/sources/{src['id']}/sync", headers=admin).status_code == 409
    assert feed.calls == []


def test_celery_mode_enqueues_job(
    client: TestClient, admin: dict[str, str], feed: FakeFeed, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.core.config import get_settings
    from app.workers import tasks

    monkeypatch.setattr(get_settings(), "sync_execution_mode", "celery")
    sent: list[tuple[Any, ...]] = []

    class _Result:
        id = "task-123"

    def fake_delay(*a: Any) -> _Result:
        sent.append(a)
        return _Result()

    monkeypatch.setattr(tasks.sync_source_task, "delay", fake_delay)
    src = _create_source(client, admin)
    resp = client.post(f"/api/v1/sources/{src['id']}/sync", headers=admin)
    assert resp.status_code == 202
    assert resp.json() == {"status": "queued", "task_id": "task-123", "source_id": src["id"]}
    assert sent and sent[0][0] == src["id"]


def test_worker_task_runs_sync_and_retries_transient_errors(
    client: TestClient, admin: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.workers import tasks

    src = _create_source(client, admin)
    monkeypatch.setattr(tasks, "get_feed_client", lambda: FakeFeed())
    out = tasks.sync_source_task.run(src["id"])
    assert out["status"] == "success"
    assert tasks.sync_source_task.autoretry_for == (TransientConnectorError,)
    assert tasks.sync_source_task.max_retries == 3

    monkeypatch.setattr(tasks, "get_feed_client", lambda: FakeFeed(error=TransientConnectorError("x")))
    with pytest.raises(TransientConnectorError):
        tasks.sync_source_task.run(src["id"])  # autoretry wraps .run when executed by a worker


def test_scheduler_enqueues_only_active_daily_youtube_sources(
    client: TestClient, admin: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.workers import tasks
    from app.workers.celery_app import celery_app

    active = _create_source(client, admin)
    _create_source(client, admin, is_active=False)
    _create_source(client, admin, monitoring_frequency="manual")
    sent: list[str] = []
    monkeypatch.setattr(tasks.sync_source_task, "delay", lambda sid, *a: sent.append(sid))
    assert tasks.sync_all_active_sources.run() == [active["id"]]
    assert sent == [active["id"]]
    assert celery_app.conf.beat_schedule["daily-source-sync"]["task"] == "moi.sources.sync_all_active"


# --- triage ----------------------------------------------------------------------------


def test_uncertain_items_go_to_triage_and_humans_decide(
    client: TestClient, admin: dict[str, str], feed: FakeFeed, auth_headers: Headers, db_session: Session
) -> None:
    src = _create_source(client, admin)
    _sync(client, admin, src["id"])
    reviewer = auth_headers("reviewer")
    queue = client.get("/api/v1/triage", headers=reviewer).json()
    assert [i["external_id"] for i in queue["items"]] == ["fictUNCE001"]
    item_id = queue["items"][0]["id"]

    forbidden = client.post(
        f"/api/v1/content-items/{item_id}/triage",
        headers=auth_headers("committee_member"),
        json={"decision": "relevant", "reason": "x" * 5},
    )
    assert forbidden.status_code == 403

    resp = client.post(
        f"/api/v1/content-items/{item_id}/triage",
        headers=reviewer,
        json={"decision": "relevant", "reason": "FICTIONAL: confirmed as the monthly committee video"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert (body["relevance_status"], body["ingestion_status"], body["classifier_version"]) == (
        "relevant", "captured", "human-triage",
    )  # fmt: skip
    assert body["content_type"] == "committee_transcript"
    assert client.get("/api/v1/triage", headers=reviewer).json()["total"] == 0

    event = db_session.scalars(
        select(AuditEvent).where(AuditEvent.action == "content.relevance_triaged")
    ).one()
    assert event.details["before"]["relevance_status"] == "uncertain"
    assert event.details["before"]["classifier_version"] == "gaac-rules-1.2"


def test_content_listing_filters_and_detail(
    client: TestClient, admin: dict[str, str], feed: FakeFeed
) -> None:
    src = _create_source(client, admin)
    _sync(client, admin, src["id"])
    relevant = client.get("/api/v1/content-items?relevance_status=relevant", headers=admin).json()
    assert relevant["total"] == 1
    detail = client.get(f"/api/v1/content-items/{relevant['items'][0]['id']}", headers=admin).json()
    assert detail["original_metadata"]["adapter"] == "youtube_feed"
    assert client.get("/api/v1/content-items?limit=500", headers=admin).status_code == 422


# --- P3 canonical URL rule ---------------------------------------------------------------


def test_canonical_url_is_derived_from_video_id_only(
    client: TestClient, admin: dict[str, str], feed: FakeFeed, db_session: Session
) -> None:
    """Rule: canonical_url = https://www.youtube.com/watch?v=<video_id>. It is 1:1 with the
    external id, so UNIQUE (source_id, canonical_url) can never merge two distinct videos, and
    feed link variants (youtu.be, m.youtube.com, &t=, tracking params) are never used."""
    base = feed.videos[0]
    variants = {
        "vidAAAAAAA1": "https://youtu.be/vidAAAAAAA1?t=30",
        "vidAAAAAAA2": "https://m.youtube.com/watch?v=x",
    }
    feed.videos = [
        DiscoveredVideo(vid, base.channel_id, f"GAAC FICTIONAL {vid}", None, None, None, None,
                        {**base.raw, "video_id": vid, "link": link})
        for vid, link in variants.items()
    ]  # fmt: skip
    log = _sync(client, admin, _create_source(client, admin)["id"])
    assert log["items_new"] == 2
    urls = sorted(db_session.scalars(select(ContentItem.canonical_url)).all())
    assert urls == [
        "https://www.youtube.com/watch?v=vidAAAAAAA1",
        "https://www.youtube.com/watch?v=vidAAAAAAA2",
    ]


def test_same_canonical_url_with_another_external_id_is_rejected_by_the_database(
    client: TestClient, admin: dict[str, str], db_session: Session
) -> None:
    from sqlalchemy.exc import IntegrityError

    src = _create_source(client, admin)
    common = {"source_id": uuid.UUID(src["id"]), "canonical_url": "https://www.youtube.com/watch?v=vidBBBBBBB1",
              "title": "FICTIONAL", "content_type": "other", "content_format": "video"}  # fmt: skip
    db_session.add(ContentItem(external_id="vidBBBBBBB1", **common))
    db_session.commit()
    db_session.add(ContentItem(external_id="vidBBBBBBB2", **common))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()
