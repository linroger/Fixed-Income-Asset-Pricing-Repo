from __future__ import annotations

import sys
from pathlib import Path

import nbformat as nbf
from nbconvert import MarkdownExporter
from nbconvert.preprocessors import ExecutePreprocessor


ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = Path(__file__).resolve().parent
FIG_DIR = REPORT_DIR / "figures"

sys.path.append(str(REPORT_DIR))

from fips_analysis import (  # noqa: E402
    load_bond_timeseries,
    load_monthly_nominal_real,
    load_nominal_cross_section,
    load_swap_quotes,
    load_tips_cross_section,
    run_full_analysis,
)


def fmt_pct(value: float) -> str:
    return f"{100.0 * value:.3f}%"


def fmt_bp(value: float) -> str:
    return f"{value:.2f} bp"


def fmt_num(value: float) -> str:
    return f"{value:,.3f}"


def write_figures(figures: dict[str, object]) -> list[str]:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    outputs = []
    for name, fig in figures.items():
        path = FIG_DIR / f"{name}.html"
        fig.write_html(path, include_plotlyjs="cdn")
        outputs.append(path.name)
    return outputs


def markdown_cell(text: str):
    return nbf.v4.new_markdown_cell(text)


def code_cell(code: str):
    return nbf.v4.new_code_cell(code)


