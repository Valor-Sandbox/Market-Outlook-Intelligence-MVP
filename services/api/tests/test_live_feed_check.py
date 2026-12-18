"""The live-feed check tool, exercised with MOCKED transports only. CI never calls YouTube.

The real external run is manual (see app/tools/live_feed_check.py and PHASE1_NOTES).
"""

import json
from pathlib import Path
from typing import Any

import httpx
import pytest
from sqlalchemy import Engine

from app.connectors import youtube_feed
from app.services.gaac_classifier import CLASSIFIER_VERSION
from app.tools import live_feed_check

CHANNEL = "UCAAAAAAAAAAAAAAAAAAAAAA"
REF = "fictREF0001"
FEED = f"""<?xml version="1.0" encoding="UTF-8"?>
<!-- FICTIONAL TEST FEED -->
<feed xmlns:yt="http://www.youtube.com/xml/schemas/2015" xmlns:media="http://search.yahoo.com/mrss/"
      xmlns="http://www.w3.org/2005/Atom">
 <entry>
  <yt:videoId>{REF}</yt:videoId><yt:channelId>{CHANNEL}</yt:channelId>
  <title>Comitê de Alocação Global | Dezembro 2099 (FICTIONAL)</title>
  <published>2099-12-10T15:00:00+00:00</published>
 </entry>
 <entry>
  <yt:videoId>fictMORN002</yt:videoId><yt:channelId>{CHANNEL}</yt:channelId>
  <title>Morning Call (FICTIONAL)</title>
  <published>2099-12-11T11:00:00+00:00</published>
 </entry>
</feed>""".encode()


def _ok(request: httpx.Request) -> httpx.Response:
    assert request.url.params["channel_id"] == CHANNEL
    return httpx.Response(200, content=FEED, headers={"set-cookie": "secret=1"})


def test_fetch_reports_status_entries_and_reference_classification(
    capsys: pytest.CaptureFixture[str],
) -> None:
    code = live_feed_check.main(["--channel-id", CHANNEL, "--reference-video", REF], httpx.MockTransport(_ok))
    report: dict[str, Any] = json.loads(capsys.readouterr().out)
    assert code == 0
    assert report["result"] == "FETCHED"
    assert report["http"][0]["status"] == 200
    assert report["entries"] == 2
    assert [i["video_id"] for i in report["items"]] == [REF, "fictMORN002"]
    ref = report["reference"]
    assert ref["found"] is True
    assert ref["classification"]["status"] == "relevant"
    assert ref["classification"]["version"] == CLASSIFIER_VERSION
    assert report["classification_summary"] == {REF: "relevant", "fictMORN002": "irrelevant"}
    # Nothing sensitive from the response is recorded.
    assert "secret" not in json.dumps(report)
    assert "cookie" not in json.dumps(report).lower()


def test_missing_reference_is_reported_not_invented(capsys: pytest.CaptureFixture[str]) -> None:
    code = live_feed_check.main(
        ["--channel-id", CHANNEL, "--reference-video", "fictNONE001"], httpx.MockTransport(_ok)
    )
    report = json.loads(capsys.readouterr().out)
    assert code == 0
    assert report["reference"]["found"] is False
    assert report["reference"]["oldest_entry_published_at"] == "2099-12-10T15:00:00+00:00"


def test_blocked_network_is_a_failure_with_diagnosis(capsys: pytest.CaptureFixture[str]) -> None:
    def blocked(request: httpx.Request) -> httpx.Response:
        raise httpx.ProxyError("403 Forbidden (proxy: host not allowed)")

    code = live_feed_check.main(["--channel-id", CHANNEL, "--persist"], httpx.MockTransport(blocked))
    report = json.loads(capsys.readouterr().out)
    assert code == 2
    assert report["result"].startswith("FAILED")
    assert report["connector_error"] == "transient_connector_error"
    assert report["diagnosis"]["stage"] == "proxy/firewall"
    assert "persistence" not in report  # never persists after a failed fetch


def test_persist_syncs_twice_idempotently(
    clean_db: Engine, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    real_init = youtube_feed.HttpYouTubeFeedClient.__init__

    def mocked_init(self: Any, base_url: str, timeout_seconds: float, transport: Any = None) -> None:
        real_init(self, base_url, timeout_seconds, transport or httpx.MockTransport(_ok))

    monkeypatch.setattr(youtube_feed.HttpYouTubeFeedClient, "__init__", mocked_init)
    out = tmp_path / "report.json"
    code = live_feed_check.main(
        ["--channel-id", CHANNEL, "--reference-video", REF, "--persist", "--output", str(out)],
        httpx.MockTransport(_ok),
    )
    capsys.readouterr()
    report = json.loads(out.read_text())
    assert code == 0
    p = report["persistence"]
    assert p["source"] == "created in local database"
    first, second = p["sync_runs"]
    assert (first["discovered"], first["new"], first["updated"], first["skipped"], first["failed"]) == (
        2,
        2,
        0,
        0,
        0,
    )
    assert (second["discovered"], second["new"], second["updated"], second["skipped"], second["failed"]) == (
        2, 0, 0, 2, 0,
    )  # fmt: skip
    assert p["content_items_for_source"] == {"rows": 2, "distinct_video_ids": 2}
    assert p["reference_record"]["relevance_status"] == "relevant"
    assert p["reference_record"]["ingestion_status"] == "captured"

    # A second invocation reuses the registered source and still creates no duplicates.
    live_feed_check.main(
        ["--channel-id", CHANNEL, "--reference-video", REF, "--persist"], httpx.MockTransport(_ok)
    )
    again = json.loads(capsys.readouterr().out)["persistence"]
    assert again["source"] == "already registered; left unchanged"
    assert again["content_items_for_source"] == {"rows": 2, "distinct_video_ids": 2}
