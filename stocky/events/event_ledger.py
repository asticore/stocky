import json
import re
import sqlite3
from datetime import datetime
from typing import Any, Dict, List, Optional

import pandas as pd

from stocky.core.database import get_sqlite_connection

CATEGORY_KEYWORDS: Dict[str, List[str]] = {
    "earnings": ["earnings", "revenue", "profit", "guidance", "quarterly", "eps"],
    "regulation_lockdown": ["lockdown", "ban", "tariff", "sanction", "regulation", "recall", "shutdown"],
    "product_announcement": ["launch", "unveil", "announce", "patent", "approval", "contract"],
    "supply_chain": ["shortage", "supply", "factory", "shipping", "port", "strike"],
    "legal_scandal": ["lawsuit", "fraud", "probe", "resign", "scandal", "investigation"],
    "macro_fx": ["rate", "inflation", "currency", "dollar", "yield"],
    "demand": ["demand", "sales", "orders", "backlog", "record"],
    "war_geopolitics": ["war", "conflict", "missile", "embargo", "invasion"],
}
POSITIVE = ["beat", "surge", "record", "approval", "growth", "wins", "upgrade", "expands", "profit"]
NEGATIVE = ["miss", "plunge", "fraud", "lawsuit", "recall", "ban", "downgrade", "shortage", "probe", "resign", "loss"]
DRAMA = ["shocking", "explosive", "bombshell", "meltdown", "skyrocket", "crash", "doom", "moon", "massive"]


def _count(text: str, words: List[str]) -> int:
    return sum(len(re.findall(r"\b" + re.escape(w) + r"\w*", text)) for w in words)


def analyse_article(title: str, body: str = "") -> Dict[str, Any]:
    """Word-based article analyser: category, estimated direction, severity %, drama score."""
    text = f"{title} {body}".lower()
    scores = {cat: _count(text, kws) for cat, kws in CATEGORY_KEYWORDS.items()}
    category = max(scores, key=scores.get) if any(scores.values()) else "general"

    pos, neg = _count(text, POSITIVE), _count(text, NEGATIVE)
    if pos == neg:
        direction = "FLAT"
    else:
        direction = "UP" if pos > neg else "DOWN"

    words = max(1, len(text.split()))
    drama_hits = _count(text, DRAMA)
    drama_score = round(min(1.0, drama_hits / max(1.0, words / 25.0)), 3)
    severity = round(min(100.0, 10.0 + (pos + neg) * 12.0 + drama_hits * 5.0), 1)
    return {"category": category, "est_direction": direction, "severity_pct": severity, "drama_score": drama_score}


_SIGN = {"UP": 1.0, "DOWN": -1.0, "FLAT": 0.0}


