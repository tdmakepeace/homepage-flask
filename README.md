# Home Dashboard

A personal Flask homepage dashboard with a modern glassmorphism UI. It brings together weather, office temperature, BBC news, AMD document watches, Premiership and International Rugby, Cursor search analysis, quick links, and historical "On This Day" events in a responsive bento-grid layout.

## Features

### 1. Weather
- Local forecast powered by [Open-Meteo](https://open-meteo.com/)
- Loads the saved **home** location on page load (**Epsom, Surrey** by default)
- Search box to look up any other region without changing the home location
- **Set as default** button to make the current location the new home; the home is marked with a **Home** badge
- Shows current conditions and a 7-day forecast
- **View of the day** — hourly breakdown with temperature, rain chance, rainfall, sunshine minutes, and cloud cover
- Click any day in the 7-day forecast to switch the hourly timeline

### 2. BBC News
- Latest **UK** and **World** headlines from official BBC RSS feeds
- Thumbnail image per story (when provided by the feed)
- Each headline links directly to the article on **bbc.co.uk**
- Refreshes automatically every **5 minutes** while the page is open

### 3. Pollara & Vulcano
- Recent documents and articles about **AMD Pollara** and **Vulcano NIC** from the last **14 days**
- Powered by [Google News RSS](https://news.google.com/) (free, no API key)
- Each item links out to the source and is tagged Pollara, Vulcano, or both
- Refreshes automatically every **5 minutes** while the page is open

### 4. AMD
- Company-wide **AMD** documents and articles from the last **14 days**
- Same Google News search as Pollara & Vulcano, scoped to AMD as a whole
- Refreshes automatically every **5 minutes** while the page is open

### 5. Quick Links
- Add your own favourite links from the dashboard
- Delete links you no longer need
- All links are stored in SQLite and persist across restarts

### 6. On This Day
- Historical events for today's date from Wikipedia
- **UK** events shown first, plus **World** events
- Data is fetched and cached in the local database
- Automatically refreshed every day at **07:00**
- On startup, if today's data is missing, a refresh runs immediately

### 7. Office temp
- Current office temperature from the ESP32 sensor, plus **last 24 hours** and **last 7 days** charts
- The sensor is read every **5 minutes**, and the open card reloads that history on the same interval. Readings are kept for **8 days**
- On first run, existing history is copied from the standalone climate app when that database is present
- **Refresh** takes a reading immediately
- Collapsed by default; expand to load. The card sits above Bing Daily
- Sensor address defaults to `http://192.168.102.63/temp` (`ESP_TEMP_URL` or the `esp_temp_url` setting)

### 8. Bing Daily
- The Bing "Photo of the Day" wallpaper, with its title and copyright
- **Refresh** button pulls a different image from the last several days of Bing archives
- Proxied through the backend to avoid browser CORS issues (no API key required)

### 9. NASA Picture
- A NASA **Astronomy Picture of the Day**, with title and credit
- **Refresh** button fetches a new random APOD
- Uses NASA's `DEMO_KEY` by default; set your own key via the `nasa_api_key` setting or the `NASA_API_KEY` environment variable to raise rate limits

### 10. Stock Ticker
- A ticker line across the top of the dashboard for the markets you follow
- **Search** any symbol or company name and add it to the line
- Each pill shows the live price and the day's change (green up / red down), refreshed every **5 minutes** while the page is open
- Click a stock to open a **pop-out chart** with selectable ranges: **1D**, **1W**, **1M**, **1Y**, **5Y**
- Hover the chart for a price/time tooltip
- Powered by Yahoo Finance's public endpoints (no API key), proxied server-side

### 11. Premiership Rugby
- Upcoming **Premiership Rugby** fixtures, latest results, and the full league table
- Top-four playoff places highlighted in the standings
- Results are **cached locally**; use **Refresh** to pull the latest from ESPN
- Collapsed by default (with Weather, On This Day, and BBC News); expand to load
- Powered by ESPN's public rugby endpoints (no API key), proxied server-side

### 12. International Rugby
- Next **10** international fixtures and last **10** results
- Covers Test matches, Six Nations, Rugby Championship, Nations Championship, Lions Tour, and World Cup
- Competition label on each match; cached locally with a **Refresh** button
- Collapsed by default; expand to load

### 13. Search Analysis
- Type a topic and a **Cursor cloud agent** searches the live web
- Run **up to 10** searches; each appears on its own line with **Review in Cursor**, **Re-run**, **Delete**, and **Follow up**
- After submit, the widget **polls every 30 seconds** until each run finishes
- Each line shows the analysis **expiry**; expired searches are removed from the page automatically
- **Re-run** starts another turn on the same agent and refreshes the expiry
- Needs a Cursor API key (`CURSOR_API_KEY`, the `cursor_api_key` setting, or `db/cursor_api_key.txt`)

### UI
- Modern dark-first design with light mode toggle
- Glassmorphism cards on an animated gradient background
- Responsive bento grid layout
- All content cards start **collapsed**; click the header to expand
- Every section has a **Refresh** button; data is **cached on first load**, then auto-refreshed on a timer
- Live clock, greeting, and smooth loading states

### Cache & refresh intervals

| Section | Interval |
|---------|----------|
| Stocks | 300s (5 min) |
| BBC News | 300s (5 min) |
| Pollara & Vulcano | 300s (5 min) |
| AMD | 300s (5 min) |
| Weather | 1800s (30 min) |
| Premiership Rugby | 3600s (1 h) |
| International Rugby | 3600s (1 h) |
| On This Day | 43200s (12 h) |
| Office temp | 300s (5 min) |
| Bing Daily | 43200s (12 h) |
| NASA Picture | 43200s (12 h) |
| Search Analysis | 30s while a run is in progress |

## Requirements

- **Python 3.12+** (for local development), or
- **Docker** and **Docker Compose** (recommended for deployment)

## Run Locally

```bash
# Clone and enter the project
cd Homepage

# Create and activate a virtual environment
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Start the app
python -m app
```

Open [http://localhost:8000](http://localhost:8000) in your browser.

Alternatively, using Flask directly:

```bash
set FLASK_APP=app:create_app
flask run --host 0.0.0.0 --port 8000
```

## Run with Docker

```bash
docker compose up --build
```

Open [http://localhost](http://localhost) (the container is published on host port **80**).

The `./db` folder is volume-mapped to `/app/db` inside the container so your SQLite database, links, and cached history survive container rebuilds.

To run in the background:

```bash
docker compose up -d --build
```

To stop:

```bash
docker compose down
```

## Data & Persistence

All application data is stored in:

```
db/homepage.db
```

### Database tables

| Table | Purpose |
|-------|---------|
| `links` | Quick links (title, URL, position) |
| `locations` | Saved weather locations (Epsom seeded by default) |
| `settings` | Key/value store for future API keys and credentials |
| `history_events` | Cached Wikipedia "On This Day" events |
| `office_readings` | Office temperature history (8 days) |
| `timezone_clocks` | Saved world-clock timezones |
| `stocks` | Saved stock ticker symbols |
| `cache_entries` | Cached payloads (rugby, search analysis, and other tiles) |

When running via Docker, mount `./db:/app/db` (configured in `docker-compose.yml`) to keep data persistent on your host machine.

## Scheduled Refresh

The app uses **APScheduler** to run a background job at **07:00 every morning** that:

1. Fetches today's historical events from Wikipedia
2. Replaces cached rows for the current date in `history_events`

If the app starts and no events exist for today (first run, or restart after 07:00), it performs an immediate refresh so the history tile is never empty.

Gunicorn runs with a single worker (`-w 1`) to ensure only one scheduler instance is active.

## Configuration

### Cursor Search Analysis
Create a user API key at [Cursor Dashboard → API Keys](https://cursor.com/dashboard/api), then provide it in one of these ways (first match wins):

1. Environment variable `CURSOR_API_KEY`
2. Settings row: `INSERT INTO settings (key, value) VALUES ('cursor_api_key', 'your-key-here');`
3. File `db/cursor_api_key.txt` (gitignored, same folder as the SQLite database)

### Default weather location
Search any location on the Weather tile to view it — this does **not** change your home. To make the current location your home, click **Set as default**, which saves it via `POST /api/location/default`. The home location loads automatically on every page visit.

### Future API keys / credentials
Store values in the `settings` table:

```sql
INSERT INTO settings (key, value) VALUES ('my_api_key', 'your-key-here');
```

Read them in Python via `app.db.get_setting("my_api_key")`.

### Environment variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DB_DIR` | `./db` | Directory for the SQLite database file |
| `DISABLE_SCHEDULER` | unset | Set to `1` to disable the 07:00 history job |
| `NASA_API_KEY` | `DEMO_KEY` | API key for NASA's Astronomy Picture of the Day |
| `CURSOR_API_KEY` | unset | User or service-account key for the Search Analysis cloud agent. A key file at `db/cursor_api_key.txt` or the `cursor_api_key` setting also works. |
| `ESP_TEMP_URL` | `http://192.168.102.63/temp` | Office sensor endpoint. The `esp_temp_url` setting overrides this. |
| `POLL_SECONDS` | `300` | How often the office sensor is read |
| `OFFICE_TEMP_SOURCE_DB` | sibling `ESP32Test/climate/temps.db` | Optional path to an existing climate database to import once |

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Main dashboard page |
| `GET` | `/api/weather?lat=&lon=` | Cached weather forecast |
| `POST` | `/api/weather/refresh` | Force-refresh weather for lat/lon |
| `GET` | `/api/geocode?q=` | Location search |
| `GET` | `/api/news` | Cached BBC UK + World headlines |
| `POST` | `/api/news/refresh` | Force-refresh BBC news cache |
| `GET` | `/api/nic-docs` | Cached Pollara / Vulcano documents from the last 14 days |
| `POST` | `/api/nic-docs/refresh` | Force-refresh NIC document search |
| `GET` | `/api/amd-news` | Cached company-wide AMD documents from the last 14 days |
| `POST` | `/api/amd-news/refresh` | Force-refresh AMD document search |
| `GET` | `/api/search-analysis` | List Cursor search-analysis jobs (polls running agents, drops expired ones) |
| `POST` | `/api/search-analysis` | Launch a no-repo cloud agent to research `{ "query": "..." }` |
| `POST` | `/api/search-analysis/<id>/follow-up` | Send a follow-up prompt to one agent `{ "prompt": "..." }` |
| `POST` | `/api/search-analysis/<id>/rerun` | Re-run that search and refresh its expiry |
| `DELETE` | `/api/search-analysis/<id>` | Remove one search from the dashboard |
| `GET` | `/api/history` | Cached On This Day events |
| `POST` | `/api/history/refresh` | Force-refresh On This Day from Wikipedia |
| `GET` | `/api/office-temp` | Saved office temperature and 24h / 7d history |
| `POST` | `/api/office-temp/refresh` | Read the sensor now, then return the history |
| `GET` | `/api/photo/bing` | Cached Bing photo |
| `POST` | `/api/photo/bing/refresh` | Force-refresh Bing photo |
| `GET` | `/api/photo/nasa` | Cached NASA APOD |
| `POST` | `/api/photo/nasa/refresh` | Force-refresh NASA photo |
| `GET` | `/api/rugby` | Cached Premiership Rugby fixtures, results, and standings |
| `POST` | `/api/rugby/refresh` | Force-refresh Premiership data from ESPN |
| `GET` | `/api/international-rugby` | Cached international fixtures and results |
| `POST` | `/api/international-rugby/refresh` | Force-refresh international rugby data |
| `GET` | `/api/links` | List quick links |
| `POST` | `/api/links` | Add a quick link |
| `DELETE` | `/api/links/<id>` | Delete a quick link |
| `POST` | `/api/location/default` | Set default weather location |
| `GET` | `/api/stocks` | List saved ticker symbols |
| `POST` | `/api/stocks` | Add a symbol to the ticker |
| `DELETE` | `/api/stocks/<id>` | Remove a symbol |
| `GET` | `/api/stocks/search?q=` | Search symbols / companies |
| `GET` | `/api/stocks/quotes?symbols=` | Cached quotes for symbols |
| `POST` | `/api/stocks/quotes/refresh` | Force-refresh stock quotes |
| `GET` | `/api/stocks/history?symbol=&range=` | Price history (`1d`,`1w`,`1mo`,`1y`,`5y`) |

## Project Structure

```
Homepage/
├── app/
│   ├── __init__.py      # App factory
│   ├── __main__.py      # Local run entry point
│   ├── db.py            # SQLite schema and helpers
│   ├── cache_store.py   # Shared JSON cache helpers
│   ├── weather.py       # Open-Meteo integration
│   ├── news.py          # BBC RSS integration
│   ├── nic_docs.py      # Google News search for Pollara / Vulcano and company-wide AMD
│   ├── cursor_agent.py  # Cursor cloud agent for internet search analysis
│   ├── history.py       # Wikipedia On This Day
│   ├── office_temp.py   # ESP32 office temperature collector and history
│   ├── photos.py        # Bing + NASA photo integrations
│   ├── stocks.py        # Yahoo Finance stock search/quotes/history
│   ├── rugby.py         # Premiership Rugby standings and results (ESPN)
│   ├── international_rugby.py  # International tests & tournaments (ESPN)
│   ├── scheduler.py     # Daily 07:00 refresh job
│   ├── routes.py        # Routes and API
│   ├── templates/
│   │   └── index.html
│   └── static/
│       ├── style.css
│       └── app.js
├── db/                  # SQLite database (volume-mounted)
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── wsgi.py
└── README.md
```

## Tech Stack

- **Backend:** Flask, SQLite, APScheduler, requests, feedparser
- **Frontend:** Vanilla HTML/CSS/JS with glassmorphism design
- **Deployment:** Docker, Gunicorn

## Data Sources & Attribution

- **Weather:** [Open-Meteo](https://open-meteo.com/) — free, no API key required
- **News:** [BBC RSS feeds](https://www.bbc.co.uk/news) — UK and World headlines
- **Pollara & Vulcano:** [Google News RSS](https://news.google.com/) — documents from the last 14 days matching AMD Pollara or Vulcano NIC
- **AMD:** [Google News RSS](https://news.google.com/) — company-wide AMD documents from the last 14 days
- **History:** [Wikipedia On This Day API](https://www.mediawiki.org/wiki/API:Main_page) — refreshed daily and cached locally
- **Office temp:** ESP32 sensor (same feed as `ESP32Test/climate`), polled on the LAN and stored locally
- **Bing Daily:** [Bing HPImageArchive](https://www.bing.com/) — daily wallpaper, proxied server-side
- **NASA Picture:** [NASA APOD API](https://api.nasa.gov/) — Astronomy Picture of the Day
- **Stocks:** [Yahoo Finance](https://finance.yahoo.com/) — public quote, search, and chart endpoints, proxied server-side (no API key; for personal/educational use)
- **Premiership Rugby:** [ESPN](https://www.espn.co.uk/rugby/) — public standings and scoreboard endpoints, proxied server-side (no API key; for personal/educational use)
- **International Rugby:** [ESPN](https://www.espn.co.uk/rugby/) — Test matches, Six Nations, Rugby Championship, and related tournaments
- **Search Analysis:** [Cursor Cloud Agents API](https://cursor.com/docs/cloud-agent/api/endpoints) — no-repo agent that searches the web and returns a briefing

## Screenshot

![Home Dashboard](docs/dashboard.png)
