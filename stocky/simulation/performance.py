from typing import List, Dict, Any
import numpy as np
import pandas as pd

class PerformanceAnalytics:
    """Calculates quantitative risk-adjusted performance metrics."""
    @staticmethod
    def calculate_metrics(equity_series: List[float], risk_free_rate: float = 0.04) -> Dict[str, Any]:
        metrics = {
            "total_return_pct": 0.0,
            "annualized_return_pct": 0.0,
            "sharpe_ratio": 0.0,
            "sortino_ratio": 0.0,
            "max_drawdown_pct": 0.0,
            "calmar_ratio": 0.0,
            "volatility_annualized": 0.0
        }

        if len(equity_series) < 2:
            return metrics

        s = pd.Series(equity_series)
        initial_val = s.iloc[0]
        final_val = s.iloc[-1]

        total_return = (final_val - initial_val) / initial_val
        metrics["total_return_pct"] = round(total_return * 100.0, 2)

        # Daily percentage returns
        daily_returns = s.pct_change().dropna()
        if len(daily_returns) == 0:
            return metrics

        mean_return = daily_returns.mean()
        std_return = daily_returns.std()

        # Annualized metrics assuming 252 trading days
        ann_return = mean_return * 252
        ann_vol = std_return * np.sqrt(252) if std_return > 0 else 1e-6
        metrics["annualized_return_pct"] = round(ann_return * 100.0, 2)
        metrics["volatility_annualized"] = round(ann_vol * 100.0, 2)

        # Sharpe Ratio
        rf_daily = risk_free_rate / 252
        excess_returns = daily_returns - rf_daily
        sharpe = (excess_returns.mean() / (std_return if std_return > 0 else 1e-6)) * np.sqrt(252)
        metrics["sharpe_ratio"] = round(float(sharpe), 2)

        # Sortino Ratio (downside deviation only)
        downside_returns = daily_returns[daily_returns < 0]
        downside_std = downside_returns.std() * np.sqrt(252) if len(downside_returns) > 1 else 1e-6
        sortino = (ann_return - risk_free_rate) / (downside_std if downside_std > 0 else 1e-6)
        metrics["sortino_ratio"] = round(float(sortino), 2)

        # Maximum Drawdown
        cum_max = s.cummax()
        drawdowns = (s - cum_max) / cum_max
        max_dd = abs(float(drawdowns.min()))
        metrics["max_drawdown_pct"] = round(max_dd * 100.0, 2)

        # Calmar Ratio
        calmar = (ann_return / max_dd) if max_dd > 0 else 0.0
        metrics["calmar_ratio"] = round(float(calmar), 2)

        return metrics
