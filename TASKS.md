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

---

## Phase 5: Global Market Schema, Small-Account Fee Math & Signal Hardening

- [ ] **Global `StockMaster`, `ExchangeMaster` & `CorporateActions` Schema (DuckDB)**
  - Build `StockMaster` table (`ticker`, `name`, `exchange_mic`, `country`, `sector`, `currency`, `market_cap`, `listing_date`) to scan all global markets (US, ASX, UK, EU, Asia) instead of a flat watchlist.
  - Build `ExchangeMaster` table (`mic`, `country`, `currency`, `trading_hours_utc`, `settlement_days`) to enforce regional rules automatically (US T+1 vs. ASX T+2).
  - Build `CorporateActions` / `SecurityAdjustment` table for splits and dividends so historical charts and backtests stay adjustment-clean.

- [ ] **Brokerage Fee Ladder, FX Conversion Drag & Contra Rules (\$1,000 Starting Account)**
  - Model broker-specific commission ladders (e.g. CommSec/ASX flat fees, IBKR tiered, Alpaca zero-comm) and AUD/USD FX conversion fees (0.5%–0.7%).
  - Subtract exact round-trip fees + FX drag inside `CapitalVelocityOptimizer` so small-account trades (\$1,000 start) are blocked if fees wipe out expected profit.
  - Support regional contra settlement offsets for buy/sell pairs within the T+2 window.

- [ ] **CEO Scandal & Executive Governance Shock Detector**
  - Add dedicated entity-level news/social event flag detecting CEO resignations, SEC/ASIC fraud probes, lawsuits, and viral boycott spikes before -20% gap-downs.

- [ ] **Discourse-Gated Sentiment Weighting**
  - Auto-scale `factor_sentiment` weight by social mention volume so high-chatter tickers (`TSLA`, `NVDA`) get full sentiment alpha while quiet/low-discourse stocks ignore noisy low-volume chatter.

- [ ] **Order Book Supply/Demand Imbalance**
  - Ingest real-time bid/ask depth and order book imbalance for day-trading entries and wide-spread slippage avoidance.

- [ ] **MPT Cross-Asset Correlation Matrix & EMH Benchmark**
  - Add rolling covariance/correlation matrix alongside the 25% sector cap so Stocky avoids holding highly correlated assets across different labels (e.g., `XOM` + `CL=F`).
  - Benchmark all paper/live strategy returns directly against Buy-and-Hold (`SPY` / `ASX200`, EMH null hypothesis) net of fees and FX drag.

- [ ] **Optional n8n Webhook Sidecar**
  - Expose lightweight webhook endpoints in FastAPI so an n8n instance on the Supermicro 7049A-T can push X.com/Apify scrapes, news triggers, or custom alerts into Stocky without replacing the Python core.

---

## Phase 6: Event-Driven Learning (from legacy notes)

Built (see `stocky/events/`, `goal_planner.py`, `trade_tracker.py`, `peer_valuation.py`, `data_lifecycle.py`): article analyser, event ledger + event-study backfill, author credibility, 95% pre-news sell/buy rule, flat-fee goal reality check, recommendation/sell-review table, peer-relative undervaluation, daily high/low archive, token-bucket limiter, weekly listing diff.

- [x] **Wire event ledger into the pipeline** (`stocky/events/pipeline.py`): article → analyse → rate variables → store → `backfill_all` over every past event (benchmark-adjusted) → `learn()` weights → `forecast()` (expected %, lag, trendline) → `decide()` (95% pre-news rule) → `rank()`. Still to do: live RSS/API feeds feeding `ingest_article`, and plugging `forecast()` into `CompositeFactorEngine` as a factor.
- [x] **Country/category shock mapping** (`stocky/events/variables.py`: `SHOCKS`, `ticker_effect`): lockdown, tariff, sanction, war, rate hike, recall; positive and negative sector effects scaled by severity. Still to do: per-country mapping and auto-detect from news.
- [x] **Demand/supply variable set** (`score_variables`): stock demand vs supply, competitor, announcement, supply ability, social/political, FX, seasonality, social status, visibility, issues; media size acts as an amplifier. Still to do: feed real inputs and learn the weights from the event ledger.
- [x] **Start-up / stabilisation variable** (`stabilisation_profile`): days to settle and peak move after a spike or drop. Still to do: run it across all ledger events and store per-category averages.
- [x] **Company policy / contract odds** (`contract_odds`): heuristic from market-cap share, incumbency and policy weight. Still to do: real industry/contract data.
- [x] **Self-audit of wrong calls** (`recurring_failure_words`): words over-represented in failed calls. Still to do: store article text in the ledger and run on a schedule.
- [ ] **Per-source scheduled ingestion** (official APIs, RSS, licensed data; different sources for financials vs prices; hourly cadence capped at 200 req/min via `TokenBucket`; daily archive job using `split_for_archive`; weekly `diff_listings`; run only when markets/sources are online).
- [ ] **Not building**: rotating-IP/proxy crawling to evade blocks (e.g. FT). Use licensed feeds or official APIs/RSS instead.

