# YouTube Comments Scraper

Scrape comments from any YouTube video using the **official YouTube Data API v3**. No proxies required — just a free API key.

## Features

- Scrape up to **10,000 comments per video**
- Supports **replies** to top-level comments
- Sort by **newest first** or **most relevant**
- Returns author name, comment text, like count, reply count, timestamps, and more
- Works with any YouTube URL format or bare video IDs
- Fast and reliable — uses the official API, no browser or proxy needed

## Getting a YouTube API Key (free)

1. Go to [console.cloud.google.com](https://console.cloud.google.com)
2. Create a new project (or select an existing one)
3. Enable **YouTube Data API v3** in the API Library
4. Go to **Credentials → Create Credentials → API Key**
5. Copy the key and paste it into the `youtubeApiKey` input

The free tier includes 10,000 quota units/day. Fetching 100 comments costs ~1 unit.

## Input

| Field | Type | Description |
|-------|------|-------------|
| `videoUrls` | Array | YouTube video URLs or IDs to scrape |
| `youtubeApiKey` | String | Your YouTube Data API v3 key (required) |
| `maxCommentsPerVideo` | Number | Max comments per video (default: 100, max: 10,000) |
| `includeReplies` | Boolean | Also fetch replies to top-level comments (default: false) |
| `sortBy` | String | `time` (newest first) or `relevance` (default: time) |

## Output

Each comment is saved as a dataset item:

```json
{
  "video_id": "dQw4w9WgXcQ",
  "video_title": "Rick Astley - Never Gonna Give You Up",
  "video_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
  "comment_id": "UgxABCDEF123",
  "text": "This song never gets old!",
  "author": "MusicFan42",
  "author_channel_id": "UCxxxxxx",
  "like_count": 42,
  "reply_count": 3,
  "published_at": "2024-01-15T10:30:00.000Z",
  "updated_at": "2024-01-15T10:30:00.000Z",
  "is_reply": false,
  "parent_id": null
}
```

## Use Cases

- **Sentiment analysis** — Understand how audiences feel about a video or topic
- **Market research** — Gather feedback on products, brands, or competitors
- **Content strategy** — Discover what questions viewers are asking
- **Social listening** — Monitor brand mentions across YouTube
- **Academic research** — Collect social media data at scale

## Pricing

- **$1.00 per 1,000 comments** scraped
- Actor start fee: $0.00005 per run

Scraping 500 comments from 2 videos = ~$0.001 total.
