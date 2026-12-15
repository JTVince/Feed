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

# Public Nitter mirrors with RSS enabled (update if an instance goes offline)
RSS_MIRRORS = [
    "https://nitter.mie.foundation",
    "https://nitter.privacydev.net",
    "https://nitter.poast.org",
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
                    "x_url": f"https://x.com/{handle}",
                })
    return accounts


def fetch_account_posts(account):
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    for mirror in RSS_MIRRORS:
        rss_url = f"{mirror}/{account['handle']}/rss"
        try:
            resp = requests.get(rss_url, headers=headers, timeout=8)
            if resp.status_code == 200 and "<rss" in resp.text:
                feed = feedparser.parse(resp.text)
                posts = []
                for entry in feed.entries[:POSTS_PER_ACCOUNT]:
                    # Clean HTML tags from summary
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
                    # Point link back to x.com instead of mirror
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
                    return posts
        except requests.RequestException:
            continue
    return []


def main():
    accounts = parse_bookmarks(BOOKMARK_FILE)
    print(f"Found {len(accounts)} accounts across folders.")

    all_posts = []
    for idx, acc in enumerate(accounts, 1):
        print(f"[{idx}/{len(accounts)}] Fetching @{acc['handle']}...")
        posts = fetch_account_posts(acc)
        all_posts.extend(posts)
        time.sleep(0.5)  # Polite delay

    # Sort newest first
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