class EventLedger:
    """
    Stores every article/event with (category, est direction, real direction, severity %,
    likelihood %, announced, affected) and learns from realised price moves.
    """

    def __init__(self, conn: Optional[sqlite3.Connection] = None):
        self.conn = conn or get_sqlite_connection()
        self.conn.row_factory = sqlite3.Row
        self._init()

    def _init(self):
        cur = self.conn.cursor()
        cur.execute("""
        CREATE TABLE IF NOT EXISTS news_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL,
            category TEXT NOT NULL,
            est_direction TEXT NOT NULL,
            real_direction TEXT,
            severity_pct REAL NOT NULL,
            likelihood_pct REAL NOT NULL,
            announced_at TEXT NOT NULL,
            affected_at TEXT,
            realised_pct REAL,
            author TEXT,
            url TEXT,
            headline TEXT,
            variables_json TEXT
        )""")
        existing = {r["name"] for r in cur.execute("PRAGMA table_info(news_events)").fetchall()}
        for col in ("headline", "variables_json"):
            if col not in existing:
                cur.execute(f"ALTER TABLE news_events ADD COLUMN {col} TEXT")
        cur.execute("""
        CREATE TABLE IF NOT EXISTS author_stats (
            author TEXT PRIMARY KEY,
            articles INTEGER NOT NULL DEFAULT 0,
            drama_articles INTEGER NOT NULL DEFAULT 0
        )""")
        self.conn.commit()

    # ---------- author credibility ----------
    def record_author_article(self, author: str, drama_score: float, drama_threshold: float = 0.2):
        cur = self.conn.cursor()
        cur.execute("INSERT OR IGNORE INTO author_stats (author) VALUES (?)", (author,))
        cur.execute(
            "UPDATE author_stats SET articles = articles + 1, drama_articles = drama_articles + ? WHERE author = ?",
            (1 if drama_score >= drama_threshold else 0, author),
        )
        self.conn.commit()

    def author_credibility(self, author: Optional[str]) -> float:
        """Laplace-smoothed: unknown author = 0.5; habitual drama author trends toward 0."""
        if not author:
            return 0.5
        row = self.conn.execute("SELECT articles, drama_articles FROM author_stats WHERE author = ?", (author,)).fetchone()
        if not row:
            return 0.5
        return round(1.0 - (row["drama_articles"] + 1) / (row["articles"] + 2), 3)

    # ---------- events ----------
    def add_event(
        self, ticker: str, category: str, est_direction: str, severity_pct: float,
        likelihood_pct: float, announced_at: datetime, author: Optional[str] = None, url: Optional[str] = None,
        headline: Optional[str] = None, variables: Optional[Dict[str, float]] = None,
    ) -> int:
        cur = self.conn.cursor()
        cur.execute(
            """INSERT INTO news_events (ticker, category, est_direction, severity_pct, likelihood_pct,
               announced_at, author, url, headline, variables_json) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (ticker, category, est_direction, severity_pct, likelihood_pct, announced_at.isoformat(), author, url,
             headline, json.dumps(variables) if variables else None),
        )
        self.conn.commit()
        return int(cur.lastrowid)

    def unresolved_events(self) -> List[sqlite3.Row]:
        return self.conn.execute("SELECT id, ticker, announced_at FROM news_events WHERE realised_pct IS NULL").fetchall()

    def resolved_with_variables(self) -> List[Dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT variables_json, realised_pct FROM news_events WHERE realised_pct IS NOT NULL AND variables_json IS NOT NULL"
        ).fetchall()
        return [{"variables": json.loads(r["variables_json"]), "realised_pct": r["realised_pct"]} for r in rows]

    def resolve_event(self, event_id: int, real_direction: str, realised_pct: float, affected_at: datetime):
        self.conn.execute(
            "UPDATE news_events SET real_direction = ?, realised_pct = ?, affected_at = ? WHERE id = ?",
            (real_direction, realised_pct, affected_at.isoformat(), event_id),
        )
        self.conn.commit()

    def backfill_from_prices(self, event_id: int, closes: pd.Series, horizon_days: int = 10,
                             benchmark: Optional[pd.Series] = None) -> Optional[Dict[str, Any]]:
        """
        Event study: find the largest move within `horizon_days` after the announcement and write real
        direction/% and lag back to the event. If `benchmark` (e.g. SPY closes) is given, the market's own
        move over the same window is subtracted so market-wide days aren't credited to the article.
        """
        row = self.conn.execute("SELECT announced_at FROM news_events WHERE id = ?", (event_id,)).fetchone()
        if not row:
            return None
        announced = pd.Timestamp(row["announced_at"])
        window = closes[closes.index >= announced].iloc[: horizon_days + 1]
        if len(window) < 2:
            return None
        moves = (window / float(window.iloc[0]) - 1.0) * 100.0
        if benchmark is not None:
            bench = benchmark.reindex(window.index).ffill().bfill()
            moves = moves - (bench / float(bench.iloc[0]) - 1.0) * 100.0
        idx = moves.abs().idxmax()
        pct = float(moves.loc[idx])
        direction = "UP" if pct > 0 else ("DOWN" if pct < 0 else "FLAT")
        self.resolve_event(event_id, direction, round(pct, 3), idx.to_pydatetime())
        return {"real_direction": direction, "realised_pct": round(pct, 3), "lag_days": (idx - window.index[0]).days}

    # ---------- learning ----------
    def category_stats(self) -> List[Dict[str, Any]]:
        """Per category: avg move IN THE ESTIMATED DIRECTION (so UP and DOWN calls don't cancel), lag, hit rate."""
        rows = self.conn.execute(
            """SELECT category, est_direction, real_direction, severity_pct, realised_pct, announced_at, affected_at
               FROM news_events WHERE realised_pct IS NOT NULL"""
        ).fetchall()
        buckets: Dict[str, Dict[str, list]] = {}
        for r in rows:
            b = buckets.setdefault(r["category"], {"dir_pct": [], "sev": [], "lag": [], "hit": []})
            sign = _SIGN.get(r["est_direction"], 0.0)
            if sign != 0.0:
                b["dir_pct"].append(r["realised_pct"] * sign)
            b["sev"].append(r["severity_pct"])
            lag = (datetime.fromisoformat(r["affected_at"]) - datetime.fromisoformat(r["announced_at"])).total_seconds() / 3600.0
            b["lag"].append(lag)
            b["hit"].append(1 if r["est_direction"] == r["real_direction"] else 0)
        out = []
        for cat, b in buckets.items():
            n = len(b["hit"])
            dn = len(b["dir_pct"])
            out.append({
                "category": cat,
                "samples": n,
                "avg_move_pct": round(sum(b["dir_pct"]) / dn, 3) if dn else 0.0,
                "avg_severity_pct": round(sum(b["sev"]) / n, 2),
                "avg_lag_hours": round(sum(b["lag"]) / n, 2),
                "hit_rate": round((sum(b["hit"]) + 1) / (n + 2), 3),  # Laplace smoothing
            })
        return sorted(out, key=lambda x: x["samples"], reverse=True)

    def predict(self, category: str, severity_pct: float, author: Optional[str] = None,
                est_direction: str = "UP") -> Dict[str, Any]:
        """Signed expected % move, lag and likelihood for a new article, scaled by severity and author credibility."""
        stats = {s["category"]: s for s in self.category_stats()}
        s = stats.get(category)
        credibility = self.author_credibility(author)
        if not s:
            return {"expected_move_pct": 0.0, "expected_lag_hours": None, "likelihood": round(0.5 * credibility, 3),
                    "samples": 0, "credibility": credibility}
        scale = severity_pct / s["avg_severity_pct"] if s["avg_severity_pct"] else 1.0
        return {
            "expected_move_pct": round(s["avg_move_pct"] * scale * _SIGN.get(est_direction, 0.0), 3),
            "expected_lag_hours": s["avg_lag_hours"],
            "likelihood": round(s["hit_rate"] * credibility, 3),
            "samples": s["samples"],
            "credibility": credibility,
        }


def timing_action(prob_up: float, prob_down: float, threshold: float = 0.95) -> str:
    """Sell BEFORE news lands when down-likelihood >= threshold; buy before good news when up-likelihood >= threshold."""
    if prob_down >= threshold:
        return "SELL_BEFORE_NEWS"
    if prob_up >= threshold:
        return "BUY_BEFORE_NEWS"
    return "HOLD"
