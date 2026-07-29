"""YouTube Data API v3 comment fetcher."""

import re
from typing import AsyncIterator
from urllib.parse import parse_qs, urlparse

import httpx

BASE_URL = "https://www.googleapis.com/youtube/v3"
VIDEO_URL = f"{BASE_URL}/videos"
THREADS_URL = f"{BASE_URL}/commentThreads"
COMMENTS_URL = f"{BASE_URL}/comments"


def extract_video_id(url_or_id: str) -> str:
    """Return the 11-char video ID from a URL or pass-through a bare ID."""
    url_or_id = url_or_id.strip()
    # youtu.be/ID
    m = re.match(r"youtu\.be/([A-Za-z0-9_-]{11})", url_or_id)
    if m:
        return m.group(1)
    # youtube.com/watch?v=ID
    parsed = urlparse(url_or_id)
    if "youtube.com" in parsed.netloc:
        qs = parse_qs(parsed.query)
        if "v" in qs:
            return qs["v"][0]
        # youtube.com/shorts/ID or /embed/ID
        m = re.match(r"/(?:shorts|embed)/([A-Za-z0-9_-]{11})", parsed.path)
        if m:
            return m.group(1)
    # bare ID (11 alphanum chars)
    if re.match(r"^[A-Za-z0-9_-]{11}$", url_or_id):
        return url_or_id
    raise ValueError(f"Cannot extract video ID from: {url_or_id!r}")


async def get_video_title(client: httpx.AsyncClient, video_id: str, api_key: str) -> str:
    r = await client.get(VIDEO_URL, params={
        "part": "snippet",
        "id": video_id,
        "key": api_key,
    })
    r.raise_for_status()
    items = r.json().get("items", [])
    if not items:
        return video_id
    return items[0]["snippet"]["title"]


def _parse_thread(item: dict, video_id: str, video_title: str) -> dict:
    top = item["snippet"]["topLevelComment"]["snippet"]
    return {
        "video_id": video_id,
        "video_title": video_title,
        "video_url": f"https://www.youtube.com/watch?v={video_id}",
        "comment_id": item["id"],
        "text": top.get("textDisplay", ""),
        "author": top.get("authorDisplayName", ""),
        "author_channel_id": top.get("authorChannelId", {}).get("value"),
        "like_count": top.get("likeCount", 0),
        "reply_count": item["snippet"].get("totalReplyCount", 0),
        "published_at": top.get("publishedAt"),
        "updated_at": top.get("updatedAt"),
        "is_reply": False,
        "parent_id": None,
    }


def _parse_reply(item: dict, video_id: str, video_title: str) -> dict:
    s = item["snippet"]
    return {
        "video_id": video_id,
        "video_title": video_title,
        "video_url": f"https://www.youtube.com/watch?v={video_id}",
        "comment_id": item["id"],
        "text": s.get("textDisplay", ""),
        "author": s.get("authorDisplayName", ""),
        "author_channel_id": s.get("authorChannelId", {}).get("value"),
        "like_count": s.get("likeCount", 0),
        "reply_count": 0,
        "published_at": s.get("publishedAt"),
        "updated_at": s.get("updatedAt"),
        "is_reply": True,
        "parent_id": s.get("parentId"),
    }


async def scrape_replies(
    client: httpx.AsyncClient,
    parent_id: str,
    video_id: str,
    video_title: str,
    api_key: str,
    max_replies: int,
) -> AsyncIterator[dict]:
    fetched = 0
    page_token: str | None = None
    while fetched < max_replies:
        params = {
            "part": "snippet",
            "parentId": parent_id,
            "maxResults": min(100, max_replies - fetched),
            "textFormat": "plainText",
            "key": api_key,
        }
        if page_token:
            params["pageToken"] = page_token
        r = await client.get(COMMENTS_URL, params=params)
        r.raise_for_status()
        data = r.json()
        for item in data.get("items", []):
            yield _parse_reply(item, video_id, video_title)
            fetched += 1
            if fetched >= max_replies:
                return
        page_token = data.get("nextPageToken")
        if not page_token:
            break


async def scrape_video_comments(
    video_url_or_id: str,
    api_key: str,
    max_comments: int = 100,
    include_replies: bool = False,
    sort_by: str = "time",
) -> AsyncIterator[dict]:
    video_id = extract_video_id(video_url_or_id)
    async with httpx.AsyncClient(timeout=30) as client:
        video_title = await get_video_title(client, video_id, api_key)
        fetched = 0
        page_token: str | None = None

        while fetched < max_comments:
            params = {
                "part": "snippet,replies",
                "videoId": video_id,
                "maxResults": min(100, max_comments - fetched),
                "order": sort_by,
                "textFormat": "plainText",
                "key": api_key,
            }
            if page_token:
                params["pageToken"] = page_token

            r = await client.get(THREADS_URL, params=params)
            if r.status_code == 403:
                data = r.json()
                reason = data.get("error", {}).get("errors", [{}])[0].get("reason", "")
                if reason == "commentsDisabled":
                    raise ValueError(f"Comments are disabled for video: {video_id}")
                raise ValueError(f"API 403: {data.get('error', {}).get('message', r.text)}")
            r.raise_for_status()
            data = r.json()

            for item in data.get("items", []):
                comment = _parse_thread(item, video_id, video_title)
                yield comment
                fetched += 1

                if include_replies and comment["reply_count"] > 0 and fetched < max_comments:
                    # Use inline replies from the thread response first (up to 5)
                    inline = item.get("replies", {}).get("comments", [])
                    if len(inline) < comment["reply_count"]:
                        # Fetch all replies via API
                        async for reply in scrape_replies(
                            client, comment["comment_id"], video_id, video_title,
                            api_key, max_comments - fetched
                        ):
                            yield reply
                            fetched += 1
                            if fetched >= max_comments:
                                return
                    else:
                        for rep_item in inline:
                            if fetched >= max_comments:
                                return
                            yield _parse_reply(rep_item, video_id, video_title)
                            fetched += 1

                if fetched >= max_comments:
                    return

            page_token = data.get("nextPageToken")
            if not page_token:
                break
