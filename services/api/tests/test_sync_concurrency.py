"""Phase 1 review: concurrent syncs of the same source (scheduler + manual) are serialised.

Real PostgreSQL, separate sessions/connections and real threads. Feeds are FICTIONAL fixtures.
"""

import threading
import uuid
from collections import Counter
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_feed_client
from app.connectors.youtube_feed import DiscoveredVideo, parse_feed
from app.db.session import get_sessionmaker
from app.models.content import ContentItem
from app.models.registry import Institution, Source, SourceSyncLog
from app.services import source_sync
from app.services.source_sync import SyncAlreadyRunning, run_sync

CHANNEL = "UCAAAAAAAAAAAAAAAAAAAAAA"
FEED = (Path(__file__).parent / "fixtures" / "youtube" / "channel_feed.xml").read_bytes()


class StaticFeed:
    def fetch_channel_videos(self, channel_id: str) -> list[DiscoveredVideo]:
        return parse_feed(FEED)


class BlockingFeed:
    """Holds the HTTP 'call' open until released, so another sync can try to start meanwhile."""

    def __init__(self) -> None:
        self.entered = threading.Event()
        self.release = threading.Event()

    def fetch_channel_videos(self, channel_id: str) -> list[DiscoveredVideo]:
        self.entered.set()
        assert self.release.wait(10), "test did not release the feed"
        return parse_feed(FEED)


@pytest.fixture
def source_id(db_session: Session) -> uuid.UUID:
    inst = Institution(name=f"FICTIONAL Institution {uuid.uuid4().hex[:6]}", country="BR")
    db_session.add(inst)
    db_session.flush()
    src = Source(
        institution_id=inst.id,
        name="FICTIONAL GAAC channel",
        source_type="youtube",
        source_url=f"https://www.youtube.com/channel/{CHANNEL}",
        external_source_id=CHANNEL,
        content_types=["committee_transcript"],
        scope_config={"default_content_type": "committee_transcript"},
        is_active=True,
    )
    db_session.add(src)
    db_session.commit()
    return src.id


def _in_thread(fn: Callable[[], Any], results: dict[str, Any], key: str) -> threading.Thread:
    def target() -> None:
        try:
            results[key] = fn()
        except Exception as exc:  # recorded for assertions in the main thread
            results[key] = exc

    t = threading.Thread(target=target, daemon=True)
    t.start()
    return t


def _sync_in_own_session(sid: uuid.UUID, client: Any) -> dict[str, Any]:
    with get_sessionmaker()() as db:
        log = run_sync(db, sid, client)
        return {
            "status": log.status,
            "counts": (
                log.items_discovered,
                log.items_new,
                log.items_updated,
                log.items_skipped,
                log.items_failed,
            ),
        }


def _rows(db: Session) -> tuple[int, int]:
    db.expire_all()
    total = db.scalar(select(func.count()).select_from(ContentItem))
    distinct = db.scalar(select(func.count(func.distinct(ContentItem.external_id))))
    return int(total or 0), int(distinct or 0)


def test_two_concurrent_syncs_of_the_same_source_one_runs_one_is_rejected(
    db_session: Session, source_id: uuid.UUID
) -> None:
    feed = BlockingFeed()
    results: dict[str, Any] = {}
    first = _in_thread(lambda: _sync_in_own_session(source_id, feed), results, "first")
    assert feed.entered.wait(10)  # the first sync holds the lease and is inside the HTTP call

    second = _in_thread(lambda: _sync_in_own_session(source_id, StaticFeed()), results, "second")
    second.join(10)
    assert isinstance(results["second"], SyncAlreadyRunning)
    running = db_session.scalars(
        select(SourceSyncLog).where(SourceSyncLog.source_id == source_id, SourceSyncLog.status == "running")
    ).all()
    assert len(running) == 1 and results["second"].running_log_id == running[0].id

    feed.release.set()
    first.join(10)
    assert results["first"] == {"status": "success", "counts": (4, 3, 0, 1, 0)}
    assert _rows(db_session) == (3, 3)

    # After the lease is released the next sync runs normally and is idempotent.
    again = _sync_in_own_session(source_id, StaticFeed())
    assert again == {"status": "success", "counts": (4, 0, 0, 4, 0)}
    assert _rows(db_session) == (3, 3)
    db_session.expire_all()
    statuses = Counter(
        db_session.scalars(select(SourceSyncLog.status).where(SourceSyncLog.source_id == source_id)).all()
    )
    assert statuses == {"success": 2}  # the rejected attempt leaves no log and no 'running' row


def test_simultaneous_start_yields_exactly_one_running_sync(
    db_session: Session, source_id: uuid.UUID
) -> None:
    feeds = [BlockingFeed(), BlockingFeed()]
    barrier = threading.Barrier(2)
    results: dict[str, Any] = {}

    def start(i: int) -> Callable[[], Any]:
        def fn() -> Any:
            barrier.wait(5)
            return _sync_in_own_session(source_id, feeds[i])

        return fn

    threads = [_in_thread(start(i), results, f"t{i}") for i in range(2)]
    # Wait until one sync is inside the feed call and the other has been rejected.
    for _ in range(200):
        if any(isinstance(r, SyncAlreadyRunning) for r in results.values()):
            break
        threading.Event().wait(0.05)
    for f in feeds:
        f.release.set()
    for t in threads:
        t.join(10)
    outcomes = sorted(
        "already_running" if isinstance(r, SyncAlreadyRunning) else r["status"] for r in results.values()
    )
    assert outcomes == ["already_running", "success"]
    assert _rows(db_session) == (3, 3)


