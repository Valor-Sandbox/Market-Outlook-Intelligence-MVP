from app.workers.celery_app import celery_app, ping


def test_ping_task_runs_eagerly() -> None:
    celery_app.conf.task_always_eager = True
    try:
        assert ping.delay().get(timeout=5) == "pong"
    finally:
        celery_app.conf.task_always_eager = False


def test_worker_uses_utc_and_json_only() -> None:
    assert celery_app.conf.enable_utc is True
    assert celery_app.conf.accept_content == ["json"]
