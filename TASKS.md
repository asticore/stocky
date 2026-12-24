# Stocky Roadmap & Backlog (`TASKS.md`)

Deferred backend, data-engineering, and server-optimization tasks. Front end ships first; tackle these in order after UI review.

---

## Phase 1: API Rate-Limit Elimination & Decoupled Ingestion

- [ ] **Decoupled Background Worker (`stocky/scheduler/jobs.py`)**
  - Move all external API calls out of the Streamlit UI request path.
  - Run `APScheduler` background service writing directly to DuckDB on tiered intervals:
    - Live prices: WebSocket stream
    - Social sentiment & Options flow: every 15–30 min
    - Congress disclosures, Fundamentals, Macro (FRED): 1x/day
  - UI reads exclusively from local DuckDB cache (0ms load, zero throttling).

- [ ] **WebSocket Price Streaming**
  - Integrate Alpaca Market Data WebSocket (`wss://stream.data.alpaca.markets/v2/iex`) or Finnhub WebSocket for real-time ticks across the full watchlist on 1 persistent connection.

- [ ] **Batch Historical Fetching & Delta Upserts**
  - Replace per-ticker `yf.Ticker(t).history()` loops with `yf.download(tickers, period="5d", group_by="ticker", threads=True)`.
  - Upsert only missing/new bars into DuckDB instead of re-fetching multi-year history.

- [ ] **Official Bulk Downloads**
  - **SEC EDGAR**: Nightly bulk `companyfacts.zip` & `submissions.zip` download with compliant `User-Agent` header.
  - **US House STOCK Act**: Daily `{year}FD.zip` XML index sync; parse only new PTR filings.
  - **FRED**: Daily macro series sync (DXY, DGS10, DGS2, CPIAUCSL, FEDFUNDS) using free API key (120 req/min).

- [ ] **Multi-Provider Fallback Pool & Token Bucket**
  - Rotate across free tiers: Alpaca (200 req/min) → Finnhub (60 req/min) → Tiingo → `yfinance`.
  - Add per-provider token-bucket rate limiter and exponential backoff.

---

## Phase 2: Storage & Database Optimization (Supermicro 7049A-T / 64GB RAM)

- [ ] **DuckDB Server Tuning (`stocky/core/database.py`)**
  - Apply `SET threads TO 32;`, `SET memory_limit = '32GB';`, `SET preserve_insertion_order = false;`.
  - Sort analytical tables by `(ticker, timestamp)` for zone-map pruning.

- [ ] **SQLite Concurrency Tuning (`stocky/core/database.py`)**
  - Enable `PRAGMA journal_mode = WAL;`, `PRAGMA synchronous = NORMAL;`, `PRAGMA cache_size = -64000;`, `PRAGMA temp_store = MEMORY;` to prevent lock contention between FastAPI, scheduler, and UI.

- [ ] **3-Tier Hot / Warm / Cold Storage**
  - **Hot (`tmpfs` RAM disk)**: 8–16GB RAM mount (`/mnt/stocky_ram`) for live tick buffers and intraday caches with 5-min NVMe sync.
  - **Warm (NVMe SSD)**: Active `stocky.duckdb` (last 30–90 days) + `simulation.db`.
  - **Cold (Partitioned Parquet + ZSTD)**: Archive history >30 days to `data/archive/year=YYYY/month=MM/*.parquet` (80–90% size reduction; queried directly by DuckDB).

---

## Phase 3: Server Deployment (Supermicro 7049A-T + RTX 2000)

- [ ] **Host Setup**
  - Provision Ubuntu Server 24.04 LTS (or Proxmox VE 8 VM/LXC) with ZFS (`compression=lz4`, `atime=off`, `recordsize=128K` for DuckDB/Parquet, `16K` for SQLite).
- [ ] **GPU & Local AI**
  - Install `nvidia-driver-550-server` + `nvidia-container-toolkit`.
  - Deploy Ollama pinned to RTX 2000 GPU (`llama3:8b` / `qwen2.5:14b`) and wire `AIBridge` + `AIReflector` to live Ollama endpoint.
  - Enable GPU-accelerated HuggingFace `ProsusAI/finbert` in `sentiment_feed.py`.
- [ ] **Remote Access & Always-On Daemons**
  - Configure `docker-compose.yml` with GPU pass-through and `restart: unless-stopped`.
  - Configure Tailscale mesh VPN + Caddy HTTPS reverse proxy for secure remote access.

---

## Phase 4: Live Trading & Strategy Hardening

- [ ] **Historical Walk-Forward Backtester**
  - Run multi-year out-of-sample backtests with T+2 settlement, slippage, and regime changes to validate factor weights before enabling live Alpaca capital.
- [ ] **Automated Trade Execution Loop**
  - Wire `CompositeFactorEngine` + `CapitalVelocityOptimizer` + `PortfolioDiversifier` + `CircuitBreaker` into an automated paper/live execution daemon.
- [ ] **Real-Time Alert Triggers**
  - Connect Discord webhook / Telegram bot credentials in `.env` and fire automatic alerts on `STRONG_BUY`, politician jurisdiction matches, and short-squeeze spikes.
