# Home Dashboard

A personal Flask homepage dashboard with a modern glassmorphism UI. It brings together weather, BBC news, Premiership and International Rugby, quick links, and historical "On This Day" events in a responsive bento-grid layout.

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
- Refreshes automatically every **2 hours** while the page is open

### 3. Quick Links
- Add your own favourite links from the dashboard
- Delete links you no longer need
- All links are stored in SQLite and persist across restarts

### 4. On This Day
- Historical events for today's date from Wikipedia
- **UK** events shown first, plus **World** events
- Data is fetched and cached in the local database
- Automatically refreshed every day at **07:00**
- On startup, if today's data is missing, a refresh runs immediately

### 5. Bing Daily
- The Bing "Photo of the Day" wallpaper, with its title and copyright
- **Refresh** button pulls a different image from the last several days of Bing archives
- Proxied through the backend to avoid browser CORS issues (no API key required)

### 6. NASA Picture
- A NASA **Astronomy Picture of the Day**, with title and credit
- **Refresh** button fetches a new random APOD
- Uses NASA's `DEMO_KEY` by default; set your own key via the `nasa_api_key` setting or the `NASA_API_KEY` environment variable to raise rate limits

### 7. Stock Ticker
- A ticker line across the top of the dashboard for the markets you follow
- **Search** any symbol or company name and add it to the line
- Each pill shows the live price and the day's change (green up / red down), refreshed every 30 seconds while the page is open
- Click a stock to open a **pop-out chart** with selectable ranges: **1D**, **1W**, **1M**, **1Y**, **5Y**
- Hover the chart for a price/time tooltip
- Powered by Yahoo Finance's public endpoints (no API key), proxied server-side

### 8. Premiership Rugby
- Upcoming **Premiership Rugby** fixtures, latest results, and the full league table
- Top-four playoff places highlighted in the standings
- Results are **cached locally**; use **Refresh** to pull the latest from ESPN
- Collapsed by default (with Weather, On This Day, and BBC News); expand to load
- Powered by ESPN's public rugby endpoints (no API key), proxied server-side

### 9. International Rugby
- Next **10** international fixtures and last **10** results
- Covers Test matches, Six Nations, Rugby Championship, Nations Championship, Lions Tour, and World Cup
- Competition label on each match; cached locally with a **Refresh** button
- Collapsed by default; expand to load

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
| Stocks | 30s |
| BBC News | 360s (6 min) |
| Weather | 1800s (30 min) |
| Premiership Rugby | 3600s (1 h) |
| International Rugby | 3600s (1 h) |
| On This Day | 43200s (12 h) |
| Bing Daily | 43200s (12 h) |
| NASA Picture | 43200s (12 h) |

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
| `timezone_clocks` | Saved world-clock timezones |
| `stocks` | Saved stock ticker symbols |
| `cache_entries` | Cached payloads (Premiership & International Rugby) |

When running via Docker, mount `./db:/app/db` (configured in `docker-compose.yml`) to keep data persistent on your host machine.

## Scheduled Refresh

The app uses **APScheduler** to run a background job at **07:00 every morning** that:

1. Fetches today's historical events from Wikipedia
2. Replaces cached rows for the current date in `history_events`

If the app starts and no events exist for today (first run, or restart after 07:00), it performs an immediate refresh so the history tile is never empty.

Gunicorn runs with a single worker (`-w 1`) to ensure only one scheduler instance is active.

## Configuration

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

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Main dashboard page |
| `GET` | `/api/weather?lat=&lon=` | Cached weather forecast |
| `POST` | `/api/weather/refresh` | Force-refresh weather for lat/lon |
| `GET` | `/api/geocode?q=` | Location search |
| `GET` | `/api/news` | Cached BBC UK + World headlines |
| `POST` | `/api/news/refresh` | Force-refresh BBC news cache |
| `GET` | `/api/history` | Cached On This Day events |
| `POST` | `/api/history/refresh` | Force-refresh On This Day from Wikipedia |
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
│   ├── history.py       # Wikipedia On This Day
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
- **History:** [Wikipedia On This Day API](https://www.mediawiki.org/wiki/API:Main_page) — refreshed daily and cached locally
- **Bing Daily:** [Bing HPImageArchive](https://www.bing.com/) — daily wallpaper, proxied server-side
- **NASA Picture:** [NASA APOD API](https://api.nasa.gov/) — Astronomy Picture of the Day
- **Stocks:** [Yahoo Finance](https://finance.yahoo.com/) — public quote, search, and chart endpoints, proxied server-side (no API key; for personal/educational use)
- **Premiership Rugby:** [ESPN](https://www.espn.co.uk/rugby/) — public standings and scoreboard endpoints, proxied server-side (no API key; for personal/educational use)
- **International Rugby:** [ESPN](https://www.espn.co.uk/rugby/) — Test matches, Six Nations, Rugby Championship, and related tournaments

## Screenshot

![Home Dashboard](docs/dashboard.png)
