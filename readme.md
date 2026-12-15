# Unified X Feed (PWA)

A lightweight Progressive Web App (PWA) and automated Python scraper that aggregates recent posts from a curated list of X (Twitter) accounts into a single, mobile-friendly reader.

## Features
* **Bookmark-Driven:** Automatically parses your exported browser bookmarks (`Recent Posts.html`) and organizes accounts by folder (`Politics`, `Entertainment`, etc.).
* **Automated Hourly Updates:** Uses GitHub Actions to run the Python scraper every hour and update `feed.json` without needing a local computer running.
* **Mobile-First PWA:** Installs directly onto your Android home screen via Chrome for a full-screen, app-like experience with category tabs and instant keyword/handle filtering.

---

## Project Structure

```text
├── .github/
│   └── workflows/
│       └── scrape.yml       # GitHub Actions workflow for hourly scraping
├── Recent Posts.html        # Exported browser bookmarks containing X profile URLs
├── scraper.py               # Python script that fetches recent posts and builds feed.json
├── feed.json                # Auto-generated JSON feed consumed by the web app
├── index.html               # Mobile-friendly PWA frontend
├── manifest.json            # PWA configuration for Android home screen installation
└── README.md                # Project documentation
```

---

## Setup & Deployment

### 1. Host on GitHub Pages
1. Upload all project files to a **public** GitHub repository.
2. Go to **Settings > Pages**.
3. Under **Build and deployment > Source**, select **Deploy from a branch**.
4. Choose the **`main`** branch and `/ (root)` folder, then click **Save**.
5. Your live app URL will appear at `https://<your-username>.github.io/<your-repo-name>/`.

### 2. Enable Automated Scraping
1. Go to the **Actions** tab in your GitHub repository.
2. Select **Scrape X Feeds** in the left sidebar.
3. Click **Run workflow** to trigger an immediate initial scrape and generate `feed.json`.
4. Going forward, the workflow runs automatically at the top of every hour (`0 * * * *`).

### 3. Install on Android
1. Open your live GitHub Pages URL in **Google Chrome** on your Android device.
2. Tap the **three-dot menu** (`⋮`) in the top-right corner.
3. Select **Add to Home screen** (or **Install app**) and confirm.

---

## Managing Accounts & Customization

* **Adding or Removing Accounts:** Export your updated bookmarks from your browser as `Recent Posts.html` and replace the existing file in the repository. Ensure accounts remain grouped inside category folders (e.g., `Politics`, `Entertainment`).
* **Adjusting Posts Per Account:** Open `scraper.py` and change `POSTS_PER_ACCOUNT = 3` to your preferred number of recent posts per profile.
* **Updating RSS Mirrors:** If public Nitter/RSS mirrors go offline, update the `RSS_MIRRORS` list at the top of `scraper.py` with active instances.

---

## Local Testing (Windows)

To test the scraper locally before pushing changes:

```powershell
pip install beautifulsoup4 requests feedparser
python scraper.py
```

To preview the web interface locally, start a quick local server so the browser can fetch `feed.json`:

```powershell
python -m http.server 8000
```
Then open `http://localhost:8000` in your browser.