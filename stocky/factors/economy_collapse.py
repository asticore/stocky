from typing import Dict, List, Any

class EconomicCollapseAnalyzer:
    """
    Sovereign & Macroeconomic Collapse Analyzer.
    Evaluates currency debasement, fiscal spirals, energy/export shocks, and institutional
    breakdown by benchmarking live economies against historic collapses (e.g., 1991 USSR
    collapse where ruble savings went worthless, 1923 Weimar, 2001 Argentina).
    Outputs real-asset preservation playbooks.
    """
    def __init__(self):
        self.historical_templates = [
            {
                "event": "1991 USSR Economic & Ruble Collapse",
                "trigger": "1986 Oil price collapse (-65%) + unsustainable military spend + centrally fixed prices + monetary printing",
                "currency_loss_pct": 99.5,
                "peak_inflation_pct": 2500.0,
                "what_went_worthless": "Soviet Ruble cash deposits, state bonds, unbacked domestic paper claims",
                "what_preserved_wealth": "Hard foreign currency, physical Gold, Energy/Oil export assets, real land & productive factories"
            },
            {
                "event": "2001 Argentina Corralito & Sovereign Default",
                "trigger": "Unsustainable USD peg + fiscal deficits + bank run + forced peso conversion",
                "currency_loss_pct": 75.0,
                "peak_inflation_pct": 140.0,
                "what_went_worthless": "Frozen domestic bank deposits, sovereign peso debt",
                "what_preserved_wealth": "Offshore USD/CHF, Gold, agricultural export commodities"
            },
            {
                "event": "1923 Weimar Republic Hyperinflation",
                "trigger": "War reparations + industrial Ruhr halt + direct central bank monetization of deficits",
                "currency_loss_pct": 99.99,
                "peak_inflation_pct": 29500.0,
                "what_went_worthless": "Paper Reichsmark, fixed-rate mortgages/bonds, cash savings",
                "what_preserved_wealth": "Exporting industrial equities, Gold, Silver, real estate with fixed local debt"
            },
            {
                "event": "2008 Iceland Banking System Collapse",
                "trigger": "Banking assets reached 10x GDP + wholesale short-term FX funding freeze",
                "currency_loss_pct": 55.0,
                "peak_inflation_pct": 18.6,
                "what_went_worthless": "Domestic bank equities (Kaupthing/Landsbanki/Glitnir = -100%)",
                "what_preserved_wealth": "Foreign currency assets, energy/geothermal infrastructure, Gold"
            }
        ]

        # Monitored sovereign stress profiles
        self.economies = {
            "USSR (1991 Baseline)": {
                "debt_to_gdp": 115.0, "fiscal_deficit_pct": 22.0, "inflation_pct": 140.0,
                "fx_debasement_5y_pct": 95.0, "commodity_export_dep": 0.90, "supply_breakdown": 0.95
            },
            "United States (USD)": {
                "debt_to_gdp": 124.0, "fiscal_deficit_pct": 6.4, "inflation_pct": 3.1,
                "fx_debasement_5y_pct": 18.0, "commodity_export_dep": 0.15, "supply_breakdown": 0.15
            },
            "Eurozone (EUR)": {
                "debt_to_gdp": 89.0, "fiscal_deficit_pct": 3.5, "inflation_pct": 2.4,
                "fx_debasement_5y_pct": 14.0, "commodity_export_dep": 0.25, "supply_breakdown": 0.22
            },
            "Japan (JPY)": {
                "debt_to_gdp": 255.0, "fiscal_deficit_pct": 5.2, "inflation_pct": 2.6,
                "fx_debasement_5y_pct": 34.0, "commodity_export_dep": 0.30, "supply_breakdown": 0.10
            },
            "Emerging Market High-Debt": {
                "debt_to_gdp": 92.0, "fiscal_deficit_pct": 8.5, "inflation_pct": 28.0,
                "fx_debasement_5y_pct": 62.0, "commodity_export_dep": 0.70, "supply_breakdown": 0.55
            }
        }

    def analyze_economies(self) -> List[Dict[str, Any]]:
        """Computes Sovereign Collapse Fragility Score (0-100) and survival rotation playbook."""
        report = []
        for name, m in self.economies.items():
            # Weighted fragility score (0-100)
            score = (
                min(250.0, m["debt_to_gdp"]) * 0.12 +
                min(25.0, m["fiscal_deficit_pct"]) * 1.1 +
                min(100.0, m["inflation_pct"]) * 0.22 +
                min(100.0, m["fx_debasement_5y_pct"]) * 0.18 +
                m["commodity_export_dep"] * 10.0 +
                m["supply_breakdown"] * 15.0
            )
            score = round(min(100.0, score), 1)

            if score >= 75:
                regime = "🚨 SYSTEMIC COLLAPSE RISK"
                playbook = "Exit fiat cash completely -> Physical Gold (GC=F), Energy (CL=F), Hard-Currency Producers"
            elif score >= 45:
                regime = "⚠️ CURRENCY DEBASEMENT STRESS"
                playbook = "Overweight Real Assets (Gold, Copper, Energy, High-FCF Multinationals); avoid long nominal bonds"
            else:
                regime = "🟡 MODERATE FISCAL PRESSURE"
                playbook = "Balanced growth equities + 10-15% hard asset / commodity inflation hedge"

            report.append({
                "economy": name,
                "fragility_score": score,
                "debt_to_gdp_pct": m["debt_to_gdp"],
                "fiscal_deficit_pct": m["fiscal_deficit_pct"],
                "inflation_pct": m["inflation_pct"],
                "fx_loss_5y_pct": m["fx_debasement_5y_pct"],
                "regime": regime,
                "preservation_playbook": playbook
            })

        report.sort(key=lambda x: x["fragility_score"], reverse=True)
        return report

    def get_historical_templates(self) -> List[Dict[str, Any]]:
        return self.historical_templates
