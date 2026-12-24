import numpy as np
from typing import Dict, List, Any

class MonteCarloStressTester:
    """
    Simulates 10,000 stochastic portfolio paths using Geometric Brownian Motion (GBM).
    Computes 95% & 99% Value-at-Risk (VaR), Expected Shortfall (CVaR),
    and replays historical systemic crash scenarios.
    """
    def __init__(self, paths: int = 10000, days: int = 30):
        self.paths = paths
        self.days = days

    def run_simulation(
        self,
        current_equity: float,
        daily_drift: float = 0.0004, # ~10% annual
        daily_vol: float = 0.012     # ~19% annual vol
    ) -> Dict[str, Any]:
        """Runs 10,000-path stochastic trajectory."""
        if current_equity <= 0:
            return {}

        dt = 1.0
        # Random standard normal shocks (paths x days)
        np.random.seed(42) # Reproducible baseline
        z = np.random.normal(0.0, 1.0, (self.paths, self.days))

        # Geometric Brownian Motion increments
        growth = np.exp((daily_drift - 0.5 * (daily_vol ** 2)) * dt + daily_vol * np.sqrt(dt) * z)

        # Price paths across days
        paths_matrix = np.zeros((self.paths, self.days + 1))
        paths_matrix[:, 0] = current_equity
        paths_matrix[:, 1:] = current_equity * np.cumprod(growth, axis=1)

        final_values = paths_matrix[:, -1]
        pnl = final_values - current_equity
        pct_returns = pnl / current_equity

        # Value-at-Risk (VaR)
        var_95_pct = float(abs(np.percentile(pct_returns, 5)) * 100.0)
        var_99_pct = float(abs(np.percentile(pct_returns, 1)) * 100.0)

        # Conditional VaR (Expected Shortfall CVaR) = average loss beyond 99th percentile
        tail_losses = pct_returns[pct_returns <= np.percentile(pct_returns, 1)]
        cvar_99_pct = float(abs(np.mean(tail_losses)) * 100.0) if len(tail_losses) > 0 else var_99_pct

        median_final = float(np.median(final_values))
        worst_path_loss = float(abs(np.min(pct_returns)) * 100.0)
        best_path_gain = float(np.max(pct_returns) * 100.0)

        # Quantile envelopes for visual fan chart (10th, 25th, 50th, 75th, 90th)
        percentile_bands = {
            "p10": [float(v) for v in np.percentile(paths_matrix, 10, axis=0)],
            "p25": [float(v) for v in np.percentile(paths_matrix, 25, axis=0)],
            "p50": [float(v) for v in np.percentile(paths_matrix, 50, axis=0)],
            "p75": [float(v) for v in np.percentile(paths_matrix, 75, axis=0)],
            "p90": [float(v) for v in np.percentile(paths_matrix, 90, axis=0)],
        }

        return {
            "current_equity": round(current_equity, 2),
            "simulated_days": self.days,
            "simulated_paths": self.paths,
            "median_equity": round(median_final, 2),
            "var_95_pct": round(var_95_pct, 2),
            "var_99_pct": round(var_99_pct, 2),
            "cvar_99_pct": round(cvar_99_pct, 2),
            "worst_case_drawdown_pct": round(worst_path_loss, 2),
            "best_case_gain_pct": round(best_path_gain, 2),
            "bands": percentile_bands,
            "historical_scenarios": self._replay_historical_crashes(current_equity)
        }

    def _replay_historical_crashes(self, current_equity: float) -> List[Dict[str, Any]]:
        """Calculates portfolio dollar impact under historical crash replay shocks."""
        crashes = [
            {"name": "2020 Covid Flash Crash", "duration": "23 Days", "benchmark_shock": -34.0, "defense_offset": 8.0},
            {"name": "2008 Lehman GFC Liquidity Freeze", "duration": "60 Days", "benchmark_shock": -48.0, "defense_offset": 5.0},
            {"name": "1973 OPEC Oil Embargo / Stagflation", "duration": "45 Days", "benchmark_shock": -28.0, "defense_offset": 14.0},
            {"name": "2022 Fed Rate Hike Multiple Compression", "duration": "90 Days", "benchmark_shock": -25.0, "defense_offset": 6.0}
        ]
        results = []
        for c in crashes:
            est_drawdown_pct = c["benchmark_shock"] + c["defense_offset"]
            projected_value = max(0.0, current_equity * (1.0 + (est_drawdown_pct / 100.0)))
            results.append({
                "scenario": c["name"],
                "duration": c["duration"],
                "projected_portfolio_drop": f"{est_drawdown_pct:.1f}%",
                "estimated_equity_bottom": round(projected_value, 2),
                "estimated_capital_loss": round(current_equity - projected_value, 2)
            })
        return results
