from datetime import datetime, timezone
import json
import re
import time
from bs4 import BeautifulSoup
import feedparser
import requests

BOOKMARK_FILE = "Recent Posts.html"
OUTPUT_FILE = "feed.json"
POSTS_PER_ACCOUNT = 3
MAX_AGE_DAYS = 7

# Public Nitter mirrors with RSS feeds
RSS_MIRRORS = [
    "https://nitter.kareem.one",
    "https://nitter.meowing.monster",
    "https://shitter.thepixora.com",
    "https://nitter.space",
    "https://lightbrd.com",
]


def parse_bookmarks(filepath):
    with open(filepath, "r", encoding="utf-8") as f:
        soup = BeautifulSoup(f.read(), "html.parser")

    accounts = []
    for h3 in soup.find_all("h3"):
        category = h3.get_text(strip=True)
        if category in ("Bookmarks", "XCancel"):
            continue
        dl = h3.find_next_sibling("dl")
        if not dl:
            continue
        for a in dl.find_all("a"):
            href = a.get("href", "")
            match = re.search(r"x\.com/([^/?#]+)", href)
            if match:
                handle = match.group(1)
                display_name = a.get_text(strip=True).replace(" / X", "")
                accounts.append({
                    "handle": handle,
                    "name": display_name,
                    "category": category,
                })
    return accounts


def fetch_via_rss(account, headers, cutoff_ts):
    for mirror in RSS_MIRRORS:
        rss_url = f"{mirror}/{account['handle']}/rss"
        try:
            resp = requests.get(rss_url, headers=headers, timeout=8)
            if resp.status_code == 200 and (
                "<rss" in resp.text or "<feed" in resp.text
            ):
                feed = feedparser.parse(resp.text)
                posts = []
                for entry in feed.entries:
                    clean_text = BeautifulSoup(
                        entry.get("summary", ""), "html.parser"
                    ).get_text(" ", strip=True)
                    published_ts = 0
                    if (
                        hasattr(entry, "published_parsed")
                        and entry.published_parsed
                    ):
                        published_ts = int(
                            time.mktime(entry.published_parsed)
                        )

                    if not published_ts or published_ts < cutoff_ts:
                        continue

                    post_link = re.sub(
                        r"https?://[^/]+", "https://x.com", entry.link
                    )
                    posts.append({
                        "author": account["name"],
                        "handle": f"@{account['handle']}",
                        "category": account["category"],
                        "text": clean_text,
                        "url": post_link,
                        "published": entry.get("published", ""),
                        "timestamp": published_ts,
                    })

                if posts:
                    posts.sort(key=lambda x: x["timestamp"], reverse=True)
                    return posts[:POSTS_PER_ACCOUNT]
        except requests.RequestException:
            continue
    return []


def fetch_via_syndication(account, headers, cutoff_ts):
    """Fallback using X's public embed timeline endpoint, sorted newest-first."""
    url = f"https://syndication.twitter.com/srv/timeline-profile/screen-name/{account['handle']}"
    try:
        resp = requests.get(url, headers=headers, timeout=10)
        if resp.status_code != 200:
            return []
        soup = BeautifulSoup(resp.text, "html.parser")
        next_data = soup.find("script", id="__NEXT_DATA__")
        if not next_data or not next_data.string:
            return []
        data = json.loads(next_data.string)
        entries = (
            data.get("props", {})
            .get("pageProps", {})
            .get("timeline", {})
            .get("entries", [])
        )
        posts = []
        for item in entries:
            if item.get("type") != "tweet":
                continue
            tweet = item.get("content", {}).get("tweet", {})
            text = tweet.get("full_text") or tweet.get("text", "")
            tweet_id = tweet.get("id_str", "")
            created_at = tweet.get("created_at", "")
            if not text or not tweet_id:
                continue
            try:
                dt = datetime.strptime(created_at, "%a %b %d %H:%M:%S %z %Y")
                ts = int(dt.timestamp())
                pub_str = dt.strftime("%Y-%m-%d %H:%M UTC")
            except ValueError:
                continue

            if ts < cutoff_ts:
                continue

            posts.append({
                "author": account["name"],
                "handle": f"@{account['handle']}",
                "category": account["category"],
                "text": text,
                "url": f"https://x.com/{account['handle']}/status/{tweet_id}",
                "published": pub_str,
                "timestamp": ts,
            })

        posts.sort(key=lambda x: x["timestamp"], reverse=True)
        return posts[:POSTS_PER_ACCOUNT]
    except Exception:
        return []


def main():
    accounts = parse_bookmarks(BOOKMARK_FILE)
    print(f"Found {len(accounts)} accounts across folders.")
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            " (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        )
    }
    cutoff_ts = int(time.time()) - (MAX_AGE_DAYS * 86400)

    all_posts = []
    for idx, acc in enumerate(accounts, 1):
        print(f"[{idx}/{len(accounts)}] Fetching @{acc['handle']}...")
        posts = fetch_via_rss(acc, headers, cutoff_ts)
        if not posts:
            posts = fetch_via_syndication(acc, headers, cutoff_ts)
        print(f"   -> Got {len(posts)} recent posts")
        all_posts.extend(posts)
        time.sleep(0.75)

    all_posts.sort(key=lambda x: x["timestamp"], reverse=True)

    payload = {
        "updated_at": datetime.now(timezone.utc).strftime(
            "%Y-%m-%d %H:%M UTC"
        ),
        "total_posts": len(all_posts),
        "posts": all_posts,
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    print(f"Saved {len(all_posts)} posts to {OUTPUT_FILE}.")


if __name__ == "__main__":
    main()
