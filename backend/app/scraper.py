# backend/app/scraper.py
from typing import List, Dict, Any, Optional
import feedparser
import logging

# --- Setup logging ---
logger = logging.getLogger(__name__)

# --- Sports News Sources (Expanded) ---
SPORTS_SOURCES: Dict[str, List[str]] = {
    "cricket": [
        "https://www.espncricinfo.com/rss/content/story/feeds/0.xml",
        "https://www.cricbuzz.com/cricket-news/latest-news/rss"
    ],
    "football": [
        "https://www.goal.com/en-in/feeds/news",
        "http://www.theguardian.com/football/rss",
        "https://www.espn.com/espn/rss/soccer/news"
    ],
    "tennis": [
        "https://www.espn.com/espn/rss/tennis/news",
        "https://www.reuters.com/news/rss/tennis"
    ],
    "basketball": [
        "https://www.espn.com/espn/rss/nba/news",
        "https://www.cbssports.com/nba/rss/"
    ],
    "hockey": [
        "https://www.espn.com/espn/rss/nhl/news",
        "https://www.cbssports.com/nhl/rss/"
    ],
}

# --- Location-Based News Sources (Expanded) ---
LOCAL_NEWS_SOURCES: Dict[str, List[str]] = {
    "india": [
        "https://timesofindia.indiatimes.com/rssfeeds/-2128936835.cms",
        "https://www.thehindu.com/news/national/feeder/default.rss",
        "https://indianexpress.com/feed/"
    ],
    "usa": [
        "https://rss.nytimes.com/services/xml/rss/nyt/HomePage.xml",
        "https://www.npr.org/rss/rss.php?id=1001",
        "http://feeds.washingtonpost.com/rss/world"
    ],
    "uk": [
        "http://feeds.bbci.co.uk/news/uk/rss.xml",
        "https://www.theguardian.com/uk/rss",
        "https://www.reuters.com/news/rss/uk"
    ],
    "australia": [
        "https://www.abc.net.au/news/feed/51120/rss.xml",
        "https://www.smh.com.au/rss/feed.xml",
        "https://www.theage.com.au/rss/feed.xml"
    ],
    "canada": [
        "https://www.cbc.ca/cmlink/rss-topstories",
        "https://www.ctvnews.ca/rss/ctvnews-ca-top-stories-public-rss-1.822009"
    ],
    "germany": [
        "https://www.spiegel.de/international/index.rss",
        "https://www.dw.com/en/top-stories/s-1432/rss"
    ]
}

# --- Global News Sources (Expanded) ---
GLOBAL_NEWS_SOURCES: List[str] = [
    "http://feeds.bbci.co.uk/news/world/rss.xml",
    "https://rss.cnn.com/rss/edition_world.rss",
    "https://www.reuters.com/news/rss/world",
    "https://feeds.apnews.com/schemas/newswise/rss/AP-Top-News.rss"
]


def _extract_image_from_entry(entry: Any) -> Optional[str]:
    """
    Try a few common places in a feed entry to find an image URL.
    This function checks for media_content, media_thumbnail, image-typed links, and enclosures.
    """
    # Check for media_content (common in modern RSS)
    if hasattr(entry, "media_content") and entry.media_content:
        try:
            url = entry.media_content[0].get("url")
            if url: return url
        except (IndexError, AttributeError):
            pass

    # Check for media_thumbnail
    if hasattr(entry, "media_thumbnail") and entry.media_thumbnail:
        try:
            url = entry.media_thumbnail[0].get("url")
            if url: return url
        except (IndexError, AttributeError):
            pass

    # Check links for an 'image' type
    if hasattr(entry, "links"):
        for link in entry.links:
            if isinstance(link, dict) and link.get("type", "").startswith("image"):
                return link.get("href")

    # Check enclosures (often used for media attachments)
    if hasattr(entry, "enclosures"):
        for enc in entry.enclosures:
            if isinstance(enc, dict) and enc.get("type", "").startswith("image"):
                return enc.get("href")

    return None


def _fetch_rss_feed(url: str, limit: int = 10) -> List[Dict[str, Any]]:
    """
    Fetch and parse a single RSS feed, normalizing the output.
    Returns a list of article dictionaries.
    """
    items: List[Dict[str, Any]] = []
    try:
        logger.info("Fetching RSS feed from: %s", url)
        feed = feedparser.parse(url)
        # feed.bozo indicates a potentially malformed feed, but we can often still parse it.
        if feed.bozo:
            logger.debug("Malformed feed warning for %s: %s", url, feed.bozo_exception)

        entries = getattr(feed, "entries", []) or []
        for entry in entries[:limit]:
            article = {
                "title": getattr(entry, "title", "No Title Available"),
                "link": getattr(entry, "link", "#"),
                "published": getattr(entry, "published", getattr(entry, "updated", None)),
                "summary": getattr(entry, "summary", ""),
                "image": _extract_image_from_entry(entry)
            }
            items.append(article)
    except Exception as e:
        logger.warning("Failed to fetch or parse RSS feed %s: %s", url, e)
    return items


def fetch_sports_data(category: str, per_source_limit: int = 15) -> List[Dict[str, Any]]:
    """Fetch sports news for a given category. Returns a flattened list of articles."""
    if not category:
        return []
    sources = SPORTS_SOURCES.get(category.lower(), [])
    if not sources:
        logger.warning("No sports sources found for category: %s", category)
        return []
        
    sports_news: List[Dict[str, Any]] = []
    for src in sources:
        sports_news.extend(_fetch_rss_feed(src, limit=per_source_limit))
    return sports_news


def fetch_location_news(location: str, local_limit: int = 8, global_limit: int = 21) -> Dict[str, Any]:
    """Fetch local and global news for a given country/location."""
    loc = (location or "").lower()
    local_sources = LOCAL_NEWS_SOURCES.get(loc, [])

    local_news: List[Dict[str, Any]] = []
    global_news: List[Dict[str, Any]] = []

    # Fetch local news if sources are available
    if local_sources:
        for src in local_sources:
            local_news.extend(_fetch_rss_feed(src, limit=local_limit))
    else:
        logger.info("No specific local sources for location: %s. Will only return global news.", loc)

    # Fetch global news
    for src in GLOBAL_NEWS_SOURCES:
        global_news.extend(_fetch_rss_feed(src, limit=global_limit))

    return {
        "location": loc,
        "local_news": local_news,
        "global_news": global_news
    }
