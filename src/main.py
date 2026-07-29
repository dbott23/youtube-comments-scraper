"""YouTube Comments Scraper — fetch comments from YouTube videos using the Data API v3."""

import asyncio

from apify import Actor

from src.scrapers.youtube import scrape_video_comments, extract_video_id

CHECKPOINT_KEY = "SCRAPER_CHECKPOINT"


async def main() -> None:
    async with Actor:
        inp = await Actor.get_input() or {}
        Actor.log.info(f"Input keys: {list(inp.keys())}")

        video_urls: list[str] = inp.get("videoUrls") or []
        api_key: str | None = inp.get("youtubeApiKey") or None
        max_comments: int = int(inp.get("maxCommentsPerVideo") or 100)
        include_replies: bool = bool(inp.get("includeReplies") or False)
        sort_by: str = inp.get("sortBy") or "time"

        if not video_urls:
            await Actor.fail(status_message="Input must include at least one video URL or ID.")
            return

        if not api_key:
            await Actor.fail(status_message="youtubeApiKey is required. Get a free key at console.cloud.google.com.")
            return

        if sort_by not in ("time", "relevance"):
            sort_by = "time"

        max_comments = max(1, min(max_comments, 10_000))

        checkpoint = (await Actor.get_value(CHECKPOINT_KEY)) or {}
        processed: set[str] = set(checkpoint.get("processed", []))

        for url in video_urls:
            try:
                vid_id = extract_video_id(url)
            except ValueError as e:
                Actor.log.warning(str(e))
                continue

            if vid_id in processed:
                Actor.log.info(f"Skipping already-processed video: {vid_id}")
                continue

            Actor.log.info(f"Scraping comments for video: {vid_id} (max={max_comments}, replies={include_replies})")
            count = 0
            try:
                async for comment in scrape_video_comments(
                    vid_id, api_key,
                    max_comments=max_comments,
                    include_replies=include_replies,
                    sort_by=sort_by,
                ):
                    await Actor.push_data(comment)
                    count += 1

                Actor.log.info(f"Scraped {count} comments from {vid_id}")
                processed.add(vid_id)
                await Actor.set_value(CHECKPOINT_KEY, {"processed": list(processed)})

            except ValueError as e:
                Actor.log.error(f"Video {vid_id}: {e}")
            except Exception as e:
                Actor.log.error(f"Video {vid_id} failed: {e}")
                raise


if __name__ == "__main__":
    asyncio.run(main())