def test_feed_call_happens_without_an_open_database_transaction(
    db_session: Session, source_id: uuid.UUID
) -> None:
    feed = BlockingFeed()
    results: dict[str, Any] = {}
    t = _in_thread(lambda: _sync_in_own_session(source_id, feed), results, "run")
    assert feed.entered.wait(10)
    raw = (
        db_session.connection()
        .exec_driver_sql(
            "SELECT count(*) FROM pg_stat_activity WHERE datname = current_database() "
            "AND pid <> pg_backend_pid() "
            "AND state IN ('idle in transaction', 'idle in transaction (aborted)')"
        )
        .scalar_one()
    )
    feed.release.set()
    t.join(10)
    assert raw == 0
    assert results["run"]["status"] == "success"


def test_abandoned_lease_expires_and_is_closed(db_session: Session, source_id: uuid.UUID) -> None:
    stale = SourceSyncLog(
        source_id=source_id, status="running", started_at=datetime.now(UTC) - timedelta(hours=2)
    )
    db_session.add(stale)
    db_session.commit()
    out = _sync_in_own_session(source_id, StaticFeed())
    assert out["status"] == "success"
    db_session.expire_all()
    db_session.refresh(stale)
    assert (stale.status, stale.error_code) == ("failed", "stale_sync_lease")
    assert stale.completed_at is not None


def test_live_lease_is_respected(db_session: Session, source_id: uuid.UUID) -> None:
    db_session.add(SourceSyncLog(source_id=source_id, status="running"))
    db_session.commit()
    with pytest.raises(SyncAlreadyRunning):
        _sync_in_own_session(source_id, StaticFeed())


def test_insert_race_is_resolved_as_existing_item_not_failure(
    db_session: Session, source_id: uuid.UUID, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defence in depth: the lookup says 'absent', then another transaction commits the same
    video before our insert. The unique violation is handled as an existing item."""
    real_find = source_sync._find_existing
    raced: list[str] = []

    def racing_find(db: Session, source: Source, video_id: str) -> ContentItem | None:
        found = real_find(db, source, video_id)
        if video_id == "fictGAAC001" and not raced:
            raced.append(video_id)
            with get_sessionmaker()() as other:  # competing writer commits first
                other_source = other.get(Source, source.id)
                assert other_source is not None
                video = next(v for v in parse_feed(FEED) if v.video_id == video_id)
                with other.begin_nested():
                    source_sync._ingest_one(other, other_source, video, datetime.now(UTC), Counter())
                other.commit()
        return found

    monkeypatch.setattr(source_sync, "_find_existing", racing_find)
    with get_sessionmaker()() as db:
        log = run_sync(db, source_id, StaticFeed())
        counts = (log.items_discovered, log.items_new, log.items_updated, log.items_skipped, log.items_failed)
        assert raced == ["fictGAAC001"]
        assert (log.status, counts) == ("success", (4, 2, 0, 2, 0))
        assert log.metadata_["new_by_relevance"] == {"irrelevant": 1, "uncertain": 1}
        assert {
            "video_id": "fictGAAC001",
            "outcome": "skipped",
            "note": "already inserted by a concurrent sync",
        } in (log.metadata_["issues"])
    assert _rows(db_session) == (3, 3)


def test_other_database_errors_are_not_masked(
    db_session: Session, source_id: uuid.UUID, monkeypatch: pytest.MonkeyPatch
) -> None:
    real_ingest = source_sync._ingest_one

    def broken(db: Session, source: Source, video: DiscoveredVideo, *args: Any) -> Any:
        if video.video_id == "fictMORN001":
            raise IntegrityError("INSERT ...", {}, Exception("check constraint violated"))
        return real_ingest(db, source, video, *args)

    monkeypatch.setattr(source_sync, "_ingest_one", broken)
    with get_sessionmaker()() as db:
        log = run_sync(db, source_id, StaticFeed())
        assert (log.status, log.items_new, log.items_failed) == ("partial", 2, 1)
        assert {"video_id": "fictMORN001", "outcome": "failed", "error": "IntegrityError"} in log.metadata_[
            "issues"
        ]


def test_api_returns_409_and_worker_skips_when_a_sync_is_running(
    client: TestClient,
    auth_headers: Callable[..., dict[str, str]],
    db_session: Session,
    source_id: uuid.UUID,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.workers import tasks

    held = SourceSyncLog(source_id=source_id, status="running")
    db_session.add(held)
    db_session.commit()
    client.app.dependency_overrides[get_feed_client] = StaticFeed  # type: ignore[attr-defined]
    resp = client.post(f"/api/v1/sources/{source_id}/sync", headers=auth_headers("administrator"))
    assert resp.status_code == 409
    assert "already running" in resp.json()["error"]["message"]

    monkeypatch.setattr(tasks, "get_feed_client", StaticFeed)
    out = tasks.sync_source_task.run(str(source_id))
    assert out == {
        "source_id": str(source_id),
        "status": "already_running",
        "running_sync_log_id": str(held.id),
    }
    assert _rows(db_session) == (0, 0)
