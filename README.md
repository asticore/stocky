# 📈 Stocky // Advanced Quantitative Workstation & Simulation Engine

> **Mission**: Build and accumulate real, lasting assets by deploying capital across market fluctuations — trading back and forth through volatility cycles until more productive and hard assets are owned.

🌐 **Live Interactive Visual Preview**: [`https://asticore.github.io/stocky/`](https://asticore.github.io/stocky/) *(enable GitHub Pages → Deploy from branch `main` / `/docs` in repo Settings, or open [`docs/index.html`](docs/index.html) locally)*

Stocky is an open-source, self-hosted quantitative trading terminal modeled after institutional research desks. It detects undervalued growth plays, **Steve Eisman-style "Big Short" structural weaknesses & crash insurance**, and **sovereign economic collapse risks (like the 1991 USSR ruble collapse)** — while respecting your **actual capital tier** so it only recommends strategies you have enough capital in the bet to execute and coaches you up the ladder. It also supports plugging in custom **Skills, LLMs, and MCP servers**. It combines multi-source signal ingestion—**US Congressional STOCK Act disclosures**, **Geopolitical War & Flow-on Cascades (Middle East/Iran -> Oil -> Rates -> Sectors)**, **Alternative Data (Satellite parking lot fill, credit card spend velocity, store openings)**, **Intraday Diurnal Flow (Morning dip vs. Power Hour ramp)**, **Macro Regimes (DXY, 10Y Yields)**, and **Intrinsic Valuation (DCF, F-Score)**—into a unified station with realistic **T+2 clearing settlement**, direct **Commodity trading**, and a **Capital Compounding Velocity Optimizer**.

---

## 🌟 Expanded Factor Matrix ("The Extended String of Factors")

Stocky normalizes all factor signals into cross-sectional percentiles and synthesizes them into actionable composite ratings:

```
Composite Score = Σ (w_k * Percentile(Factor_k))
```

```mermaid
flowchart TD
    subgraph Ingestion ["1. Signal Ingestion & Causal Engines"]
        F1["🏛️ Congressional Alpha<br/>(STOCK Act Disclosures & Committee Multiplier)"]
        F2["🌍 Geopolitical War Flow<br/>(Iran/Middle East -> Oil -> Shipping -> Rates -> Sectors)"]
        F3["🛰️ Alternative Data<br/>(Satellite Parking Lot Fill, Card Spend, Expansions, Disasters)"]
        F4["⏱️ Intraday Session Flow<br/>(Morning Dip vs Power Hour Ramp & 95% VaR)"]
        F5["🌐 Macroeconomic Regime<br/>(DXY Dollar, 10Y Yield, CPI, Spread)"]
        F6["💬 Social Sentiment<br/>(X / Twitter, Reddit, FOMO Exhaustion Guard)"]
        F7["💎 Intrinsic Valuation<br/>(5-Yr DCF Fair Value & Piotroski F-Score)"]
    end

    subgraph Optimization ["2. Quantitative Optimizers"]
        VelocityOpt["⚡ Compounding Velocity Optimizer<br/>(10% in 1 day recycled 3x vs 50% in 14 days)"]
        RiskDiv["⚖️ Cross-Market Diversifier<br/>(25% Sector Caps & Herfindahl HHI Index)"]
        Settlement["⏳ T+2 Clearing Engine<br/>(Unsettled Cash Queue & Free-Riding Prevention)"]
    end

    subgraph Simulation ["3. Execution & Paper Broker"]
        PaperBroker["Event-Driven Broker<br/>(Equities + Commodities: Oil, Gold, Silver, Gas)"]
    end

    subgraph UI ["4. Interface & AI"]
        Terminal["Bloomberg-Style Terminal UI<br/>(Sankey Causal Graphs, Radar Charts, Day/Long Horizon)"]
        AI["🤖 AI Quantitative Advisor<br/>(Local Ollama / OpenAI / Claude API Bridge)"]
    end

    Ingestion --> VelocityOpt
    VelocityOpt --> RiskDiv
    RiskDiv --> PaperBroker
    PaperBroker --> Settlement
    PaperBroker --> Terminal
    Terminal --> AI
```

### The 9 Factors Explained

1. **🏛️ Politician Alpha Factor (`factor_politician`)**:
   - Ingests US House and Senate Periodic Transaction Reports (PTRs).
   - $1.5\times$ committee oversight jurisdiction multiplier (e.g. Armed Services trading defense stocks).
   - $0.95^{\text{lag}}$ filing lag penalty for delayed reports.

2. **🌍 Geopolitical War & Flow-on Cascades (`factor_geopolitical_flow`)**:
   - Models causal macro shockwaves:
     $$\text{Conflict (Iran/Middle East)} \longrightarrow \text{Oil Surge (+14\%)} \longrightarrow \text{Shipping/Bunker Inflation (+45\%)} \longrightarrow \text{Hawkish Rates (+40bps)} \longrightarrow \text{Sector Rotation}$$
   - Rotates capital into beneficiaries (Energy, Defense, Gold) and flags vulnerable sectors (Airlines, Consumer Discretionary).
   - Includes interactive Sankey flow diagram in the terminal.

3. **🛰️ Alternative Data: Satellite, Foot Traffic & Spend (`factor_alternative_data`)**:
   - Ingests satellite imagery proxies: retail store parking lot fill rate % vs. 3-year historical baseline.
   - Consumer credit and debit card transaction velocity.
   - Physical footprint expansion rate (net new store openings).
   - Extreme weather and natural disaster drag (hurricanes in Gulf Coast refining hubs, freezes).
   - Real-time X / Twitter viral sentiment acceleration.

4. **⏱️ Intraday Diurnal Flow (`factor_intraday_flow`)**:
   - Solves the intraday session pattern: Identifies equities that consistently start lower at the morning open (9:30–10:15 AM EST) and ramp into Power Hour close (3:00–4:00 PM EST).
   - Calculates historical EOD ramp probability, opening range edge, and 95% 1-day Value-at-Risk (VaR).

5. **⚡ Capital Compounding Velocity Optimizer (`velocity_optimizer.py`)**:
   - Solves the capital turnover dilemma:
     $$\text{Daily Velocity} = (1 + \text{Target Gain})^{\frac{1}{\text{Holding Days}}} - 1$$
   - Demonstrates that a **10% payout in 1 day** recycled 3 consecutive times yields **+33.1%** in 3 days, easily outperforming a **50% gain locked up for 14 days** (2.93%/day).
   - Outputs exact target exit prices, trailing stop-losses, and expected payout dates.

6. **⚖️ Cross-Market Sector Diversifier (`portfolio_optimizer.py`)**:
   - Prevents all-in category concentration risk.
   - Strictly enforces a **25% sector ceiling** across categories (Tech, Energy, Financials, Commodities, Healthcare).
   - Computes the Herfindahl-Hirschman Index (HHI) to flag dangerously concentrated portfolios.

7. **⏳ T+2 Clearing Settlement Mechanics (`settlement.py`)**:
   - Models realistic SEC/FINRA clearing settlement rules.
   - When shares or commodities are sold, proceeds enter an **Unsettled Cash Queue** for 2 days before unlocking for non-margin re-investment, preventing free-riding violations.

8. **💎 Intrinsic Valuation & DCF Quality (`factor_valuation`)**:
   - 5-Year automated Discounted Cash Flow model with dynamic terminal value.
   - 9-point Piotroski F-Score evaluating balance sheet health.

9. **🤖 Pluggable Skills, LLMs & MCP Servers (`extensions.py` & `config/extensions.json`)**:
   - Attach multiple **LLMs** (local Ollama, OpenAI, Anthropic, Gemini, custom endpoints), **MCP Servers** (Capitol Trades MCP, SEC EDGAR MCP, FRED MCP), and **custom quantitative Skills** directly from the terminal UI.

10. **🎯 Steve Eisman / "Big Short" Structural Weakness & Crash Insurance (`structural_weakness.py`)**:
    - Hunts for hidden anomalies and divergences where surface prices look calm while delinquencies, refinancing walls, or cash-flow/earnings gaps deteriorate.
    - Suggests asymmetric bets against fragile sectors (Inverse ETFs like `SQQQ`/`SRS`/`SH`, defined-risk OTM puts, tail-risk crash insurance).

11. **📉 Sovereign & Economic Collapse Analyzer (`economy_collapse.py`)**:
    - Benchmarks modern economies against historic collapses (**1991 USSR Ruble Collapse**, **1923 Weimar Hyperinflation**, **2001 Argentina Default**, **2008 Iceland**) to measure fiat debasement risk and guide rotation out of failing paper currency into real, productive assets.

12. **📈 Capital-Gated Progression & Asset Accumulation (`capital_tiers.py`)**:
    - Enforces realistic capital gates so Stocky never suggests shorts, options insurance, or PDT day trading until you have enough capital in the bet (`$2,500` unlocks inverse ETFs & crash insurance; `$25,000` clears PDT & unlocks direct shorting; `$100,000+` unlocks full macro hedge & real-asset sweep).
    - Guides step-by-step development: leveraging market fluctuations trading back and forth to grow capital and own more real assets.

---

## 🛠️ Direct Commodity Trading

Stocky supports direct simulated trading in core commodities:
- `CL=F`: WTI Crude Oil Futures
- `GC=F`: Gold Futures (Safe-haven hedge)
- `SI=F`: Silver Futures
- `NG=F`: Natural Gas Futures
- `HG=F`: Copper Futures (Economic bellwether)

---

## 🖥️ Server Hardware Specs & Software Stack

### Hardware Requirements Matrix

| Component | Minimum | Recommended | User Server Profile (Supermicro 7049A-T) |
|---|---|---|---|
| **System** | Modern PC / Mac / Mini-PC | Workstation / Homelab Server | **Supermicro SuperServer 7049A-T (Dual Socket LGA-3647)** |
| **CPU** | 4 Cores / 8 Threads | 8–16 Cores | **Dual 18-Core Intel Xeon (36 Cores / 72 Threads)** 🚀 |
| **RAM** | 16 GB | 32 GB DDR4/DDR5 | **64 GB DDR4 ECC RAM** (Ultra-ample for in-memory DuckDB) |
| **GPU** | Optional (CPU fallback) | NVIDIA 8GB+ (CUDA) | **NVIDIA RTX 2000 (CUDA Accelerated for FinBERT & Ollama)** |
| **Storage** | 20 GB SSD | 100 GB NVMe SSD | NVMe / Enterprise SAS/SATA SSD |
| **OS** | macOS / Linux / WSL2 | Ubuntu Server 22.04/24.04 LTS | **Ubuntu Server 22.04 / 24.04 LTS** or **Proxmox VE 8** |

> **⚡ Hardware Assessment for Supermicro 7049A-T**:
> - **Dual 18-Core Xeons (72 Threads)**: Runs full 10,000-path Monte Carlo simulations, parallel DuckDB factor aggregation, and concurrent data scrapers with near-instant execution.
> - **64 GB DDR4**: Eliminates memory bottleneck; caches multi-year daily/tick data in RAM without swapping.
> - **NVIDIA RTX 2000**: Offloads HuggingFace `FinBERT` sentiment scoring and local LLM inference via Ollama (`llama3:8b`, `mistral:7b`, `qwen2.5:7b`) to GPU VRAM with zero CPU drag.

---

### Recommended Server Software Stack

#### 1. Operating System
- **Base OS**: Ubuntu Server 24.04 LTS or 22.04 LTS (clean, stable server kernel).
- *Alternative*: Proxmox VE 8.x (if running Stocky inside an isolated LXC container or VM).

#### 2. GPU Acceleration Drivers & Container Toolkit
Install NVIDIA driver and container toolkit for RTX 2000 pass-through:
```bash
# 1. Install NVIDIA drivers
sudo apt update && sudo apt install -y nvidia-driver-550-server

# 2. Install NVIDIA Container Toolkit (for Docker GPU pass-through)
curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey | sudo gpg --dearmor -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg
curl -s -L https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list | \
  sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' | \
  sudo tee /etc/apt/sources.list.d/nvidia-container-toolkit.list
sudo apt update && sudo apt install -y nvidia-container-toolkit
sudo nvidia-ctk runtime configure --runtime=docker
sudo systemctl restart docker
```

#### 3. Local AI Engine (Ollama on GPU)
Install Ollama natively on host or in Docker to run local quantitative meta-learning:
```bash
curl -fsSL https://ollama.com/install.sh | sh
# Pull quant analysis model (runs directly in RTX 2000 VRAM):
ollama run llama3:8b
```

#### 4. Container & Process Management
- **Docker Engine & Docker Compose**: Runs Stocky UI + API + Background Schedulers isolated with auto-restart.
- **Systemd**: Keeps background ingestion daemons running 24/7 across server reboots.

#### 5. Secure Remote Access & Reverse Proxy
- **Tailscale**: Zero-config private VPN mesh network to securely access your Stocky terminal from phone, laptop, or home without exposing ports.
- **Caddy Server** (or Cloudflare Tunnel): Automatic HTTPS reverse proxy to `http://localhost:8501`.

---

## 🚀 Quick Start

### 1. Requirements
- Python 3.11 or 3.12 (macOS / Linux)
- `uv` (recommended) or standard `pip`

### 2. Setup Virtual Environment & Install
```bash
cd stocky
uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install -r requirements.txt
```

### 3. Launch the Terminal Dashboard
```bash
streamlit run stocky/ui/app.py
```
Open your browser at `http://localhost:8501`.

### 4. Launch the REST API
```bash
python -m uvicorn stocky.api.app:app --host 0.0.0.0 --port 8000 --reload
```

### 5. Run All 33 Tests
```bash
pytest tests/ -v
```

---

## 🛡️ License
MIT License. Built for autonomous research, paper trading, and multi-factor strategy simulation.