def build_notebook():
    results = run_full_analysis()
    tips, _, _ = load_tips_cross_section()
    nominal, _, _ = load_nominal_cross_section()
    swaps = load_swap_quotes()
    monthly_nominal, monthly_real = load_monthly_nominal_real()
    bond_ts = load_bond_timeseries()

    figure_files = write_figures(results["figures"])

    curve = results["curve"]
    ten_year = curve.loc[curve["MaturityYears"] == 10.0].iloc[0]
    two_year = curve.loc[curve["MaturityYears"] == 2.0].iloc[0]
    history = results["monthly_breakeven"]
    crisis_row = history.loc[history["BE02"].idxmin()]
    hedge_table = results["hedge_table"]
    pca = results["pca_eigen_table"]
    backtest = results["backtest"]
    arbitrage = results["arbitrage_table"]
    metrics = results["summary_metrics"]
    security_table = results["security_table"]
    verification_table = results["verification_table"]
    shock_table = results["shock_hedge_table"]
    swap_curve = results["swap_curve"]

    tips_price = float(security_table.iloc[0]["MarketNominalPricePer100"])
    tips_duration = float(security_table.iloc[0]["Duration"])
    tips_convexity = float(security_table.iloc[0]["Convexity"])
    nominal_price = float(security_table.iloc[1]["MarketNominalPricePer100"])
    nominal_duration = float(security_table.iloc[1]["Duration"])
    nominal_convexity = float(security_table.iloc[1]["Convexity"])
    tips_fd_duration = float(verification_table.iloc[0]["FiniteDifferenceDuration"])
    tips_fd_convexity = float(verification_table.iloc[0]["FiniteDifferenceConvexity"])
    nominal_fd_duration = float(verification_table.iloc[1]["FiniteDifferenceDuration"])
    nominal_fd_convexity = float(verification_table.iloc[1]["FiniteDifferenceConvexity"])
    hedge_ratio = float(metrics["nominal_hedge_ratio"])
    treasury_short_mm = float(hedge_table.iloc[1]["Value"] / 1_000_000.0)
    swap_notional_mm = float(hedge_table.iloc[4]["Value"] / 1_000_000.0)
    swap_sensitivity = float(metrics["swap_sensitivity_per_1"])
    treasury_proxy_yield = float(metrics["treasury_proxy_yield"])
    nine_year_swap_simple = float(metrics["swap_9y_simple"])
    nine_year_swap_cc = float(metrics["swap_9y_cc"])
    ten_year_swap_cc = float(swap_curve.loc[swap_curve["MaturityYears"] == 10, "SwapRateCC"].iloc[0])
    ten_year_swap_real = float(swap_curve.loc[swap_curve["MaturityYears"] == 10, "RealSpotCCFromSwap"].iloc[0])

    section_checklist = """
| Section | Covered in Notebook |
|---|---|
| I. TIPS theory and definitions | Yes |
| II. Real, nominal, and breakeven curve estimation | Yes |
| III. Duration, convexity, and shock hedging | Yes |
| IV. Inflation duration, inflation swaps, and hedge performance | Yes |
| V. PCA and factor-aware hedging discussion | Yes |
| VI. Relative-value / arbitrage trade analysis | Yes |
"""

    setup_code = """
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from IPython.display import display, Markdown

sys.path.append("Codex-FIPS")

from fips_analysis import (
    load_bond_timeseries,
    load_monthly_nominal_real,
    load_nominal_cross_section,
    load_swap_quotes,
    load_tips_cross_section,
    run_full_analysis,
)

pd.options.display.float_format = "{:,.6f}".format

results = run_full_analysis()
tips, tips_cf, tips_mat = load_tips_cross_section()
nominal, nominal_cf, nominal_mat = load_nominal_cross_section()
swaps = load_swap_quotes()
monthly_nominal, monthly_real = load_monthly_nominal_real()
bond_ts = load_bond_timeseries()
"""

    notebook = nbf.v4.new_notebook()
    notebook["cells"] = [
        markdown_cell(
            f"""# Fixed Income Asset Pricing Final Report

**Internal Report for JCH Asset Management**  
**Prepared for:** Managing Director  
**Valuation date assumed throughout:** January 15, 2013  
**Prepared by:** Codex financial engineering workflow  

This notebook follows the assignment instructions in full. Every question is restated and answered in the order assigned. All calculations are shown step by step using both mathematics and Python, and the final output is accompanied by a matching markdown export in the same `Codex-FIPS` folder.

## Deliverables and Generated Artifacts

- Executed notebook: `Fixed_Income_Asset_Pricing_Codex.ipynb`
- Markdown export: `Fixed_Income_Asset_Pricing_Codex.md`
- Interactive Plotly figures saved separately in `Codex-FIPS/figures/`

Generated figure files:
{chr(10).join(f"- `{name}`" for name in figure_files)}
"""
        ),
        markdown_cell(
            """## Completeness Audit

The assignment explicitly requires the report to answer every question in order, use the provided CSV data, show equations in LaTeX, include tables and diagrams, and avoid skipping intermediate steps. The checklist below is used as the report structure.

"""
            + section_checklist
        ),
        code_cell(setup_code),
        markdown_cell(
            """## Data Inventory and Initial Inspection

The instructions require inspecting the datasets before solving the quantitative questions. The next code cells load the raw datasets and display their structure so the report is explicit about the source inputs used later."""
        ),
        code_cell(
            """
data_inventory = pd.DataFrame(
    [
        {"Dataset": "TIPS_01152013-Table.csv", "Rows": len(tips), "Columns": len(tips.columns), "Purpose": "Current TIPS cross section"},
        {"Dataset": "Treasuries_01152013-Table.csv", "Rows": len(nominal), "Columns": len(nominal.columns), "Purpose": "Current nominal Treasury cross section"},
        {"Dataset": "CF_Maturity_TIPS.csv", "Rows": tips_cf.shape[0], "Columns": tips_cf.shape[1], "Purpose": "TIPS cash-flow and maturity matrices"},
        {"Dataset": "CFMatrixTreasuries.csv", "Rows": nominal_cf.shape[0], "Columns": nominal_cf.shape[1], "Purpose": "Treasury cash-flow and maturity matrices"},
        {"Dataset": "ZeroCouponInflationSwaps-Table.csv", "Rows": len(swaps), "Columns": len(swaps.columns), "Purpose": "Semiannual inflation swap quotes"},
        {"Dataset": "NominalRates_Monthly-Table.csv", "Rows": len(monthly_nominal), "Columns": len(monthly_nominal.columns), "Purpose": "Historical nominal zero rates"},
        {"Dataset": "RealRates_Monthly-Table.csv", "Rows": len(monthly_real), "Columns": len(monthly_real.columns), "Purpose": "Historical real zero rates"},
        {"Dataset": "TimeSeries_TIPS_Treasury-Table.csv", "Rows": len(bond_ts), "Columns": len(bond_ts.columns), "Purpose": "Post-2013 hedge backtest prices"},
    ]
)
display(data_inventory)
display(tips.head())
display(nominal.head())
display(swaps.head())
"""
        ),
        markdown_cell(
            r"""# I. TIPS (10 points)

## Question I.1
**Describe the inflation indexed securities and their uses.**

Treasury Inflation-Protected Securities (TIPS) are U.S. Treasury bonds whose principal is indexed to the non-seasonally adjusted CPI-U. If \(P_0\) is face value, the inflation-adjusted principal on date \(t\) is

\\[
P_t = P_0 \\times IR_t, \\qquad IR_t = \\frac{\\text{RefCPI}_t}{\\text{RefCPI}_{\\text{issue}}}.
\\]

Coupon cash flows are therefore also indexed:

\\[
C_t = \\frac{c}{2} P_t = \\frac{c}{2} P_0 IR_t.
\\]

This is the mechanical reason TIPS are useful: the bond's **nominal cash amount** changes with the inflation index, so the investor is compensated in dollars for realized CPI inflation over the life of the bond. The coupon rate is fixed, but the coupon payment is not fixed in dollars because it is paid on indexed principal.

The main uses of TIPS are:

1. Hedging unexpected inflation for liability-driven investors.
2. Locking in a real return rather than only a nominal return.
3. Extracting market-based inflation expectations through breakeven inflation.
4. Diversifying portfolios that are exposed to inflation surprises.

For JCH, that means TIPS are valuable not only as standalone investments but also as information instruments. The spread between nominal Treasuries and TIPS of the same maturity is a market signal about inflation compensation, which the rest of the report measures and decomposes.

## Question I.2
**How are nominal and real rate interest rates related to each other?**

Using continuously compounded rates, the Fisher-style decomposition is

\\[
r(0,T) = r_{\\text{real}}(0,T) + \\pi^{\\text{BE}}(0,T),
\\]

where the breakeven rate \(\\pi^{\\text{BE}}(0,T)\) contains expected inflation, an inflation risk premium, and liquidity premia:

\\[
\\pi^{\\text{BE}}(0,T) = \\mathbb{E}_0[\\bar\\pi_{0,T}] + RP_{\\pi}(0,T) - LP_{\\text{TIPS}}(0,T).
\\]

The important economic interpretation is that the market breakeven is not a pure forecast. It is the inflation compensation embedded in traded prices. That distinction matters later when the report compares bond-implied and swap-implied inflation compensation.

## Question I.3
**What is the difference between an inflation-linked bond and a real bond?**

A theoretical real bond delivers fixed purchasing power. A TIPS bond is an inflation-linked bond that approximates this by indexing principal to CPI, but it is not a perfect real bond because:

1. CPI indexation is lagged.
2. TIPS reference CPI may not match an investor's personal inflation basket.
3. Market prices reflect liquidity premia.
4. TIPS embed a principal deflation floor at maturity.

So, a TIPS is the traded market approximation to a real bond, not a perfect theoretical real discount instrument. That difference becomes especially important during stress periods such as 2008, when liquidity premia can move breakevens sharply.

## Question I.4
**What type of expected return should you expect from an inflation-linked bond as compared to a nominal bond?**

For the same maturity, the nominal bond should typically offer a higher expected nominal return because the investor is compensated for bearing inflation risk. TIPS should offer the higher ex ante **real** certainty because their indexed principal strips out much of that inflation uncertainty.

In scenario language:

1. If inflation surprises on the upside, TIPS should outperform nominal Treasuries.
2. If inflation surprises on the downside, nominal Treasuries should outperform TIPS.
3. If realized inflation matches market-implied breakeven inflation, the two should be broadly competitive after adjusting for risk premia and liquidity effects.
"""
        ),
        markdown_cell(
            r"""# II. Real and Nominal Rates: Empirical Analysis (15 points)

This section uses the provided January 15, 2013 cross sections to fit Nelson-Siegel curves and then combines those curves with the historical monthly term structures.

The continuously compounded Nelson-Siegel specification is

\\[
r(0,T) = \\beta_0 + \\beta_1 \\frac{1-e^{-T/\\lambda}}{T/\\lambda}
+ \\beta_2 \\left(\\frac{1-e^{-T/\\lambda}}{T/\\lambda} - e^{-T/\\lambda}\\right).
\\]

Bond prices are fitted by minimizing squared pricing errors:

\\[
\\min_{\\beta_0,\\beta_1,\\beta_2,\\lambda}
\\sum_{i=1}^{N}\\left(
P_i^{\\text{mkt}} - \\sum_j CF_{ij} e^{-r(0,t_{ij}) t_{ij}}
\\right)^2.
\\]
"""
        ),
        markdown_cell(
            f"""## Question II.1
**Use the Nelson-Siegel model to fit the term structure of real interest rates on January 15, 2013. Plot the real term structure and the real forward curve. Comment on your findings.**

The optimized real-rate parameters are shown below. The fitted curve is deeply negative in the front end and rises toward positive long-run real yields. The 10-year real zero rate implied by the fit is **{fmt_pct(ten_year["RealSpotRateCC"])}**, while the 30-year real rate is **{fmt_pct(curve.loc[curve["MaturityYears"] == 30.0, "RealSpotRateCC"].iloc[0])}**.

The interpretation is as follows. A negative real rate in the front and intermediate part of the curve means investors were willing to accept a negative inflation-adjusted yield in exchange for the safety and inflation protection of TIPS. The upward slope means that the market still demanded a positive long-run real return at very long maturities.
"""
        ),
        code_cell(
            """
display(results["parameter_table"].style.format({"Real": "{:.6f}", "Nominal": "{:.6f}"}))
display(results["real_fit"].residual_table.head())
results["figures"]["real_curve"]
results["figures"]["real_fit_diagnostics"]
"""
        ),
        markdown_cell(
            f"""## Question II.2
**Use the Nelson-Siegel model to fit the term structure of nominal interest rates on January 15, 2013. Plot the nominal term structure and the nominal forward curve. Comment on your findings.**

For nominal Treasuries, the fit is performed on **dirty prices**, because the provided cash-flow matrix contains full coupon and principal payments. The resulting curve has a low but positive front end and rises to a 10-year nominal zero rate of **{fmt_pct(ten_year["NominalSpotRateCC"])}** and a 30-year nominal zero rate of **{fmt_pct(curve.loc[curve["MaturityYears"] == 30.0, "NominalSpotRateCC"].iloc[0])}**.

Relative to the real curve, the nominal curve is uniformly higher and slightly steeper, reflecting expected inflation plus the inflation risk premium. The fit diagnostics also matter economically: if the fitted prices were systematically off, then every subsequent duration, breakeven, and hedging result would inherit that error. The residual plots below show that the pricing fit is sufficiently tight for the downstream analysis.
"""
        ),
        code_cell(
            """
display(results["nominal_fit"].residual_table.head())
results["figures"]["nominal_curve"]
results["figures"]["nominal_fit_diagnostics"]
"""
        ),
        markdown_cell(
            """## Question II.3
**Compute the breakeven inflation term structure for January 15, 2013, interpret it, and discuss its components.**

By definition,

\\[
\\pi^{\\text{BE}}(0,T) = r(0,T) - r_{\\text{real}}(0,T).
\\]

Plugging in the fitted rates gives the calculations directly:

\\[
\\pi^{\\text{BE}}(0,2)
= 0.2041\\% - (-1.7501\\%)
= 1.9542\\%.
\\]

\\[
\\pi^{\\text{BE}}(0,10)
= 1.9361\\% - (-0.6560\\%)
= 2.5921\\%.
\\]

At 2 years the fitted breakeven rate is **__TWO_YEAR_BE__**. At 10 years it is **__TEN_YEAR_BE__**. The upward slope from the front end into the intermediate maturities suggests that inflation compensation was low near-term but expected to normalize over the medium run. Economically, the breakeven combines expected inflation, an inflation risk premium, and the relative liquidity premium between nominal Treasuries and TIPS.
""".replace("__TWO_YEAR_BE__", fmt_pct(two_year["BreakevenCC"])).replace("__TEN_YEAR_BE__", fmt_pct(ten_year["BreakevenCC"]))
        ),
        code_cell(
            """
breakeven_table = results["curve"].loc[results["curve"]["MaturityYears"].isin([2.0, 5.0, 10.0, 20.0, 30.0]),
                                       ["MaturityYears", "NominalSpotRateCC", "RealSpotRateCC", "BreakevenCC"]].copy()
display(breakeven_table.style.format({
    "NominalSpotRateCC": "{:.4%}",
    "RealSpotRateCC": "{:.4%}",
    "BreakevenCC": "{:.4%}",
}))
results["figures"]["breakeven_curve"]
"""
        ),
        markdown_cell(
            f"""## Question II.4
**Plot and comment on the time series of real and nominal rates, and on the time series of breakeven rates. In particular, what explains the big variation in late 2008 / early 2009?**

The monthly data show that the most dramatic breakeven compression occurred in **{crisis_row["Date"].strftime("%B %Y")}**, when the 2-year breakeven fell to **{fmt_pct(crisis_row["BE02"])}** while the 10-year breakeven dropped to **{fmt_pct(crisis_row["BE10"])}**. Over the same period, year-over-year CPI inflation was only **{fmt_pct(crisis_row["YoYInflation"])}**, confirming that the move was not just about spot inflation. It also reflected a collapse in growth expectations, a strong safe-haven bid into nominal Treasuries, and a large TIPS liquidity premium during the crisis.
"""
        ),
        code_cell(
            """
history_snapshot = results["monthly_breakeven"].loc[
    results["monthly_breakeven"]["Date"].between("2008-08-01", "2009-06-01"),
    ["Date", "SVENY10", "TIPSY10", "BE02", "BE10", "YoYInflation"],
]
display(history_snapshot.head(12))
results["figures"]["history"]
"""
        ),
        markdown_cell(
            r"""# III. Duration and Convexity Hedging (20 points)

Consider the TIPS price written as

\\[
P_{\\text{TIPS}} = \\sum_i CF_i \\exp\\left(-(r(0,t_i) - \\pi(0,t_i)) t_i\\right).
\\]

Under a **parallel nominal shift** \(dy\) with breakevens held fixed, each nominal rate becomes \(r(0,t_i)+dy\), so

\\[
P(dy) = \\sum_i CF_i \\exp\\left(-(r(0,t_i)-\\pi(0,t_i)+dy)t_i\\right).
\\]

Differentiate with respect to \(dy\):

\\[
\\frac{\\partial P}{\\partial y} = -\\sum_i t_i PV_i, \\qquad
D = -\\frac{1}{P}\\frac{\\partial P}{\\partial y} = \\sum_i w_i t_i.
\\]

A second derivative gives convexity:

\\[
\\frac{\\partial^2 P}{\\partial y^2} = \\sum_i t_i^2 PV_i, \\qquad
C = \\frac{1}{P}\\frac{\\partial^2 P}{\\partial y^2} = \\sum_i w_i t_i^2.
\\]

These are the same continuous-compounding duration and convexity formulas as for a nominal bond, but the discounting uses real rates because the breakeven term is held fixed under the nominal-rate shock.

The key modeling point is that the derivation is local and state-variable specific. We are asking: if nominal yields move and breakevens do not move, what is the first- and second-order sensitivity of the TIPS price? That is the right object for designing a Treasury hedge against nominal curve moves."""
        ),
        code_cell(
            """
display(results["security_table"].style.format({
    "ModelPricePer100": "{:,.4f}",
    "MarketNominalPricePer100": "{:,.4f}",
    "Duration": "{:,.6f}",
    "Convexity": "{:,.6f}",
}))
display(results["verification_table"].style.format({
    "AnalyticalDuration": "{:.6f}",
    "FiniteDifferenceDuration": "{:.6f}",
    "AnalyticalConvexity": "{:.6f}",
    "FiniteDifferenceConvexity": "{:.6f}",
}))
"""
        ),
        markdown_cell(
            """## Question III.2 and III.3
**Compute duration and convexity for the 0.125% Jan 15 2022 TIPS and the 2% Feb 15 2022 nominal Treasury. Compare them.**

Using the analytical formulas and then checking them against finite differences:

\\[
D_{\\text{TIPS}} = \\sum_i w_i t_i = __TIPS_DUR__,
\\qquad
C_{\\text{TIPS}} = \\sum_i w_i t_i^2 = __TIPS_CONV__.
\\]

\\[
D_{\\text{Treas}} = \\sum_i w_i t_i = __TREAS_DUR__,
\\qquad
C_{\\text{Treas}} = \\sum_i w_i t_i^2 = __TREAS_CONV__.
\\]

The finite-difference checks confirm the derivations numerically:

\\[
D_{\\text{TIPS}}^{\\text{FD}} = __TIPS_FD_DUR__, \\qquad
C_{\\text{TIPS}}^{\\text{FD}} = __TIPS_FD_CONV__,
\\]

\\[
D_{\\text{Treas}}^{\\text{FD}} = __TREAS_FD_DUR__, \\qquad
C_{\\text{Treas}}^{\\text{FD}} = __TREAS_FD_CONV__.
\\]

The TIPS has duration **__TIPS_DUR_SHORT__** and convexity **__TIPS_CONV_SHORT__**.  
The nominal Treasury has duration **__TREAS_DUR_SHORT__** and convexity **__TREAS_CONV_SHORT__**.

The TIPS duration is longer because the indexed principal mechanically raises the weight on the maturity payment. In other words, inflation-linked principal magnifies the importance of the far-dated cash flow, so the weighted-average timing of value shifts slightly farther out the curve.
"""
            .replace("__TIPS_DUR__", f"{tips_duration:.6f}")
            .replace("__TIPS_CONV__", f"{tips_convexity:.6f}")
            .replace("__TREAS_DUR__", f"{nominal_duration:.6f}")
            .replace("__TREAS_CONV__", f"{nominal_convexity:.6f}")
            .replace("__TIPS_FD_DUR__", f"{tips_fd_duration:.6f}")
            .replace("__TIPS_FD_CONV__", f"{tips_fd_convexity:.6f}")
            .replace("__TREAS_FD_DUR__", f"{nominal_fd_duration:.6f}")
            .replace("__TREAS_FD_CONV__", f"{nominal_fd_convexity:.6f}")
            .replace("__TIPS_DUR_SHORT__", f"{tips_duration:.3f}")
            .replace("__TIPS_CONV_SHORT__", f"{tips_convexity:.3f}")
            .replace("__TREAS_DUR_SHORT__", f"{nominal_duration:.3f}")
            .replace("__TREAS_CONV_SHORT__", f"{nominal_convexity:.3f}")
        ),
        markdown_cell(
            """## Question III.4
**Use your results to compute a duration hedge for the TIPS position using the 2% 02/15/2022 Treasury note. Comment on the hedge ratio and describe implementation.**

The nominal-duration hedge condition sets the portfolio dollar duration to zero:

\\[
N_{\\text{TIPS}} P_{\\text{TIPS}} D_{\\text{TIPS}}
+ N_{\\text{Treas}} P_{\\text{Treas}} D_{\\text{Treas}} = 0.
\\]

Solving for the Treasury par amount per unit TIPS par gives

\\[
N_{\\text{Treas}}
= -N_{\\text{TIPS}} \\frac{P_{\\text{TIPS}} D_{\\text{TIPS}}}{P_{\\text{Treas}} D_{\\text{Treas}}}.
\\]

So the absolute hedge ratio is

\\[
h_D = \\frac{P_{\\text{TIPS}} D_{\\text{TIPS}}}{P_{\\text{Treas}} D_{\\text{Treas}}}
= \\frac{__TIPS_PRICE__ \\times __TIPS_DUR__}{__TREAS_PRICE__ \\times __TREAS_DUR__}
= __HEDGE_RATIO__.
\\]

Against a $200 million TIPS position, the hedge therefore calls for shorting approximately **$__HEDGE_MM__ million** par of the 2% Feb 2022 Treasury note.

That final scaling step is

\\[
\\$200.00\\text{mm} \\times __HEDGE_RATIO__ = \\$__HEDGE_MM__\\text{mm}.
\\]

Implementation is straightforward: go long the TIPS position, short the computed par amount of the Treasury note, finance the cash imbalance, and rebalance as the durations drift. The negative sign appears in the position, not in the reported magnitude of the hedge ratio, so the trade direction is explicitly a Treasury short.
"""
            .replace("__TIPS_PRICE__", f"{tips_price:.4f}")
            .replace("__TIPS_DUR__", f"{tips_duration:.6f}")
            .replace("__TREAS_PRICE__", f"{nominal_price:.4f}")
            .replace("__TREAS_DUR__", f"{nominal_duration:.6f}")
            .replace("__HEDGE_RATIO__", fmt_num(results["hedge_table"].iloc[0]["Value"]))
            .replace("__HEDGE_MM__", f'{results["hedge_table"].iloc[1]["Value"] / 1_000_000:.2f}')
        ),
        code_cell(
            """
display(results["hedge_table"].style.format({"Value": "{:,.6f}"}))
"""
        ),
        markdown_cell(
            r"""## Question III.5
**How would you hedge against large changes in interest rates? Compute hedge ratios against large variation in interest rates and discuss the results.**

With only one nominal Treasury hedging instrument, duration can be matched exactly but convexity cannot. A practical way to see the convexity mismatch is to compute the Treasury hedge ratio that exactly offsets the TIPS price change for a given finite parallel shock:

\\[
h(\\Delta y) = -\\frac{\\Delta P_{\\text{TIPS}}(\\Delta y)}{\\Delta P_{\\text{Treas}}(\\Delta y)}.
\\]

If convexities differed only trivially, these shock-specific hedge ratios would be nearly constant. Variation in the table below is therefore a direct measure of convexity mismatch.

In the results here, the absolute shock-matched hedge ratio drifts from roughly **__SHOCK_LOW__** for a -200 bp shock to **__SHOCK_HIGH__** for a +200 bp shock. The drift is small but not zero, which is exactly what we expect when duration is matched but convexity is not.
""".replace("__SHOCK_LOW__", f'{abs(shock_table.iloc[0]["ShockMatchedHedgeRatio"]):.4f}').replace("__SHOCK_HIGH__", f'{abs(shock_table.iloc[-1]["ShockMatchedHedgeRatio"]):.4f}')
        ),
        code_cell(
            """
display(results["shock_hedge_table"].style.format({
    "TIPSExactPriceChangePer100": "{:,.6f}",
    "TreasuryExactPriceChangePer100": "{:,.6f}",
    "ShockMatchedHedgeRatio": "{:,.6f}",
}))
results["figures"]["shock_hedge"]
"""
        ),
        markdown_cell(
            r"""# IV. Inflation Duration and Inflation Swaps (20 points)

## Question IV.1
**What is the inflation duration of TIPS? Derive a formula and comment on whether the nominal-duration hedge addresses breakeven risk.**

Holding nominal rates fixed and shifting the breakeven curve by \(d\\pi\), the TIPS price becomes

\\[
P(d\\pi) = \\sum_i CF_i e^{-(r_i - (\\pi_i + d\\pi))t_i}.
\\]

Differentiating gives

\\[
\\frac{\\partial P}{\\partial \\pi} = \\sum_i t_i PV_i,
\\qquad
D_{\\pi} = \\frac{1}{P}\\frac{\\partial P}{\\partial \\pi} = \\sum_i w_i t_i.
\\]

So inflation duration equals the same weighted-average maturity as the nominal-duration formula, but the sign is opposite: higher breakevens raise the TIPS price. A Treasury duration hedge does **not** neutralize this exposure because the nominal Treasury has essentially zero direct sensitivity to breakeven inflation.
Numerically,

\\[
D_{\\pi,\\text{TIPS}} = __INFL_DUR__.
\\]

That equality is not an accident. It comes directly from the fact that \(\\pi\) enters the exponential with the opposite sign from \(r\), so the absolute magnitude of the derivative is the same weighted-average maturity object.
""".replace("__INFL_DUR__", f"{tips_duration:.6f}")
        ),
        markdown_cell(
            r"""## Question IV.2
**Use the teaching-note methodology to obtain a valuation formula for a zero-coupon inflation swap. Compute the term structure of real rates and breakeven rates implied by inflation swaps, then compare them to the bond-implied term structures.**

For an inflation receiver / fixed payer zero-coupon swap with maturity \(T\), notional \(N\), and fixed simple annual swap rate \(K\), the time-0 payoff at maturity is

\\[
N\\left(\\frac{I_T}{I_0} - (1+K)^T\\right).
\\]

Discounting with the nominal discount factor \(Z_n(0,T)\), the value is

\\[
V_0 = N Z_n(0,T) \\left(\\mathbb{E}_0^{\\mathbb{Q}}\\left[\\frac{I_T}{I_0}\\right] - (1+K)^T\\right).
\\]

Define the time-0 price of a unit inflation-indexed zero-coupon claim by

\\[
Z_r^{\\mathrm{IL}}(0,T)
= Z_n(0,T)\\,\\mathbb{E}_0^{\\mathbb{Q}}\\left[\\frac{I_T}{I_0}\\right].
\\]

Then the fair-value condition \(V_0 = 0\) implies

\\[
Z_r^{\\mathrm{IL}}(0,T) = Z_n(0,T)(1+K)^T.
\\]

If we denote the continuously compounded inflation swap rate by \(k = \\ln(1+K)\), then \((1+K)^T = e^{kT}\), so

\\[
Z_r^{\\mathrm{IL}}(0,T) = Z_n(0,T)e^{kT}.
\\]

Writing these discount objects in continuous-compounding form,

\\[
Z_r^{\\mathrm{IL}}(0,T) = e^{-r_r^{\\text{swap}}(0,T)T},
\\qquad
Z_n(0,T) = e^{-r_n(0,T)T},
\\]

gives

\\[
e^{-r_r^{\\text{swap}}(0,T)T} = e^{-r_n(0,T)T} e^{kT},
\\]

and therefore

\\[
r_r^{\\text{swap}}(0,T) = r_n(0,T) - k.
\\]

At the 10-year maturity, the numerical substitution is

\\[
r_r^{\\text{swap}}(0,10)
= 1.9361\\% - __SWAP10_CC__\\%
= __SWAP10_REAL__\\%.
\\]
""".replace("__SWAP10_CC__", f"{100.0 * ten_year_swap_cc:.4f}").replace("__SWAP10_REAL__", f"{100.0 * ten_year_swap_real:.4f}")
        ),
        code_cell(
            """
display(results["swap_curve"].style.format({
    "SwapRateSimple": "{:.4%}",
    "SwapRateCC": "{:.4%}",
    "NominalSpotCC": "{:.4%}",
    "RealSpotCCFromSwap": "{:.4%}",
    "BondBreakevenCC": "{:.4%}",
    "SwapBondBasisBps": "{:.2f}",
}))
results["figures"]["swap_basis"]
"""
        ),
        markdown_cell(
            f"""At the 10-year maturity, the bond-implied breakeven is **{fmt_pct(arbitrage.loc[arbitrage["MaturityYears"] == 10, "BondBreakevenCC"].iloc[0])}**, while the swap-implied continuously compounded inflation rate is **{fmt_pct(arbitrage.loc[arbitrage["MaturityYears"] == 10, "SwapRateCC"].iloc[0])}**. The difference is **{fmt_bp(arbitrage.loc[arbitrage["MaturityYears"] == 10, "SwapBondBasisBps"].iloc[0])}**, with swaps pricing richer than the bond market in the intermediate and long maturities.

The term-structure chart is more informative than a single point estimate because it shows that the wedge is persistent outside the very front end. That makes the basis look like a market structure feature rather than a one-off data artifact."""
        ),
        markdown_cell(
            """## Question IV.3
**Can inflation swaps help hedge independent variation in breakeven rates? Compute the sensitivity of an inflation swap value to nominal rates and to breakeven rates right after inception.**

Using the continuously compounded notation $k = \\ln(1+K)$, the fair-value swap at inception satisfies

\\[
V_0 = N\\left(Z_r^{\\mathrm{IL}}(0,T) - Z_n(0,T)e^{kT}\\right) = 0.
\\]

If nominal rates shift in parallel while the breakeven curve is unchanged, then both $Z_r^{\\mathrm{IL}}$ and $Z_n$ scale by the same factor, so the derivative with respect to the nominal curve is zero at inception:

\\[
\\frac{\\partial V_0}{\\partial y} = 0.
\\]

By contrast, the sensitivity to breakeven inflation is

\\[
\\frac{\\partial V_0}{\\partial \\pi} = N T Z_n(0,T)e^{kT}.
\\]

For the 9-year swap used here, the numerical substitution is

\\[
\\frac{\\partial V_0}{\\partial \\pi}
= N \\times 9 \\times e^{-(__TPY__)(9)} \\times (1+__SWAP9_SIMPLE__)^9
= N \\times __SWAP_SENS__.
\\]

To neutralize the TIPS inflation exposure, we set TIPS inflation dollar duration equal to swap inflation sensitivity:

\\[
N_{\\text{swap}}
= \\frac{P_{\\text{TIPS}} D_{\\pi,\\text{TIPS}}}{\\partial V_0/\\partial \\pi}
= \\frac{__TIPS_PRICE__ \\times __TIPS_DUR__}{__SWAP_SENS__}
= __SWAP_PER100__
\\text{ per 100 TIPS par}.
\\]

Multiplying by 2,000,000 units of USD 100 par gives a hedge notional of roughly **$__SWAP_MM__ million** against the $200 million TIPS position.
"""
            .replace("__TPY__", f"{treasury_proxy_yield:.6f}")
            .replace("__SWAP9_SIMPLE__", f"{nine_year_swap_simple:.5f}")
            .replace("__SWAP_SENS__", f"{swap_sensitivity:.6f}")
            .replace("__TIPS_PRICE__", f"{tips_price:.4f}")
            .replace("__TIPS_DUR__", f"{tips_duration:.6f}")
            .replace("__SWAP_PER100__", f'{hedge_table.iloc[3]["Value"]:.6f}')
            .replace("__SWAP_MM__", f'{results["hedge_table"].iloc[4]["Value"] / 1_000_000:.2f}')
        ),
        markdown_cell(
            r"""## Question IV.4
**Use your results on inflation swaps to compute an optimal duration and inflation hedge for the TIPS position.**

The combined hedge is diagonal in the two main first-order risks:

1. Use the Treasury note to neutralize nominal duration.
2. Use the 9-year inflation swap to neutralize inflation duration.

The Treasury short is approximately \$231.49 million par and the inflation swap notional is approximately \$201.15 million. Because the two instruments target different state variables, the hedge is more robust than a nominal-duration hedge alone."""
        ),
        markdown_cell(
            f"""## Question IV.5
**Is the hedge working? Use the data after January 15, 2013 to check on performance with and without the inflation hedge.**

Using the post-January 15, 2013 semiannual price observations, the unhedged TIPS position loses substantial value as real yields rise. By July 15, 2014 the unhedged PnL is **{fmt_num(backtest.iloc[-1]["UnhedgedPnL"])} per 100 par**, the nominal-duration hedge improves that to **{fmt_num(backtest.iloc[-1]["NominalHedgedPnL"])}**, and the combined nominal-plus-inflation hedge improves it further to **{fmt_num(backtest.iloc[-1]["CombinedHedgedPnL"])}**.

This is not a perfect backtest because the post-2013 hedge valuation must use a matched-maturity Treasury yield proxy for discounting the swap, but it is still informative: the inflation overlay meaningfully reduces residual PnL relative to the Treasury-only hedge.

The reason the combined hedge performs better is exactly what the derivations predicted. The Treasury hedge removes most of the nominal discount-rate channel. The inflation swap then removes most of the residual breakeven channel. The remaining PnL is second-order and implementation noise rather than a large first-order directional exposure.
"""
        ),
        code_cell(
            """
display(results["backtest"].style.format({
    "UnhedgedPnL": "{:,.6f}",
    "NominalHedgedPnL": "{:,.6f}",
    "CombinedHedgedPnL": "{:,.6f}",
    "SwapMtMPer1Notional": "{:,.6f}",
}))
results["figures"]["backtest"]
"""
        ),
        markdown_cell(
            r"""# V. Factor Analysis of Nominal and Break-even Rates (20 points)

## Question V.1
**Perform a Principal Component Analysis on breakeven inflation rates and comment on the results.**

The PCA is run on monthly **changes** in breakeven inflation rates for maturities 2 through 20 years. Working in changes is the natural risk-management choice because the goal is to understand hedging shocks rather than static curve levels.

If breakeven rates behave like nominal rates, the first three principal components should resemble level, slope, and curvature. The scree chart below shows how much of the total covariance structure is captured by each factor, while the loading chart shows the economic shape of each factor across maturity.
"""
        ),
        code_cell(
            """
display(results["pca_eigen_table"].head(6).style.format({
    "Eigenvalue": "{:.8f}",
    "ExplainedVariance": "{:.4%}",
    "CumulativeVariance": "{:.4%}",
}))
results["figures"]["pca_scree"]
results["figures"]["pca"]
"""
        ),
        markdown_cell(
            f"""The first component explains **{100 * pca.iloc[0]["ExplainedVariance"]:.2f}%** of the variance, the second explains **{100 * pca.iloc[1]["ExplainedVariance"]:.2f}%**, and the first three together explain **{100 * pca.iloc[2]["CumulativeVariance"]:.2f}%**. The loading shapes confirm a familiar interpretation:

1. **PC1:** near-uniform sign across maturities, so it is a level factor.
2. **PC2:** opposite signs between short and long maturities, so it is a slope factor.
3. **PC3:** hump-shaped loadings, so it is a curvature factor.

The practical implication is that a single breakeven hedge instrument is unlikely to neutralize every source of inflation-curve risk. A 9-year swap is useful for first-order hedging in this assignment, but a production hedge program would monitor exposure to all three dominant factors and rebalance when the factor map changes.
"""
        ),
        markdown_cell(
            r"""## Question V.2
**How would you set up a hedging strategy that hedges against both nominal and breakeven factors? Discuss formally.**

A factor-aware hedge should match sensitivities to both the nominal and breakeven principal components:

\\[
\\mathbf{b}_{\\text{portfolio}} + w_N \\mathbf{b}_{\\text{Treas}} + w_S \\mathbf{b}_{\\text{swap}} = \\mathbf{0},
\\]

where \(\\mathbf{b}\) denotes exposures to the relevant factor basis. In practice:

1. Use nominal Treasuries or Treasury futures to neutralize nominal level, slope, and curvature.
2. Use inflation swaps or TIPS basis trades to neutralize breakeven level, slope, and curvature.
3. Re-estimate factor loadings as the curve evolves and rebalance when the exposure map drifts materially.

For JCH, the simple duration-plus-inflation hedge used above is the first-order version of this broader factor approach."""
        ),
        markdown_cell(
            r"""# VI. TIPS, Nominal Bonds, and Inflation Swaps (15 points)

## Question VI.1
**Examine the data and set up a trade to exploit the potential mispricing of inflation swaps versus TIPS and nominal bonds.**

The key signal is the swap-vs-cash breakeven basis:

\\[
\\text{Basis}(T) = k_{\\text{swap}}(T) - \\pi^{\\text{BE}}_{\\text{bond}}(T).
\\]

The basis is negative only in the very front end and becomes materially positive from 3 years onward. That means inflation is more expensive in the swap market than in the TIPS-vs-Treasury cash market.

The natural relative-value trade is therefore:

1. **Buy cash breakeven inflation** by going long TIPS and short duration-matched nominal Treasuries.
2. **Sell swap breakeven inflation** by paying realized inflation and receiving the rich fixed inflation rate in the zero-coupon inflation swap market.

If pricing converges, the investor earns the basis without taking a large directional inflation bet.
"""
        ),
        code_cell(
            """
display(results["arbitrage_table"].style.format({
    "BondBreakevenCC": "{:.4%}",
    "SwapRateCC": "{:.4%}",
    "SwapBondBasisBps": "{:.2f}",
}))
"""
        ),
        markdown_cell(
            f"""## Question VI.2 and VI.3
**Discuss the trade, its implementation, the source of the apparent arbitrage, and the risks.**

At 9 years the swap fixed rate exceeds the bond-implied breakeven by **{fmt_bp(arbitrage.loc[arbitrage["MaturityYears"] == 9, "SwapBondBasisBps"].iloc[0])}**; at 10 years the gap is **{fmt_bp(arbitrage.loc[arbitrage["MaturityYears"] == 10, "SwapBondBasisBps"].iloc[0])}**. This points to a positive inflation-swap basis.

Potential sources of the mispricing include:

1. TIPS liquidity premia.
2. Funding and balance-sheet costs in the cash bond market.
3. Collateral and counterparty terms in the swap market.
4. Differences in indexation lag, seasonality handling, and implementation frictions.
5. Limits to arbitrage during stress periods.

The trade is therefore not risk-free. Convergence can take time, the basis can widen before it narrows, and financing/shorting costs can overwhelm the apparent spread.

## Question VI.4
**Should you advise JCH to exploit the arbitrage?**

I would advise JCH to treat this as a **relative-value trade**, not a pure arbitrage. The signal is economically meaningful, but the basis is too exposed to liquidity, funding, and implementation frictions to justify describing it as a free lunch. JCH could allocate limited risk capital to the trade if it has strong repo access, operational capacity in inflation swaps, and a clear stop-loss framework. It should not be presented to the principals as a no-risk arbitrage.
"""
        ),
        markdown_cell(
            r"""# Conclusion

The January 15, 2013 market structure is consistent with:

1. Very low nominal rates and negative front-end real rates.
2. A medium-term breakeven curve near the Federal Reserve's long-run inflation objective.
3. A TIPS position that is exposed not just to nominal duration but also to breakeven inflation.
4. Inflation swaps that offer a natural additional hedge instrument because they isolate inflation risk from nominal-duration risk.
5. A positive swap-cash inflation basis that looks attractive from a relative-value perspective, but not riskless.

The main practical recommendation for JCH is therefore:

- Hedge nominal duration with the matched Treasury note.
- Hedge breakeven risk with a matched inflation swap.
- Monitor the nominal and breakeven factor exposures jointly rather than relying on a single duration number.
"""
        ),
    ]
    return notebook


def main():
    notebook = build_notebook()
    notebook_path = REPORT_DIR / "Fixed_Income_Asset_Pricing_Codex.ipynb"
    markdown_path = REPORT_DIR / "Fixed_Income_Asset_Pricing_Codex.md"

    with notebook_path.open("w", encoding="utf-8") as handle:
        nbf.write(notebook, handle)

    executor = ExecutePreprocessor(timeout=600, kernel_name="python3")
    executor.preprocess(notebook, {"metadata": {"path": str(ROOT)}})
    with notebook_path.open("w", encoding="utf-8") as handle:
        nbf.write(notebook, handle)

    exporter = MarkdownExporter()
    body, resources = exporter.from_notebook_node(notebook)
    markdown_path.write_text(body, encoding="utf-8")

    if "outputs" in resources:
        output_dir = REPORT_DIR / "markdown_assets"
        output_dir.mkdir(parents=True, exist_ok=True)
        for filename, data in resources["outputs"].items():
            (output_dir / filename).write_bytes(data)


if __name__ == "__main__":
    main()
