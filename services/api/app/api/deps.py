from typing import Annotated

from fastapi import Depends, Query

from app.connectors.youtube_feed import HttpYouTubeFeedClient, YouTubeFeedClient
from app.core.config import get_settings


def get_feed_client() -> YouTubeFeedClient:
    s = get_settings()
    return HttpYouTubeFeedClient(s.youtube_feed_base_url, s.http_timeout_seconds)


FeedClient = Annotated[YouTubeFeedClient, Depends(get_feed_client)]
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0)]
