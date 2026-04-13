from __future__ import annotations

from calendar import monthrange
from dataclasses import dataclass
from itertools import product
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from scipy.interpolate import PchipInterpolator
from scipy.optimize import brentq, minimize


ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = Path(__file__).resolve().parent
COLORWAY = ["#0f4c5c", "#e36414", "#5f0f40", "#6a994e", "#bc4749", "#3a86ff"]


@dataclass
class NelsonSiegelFit:
    name: str
    params: np.ndarray
    objective: float
    rmse: float
    observed_prices: np.ndarray
    fitted_prices: np.ndarray
    cashflows: np.ndarray
    maturities: np.ndarray
    curve_table: pd.DataFrame
    residual_table: pd.DataFrame


def parse_us_date(value: Any) -> pd.Timestamp:
    return pd.to_datetime(value, format="%m/%d/%y", errors="coerce")


def parse_us_date_four_digit(value: Any) -> pd.Timestamp:
    return pd.to_datetime(value, format="%m/%d/%Y", errors="coerce")


def read_combined_matrix(path: str | Path) -> tuple[np.ndarray, np.ndarray]:
    frame = pd.read_csv(path, header=None)
    split_col = next(col for col in frame.columns if frame[col].isna().all())
    left = frame.iloc[1:, :split_col].astype(float).to_numpy()
    right = frame.iloc[1:, split_col + 1 :].astype(float).to_numpy()
    return left, right


def ns_yield(maturity: np.ndarray | float, params: np.ndarray) -> np.ndarray:
    beta0, beta1, beta2, lambd = params
    maturity = np.asarray(maturity, dtype=float)
    x = np.maximum(maturity / lambd, 1.0e-12)
    loading1 = (1.0 - np.exp(-x)) / x
    loading2 = loading1 - np.exp(-x)
    return beta0 + beta1 * loading1 + beta2 * loading2


def ns_discount(maturity: np.ndarray | float, params: np.ndarray) -> np.ndarray:
    maturity = np.asarray(maturity, dtype=float)
    return np.exp(-ns_yield(maturity, params) * maturity)


def ns_forward(maturity: np.ndarray | float, params: np.ndarray) -> np.ndarray:
    maturity = np.asarray(maturity, dtype=float)
    beta0, beta1, beta2, lambd = params
    x = maturity / lambd
    return beta0 + beta1 * np.exp(-x) + beta2 * x * np.exp(-x)


def price_from_cashflows(cashflows: np.ndarray, maturities: np.ndarray, params: np.ndarray) -> np.ndarray:
    rates = ns_yield(np.maximum(maturities, 1.0e-12), params)
    discounts = np.exp(-rates * maturities)
    return np.sum(cashflows * discounts, axis=1)


def fit_nelson_siegel(
    name: str,
    observed_prices: np.ndarray,
    cashflows: np.ndarray,
    maturities: np.ndarray,
    starting_grid: dict[str, list[float]],
) -> NelsonSiegelFit:
    bounds = [(-0.05, 0.12), (-0.15, 0.10), (-0.20, 0.20), (0.05, 30.0)]

    def objective(params: np.ndarray) -> float:
        fitted = price_from_cashflows(cashflows, maturities, params)
        return float(np.sum((observed_prices - fitted) ** 2))

    starts = [
        np.array(values, dtype=float)
        for values in product(
            starting_grid["beta0"],
            starting_grid["beta1"],
            starting_grid["beta2"],
            starting_grid["lambda"],
        )
    ]
    best = None
    for start in starts:
        result = minimize(objective, start, method="L-BFGS-B", bounds=bounds)
        if best is None or result.fun < best.fun:
            best = result

    fitted_prices = price_from_cashflows(cashflows, maturities, best.x)
    rmse = float(np.sqrt(np.mean((observed_prices - fitted_prices) ** 2)))
    curve_maturities = np.arange(0.5, 30.5, 0.5)
    curve_table = pd.DataFrame(
        {
            "MaturityYears": curve_maturities,
            "SpotRateCC": ns_yield(curve_maturities, best.x),
            "ForwardRateCC": ns_forward(curve_maturities, best.x),
            "DiscountFactor": ns_discount(curve_maturities, best.x),
        }
    )
    residual_table = pd.DataFrame(
        {
            "ObservedPrice": observed_prices,
            "FittedPrice": fitted_prices,
            "Residual": observed_prices - fitted_prices,
        }
    )
    return NelsonSiegelFit(
        name=name,
        params=best.x,
        objective=float(best.fun),
        rmse=rmse,
        observed_prices=observed_prices,
        fitted_prices=fitted_prices,
        cashflows=cashflows,
        maturities=maturities,
        curve_table=curve_table,
        residual_table=residual_table,
    )


def load_tips_cross_section() -> tuple[pd.DataFrame, np.ndarray, np.ndarray]:
    tips = pd.read_csv(ROOT / "TIPS_01152013-Table.csv")
    tips["MidPrice"] = tips[["Bid", "Ask"]].mean(axis=1)
    tips["Date"] = pd.Timestamp("2013-01-15")
    cashflows, maturities = read_combined_matrix(ROOT / "CF_Maturity_TIPS.csv")
    return tips, cashflows, maturities


def load_nominal_cross_section() -> tuple[pd.DataFrame, np.ndarray, np.ndarray]:
    nominal = pd.read_csv(ROOT / "Treasuries_01152013-Table.csv")
    nominal["MidCleanPrice"] = nominal[["Bid Price", "Ask Price"]].mean(axis=1)
    nominal["DirtyPrice"] = nominal["MidCleanPrice"] + nominal["Accrued Interest"]
    nominal["Date"] = pd.to_datetime(nominal["Quote Date"], format="%m/%d/%Y")
    cashflows, maturities = read_combined_matrix(ROOT / "CFMatrixTreasuries.csv")
    return nominal, cashflows, maturities


def load_swap_quotes() -> pd.DataFrame:
    raw = pd.read_csv(ROOT / "ZeroCouponInflationSwaps-Table.csv", header=None)
    maturities = raw.iloc[1, 1:].astype(float).to_numpy()
    sides = raw.iloc[2, 1:].tolist()
    columns = ["Date"] + [f"{int(mat)}Y_{side}" for mat, side in zip(maturities, sides)]
    swaps = raw.iloc[3:].copy()
    swaps.columns = columns
    swaps["Date"] = pd.to_datetime(swaps["Date"], format="%m/%d/%y")
    for column in swaps.columns[1:]:
        swaps[column] = pd.to_numeric(swaps[column], errors="coerce")
    return swaps.reset_index(drop=True)


def load_monthly_nominal_real() -> tuple[pd.DataFrame, pd.DataFrame]:
    nominal = pd.read_csv(ROOT / "NominalRates_Monthly-Table.csv").dropna(axis=1, how="all")
    nominal["Date"] = pd.to_datetime(nominal["Date"], format="%m/%d/%y")
    real = pd.read_csv(ROOT / "RealRates_Monthly-Table.csv")
    real["Date"] = pd.to_datetime(real["Date"], format="%m/%d/%y")
    return nominal, real


def load_cpi() -> pd.Series:
    cpi = pd.read_csv(ROOT / "Inflation-Table.csv")
    cpi["DATE"] = pd.to_datetime(cpi["DATE"], format="%m/%d/%y")
    return cpi.set_index("DATE")["Consumer Price Index VALUE"].astype(float)


def load_bond_timeseries() -> pd.DataFrame:
    ts = pd.read_csv(ROOT / "TimeSeries_TIPS_Treasury-Table.csv", header=1)
    ts["Date"] = pd.to_datetime(ts["Date"], format="%m/%d/%y")
    ts["TIPSMid"] = ts[["PX_ASK", "PX_BID"]].mean(axis=1)
    ask = pd.to_numeric(ts["Ask"], errors="coerce")
    bid = pd.to_numeric(ts["Bid"], errors="coerce")
    ts["TreasuryMid"] = np.where(ask.notna() & bid.notna(), (ask + bid) / 2.0, np.where(ask.notna(), ask, bid))
    ts["Accrued Interest"] = pd.to_numeric(ts["Accrued Interest"], errors="coerce")
    return ts


def weighted_duration_convexity(cashflows: np.ndarray, maturities: np.ndarray, params: np.ndarray) -> dict[str, float]:
    discounts = np.exp(-ns_yield(np.maximum(maturities, 1.0e-12), params) * maturities)
    pv = cashflows * discounts
    price = float(np.sum(pv))
    weights = pv / price
    duration = float(np.sum(weights * maturities))
    convexity = float(np.sum(weights * maturities**2))
    return {"price": price, "duration": duration, "convexity": convexity}


def reprice_parallel_shift(cashflows: np.ndarray, maturities: np.ndarray, params: np.ndarray, shift: float) -> float:
    shifted_rates = ns_yield(np.maximum(maturities, 1.0e-12), params) + shift
    return float(np.sum(cashflows * np.exp(-shifted_rates * maturities)))


def finite_difference_greeks(cashflows: np.ndarray, maturities: np.ndarray, params: np.ndarray, bump: float = 1.0e-4) -> dict[str, float]:
    base = reprice_parallel_shift(cashflows, maturities, params, 0.0)
    up = reprice_parallel_shift(cashflows, maturities, params, bump)
    down = reprice_parallel_shift(cashflows, maturities, params, -bump)
    duration = -(up - down) / (2.0 * bump * base)
    convexity = (up - 2.0 * base + down) / (bump**2 * base)
    return {"duration": float(duration), "convexity": float(convexity)}


def discrete_coupon_schedule(eval_date: pd.Timestamp, maturity: str, coupon_rate: float) -> tuple[np.ndarray, np.ndarray]:
    eval_date = pd.Timestamp(eval_date)
    maturity_date = pd.Timestamp(maturity)
    coupon_dates: list[pd.Timestamp] = []
    current = maturity_date
    while current > eval_date:
        coupon_dates.append(current)
        current = current - pd.DateOffset(months=6)
    coupon_dates = sorted(coupon_dates)
    times = np.array([(date - eval_date).days / 365.25 for date in coupon_dates], dtype=float)
    cashflows = np.full(len(times), 100.0 * coupon_rate / 2.0, dtype=float)
    cashflows[-1] += 100.0
    return times, cashflows


def solve_flat_continuous_yield(price_dirty: float, eval_date: pd.Timestamp, maturity: str, coupon_rate: float) -> float:
    times, cashflows = discrete_coupon_schedule(eval_date, maturity, coupon_rate)
    equation = lambda y: np.sum(cashflows * np.exp(-y * times)) - price_dirty
    return float(brentq(equation, -0.05, 0.15))


def reference_cpi(date: pd.Timestamp, cpi: pd.Series) -> float:
    date = pd.Timestamp(date)
    month_start = pd.Timestamp(year=date.year, month=date.month, day=1)
    lagged_3m = month_start - pd.DateOffset(months=3)
    lagged_2m = month_start - pd.DateOffset(months=2)
    weight = (date.day - 1) / monthrange(date.year, date.month)[1]
    return float(cpi.loc[lagged_3m] + weight * (cpi.loc[lagged_2m] - cpi.loc[lagged_3m]))


def to_percent(series: pd.Series | np.ndarray) -> pd.Series | np.ndarray:
    return series / 100.0


def build_monthly_breakeven(nominal: pd.DataFrame, real: pd.DataFrame) -> pd.DataFrame:
    merged = nominal.merge(real, on="Date", how="inner")
    for maturity in range(2, 21):
        merged[f"BE{maturity:02d}"] = merged[f"SVENY{maturity:02d}"] / 100.0 - merged[f"TIPSY{maturity:02d}"] / 100.0
    merged["YoYInflation"] = (
        load_cpi()
        .pct_change(12)
        .rename("YoYInflation")
        .reset_index()
        .rename(columns={"DATE": "Date"})
        .merge(merged[["Date"]], on="Date", how="right")["YoYInflation"]
    )
    return merged


def midpoint_swap_curve(swaps: pd.DataFrame, date: pd.Timestamp) -> pd.DataFrame:
    row = swaps.loc[swaps["Date"] == pd.Timestamp(date)].iloc[0]
    maturities = sorted({int(column.split("Y_")[0]) for column in swaps.columns if column != "Date"})
    mids = []
    for maturity in maturities:
        mids.append((row[f"{maturity}Y_ASK"] + row[f"{maturity}Y_BID"]) / 2.0 / 100.0)
    frame = pd.DataFrame({"MaturityYears": maturities, "SwapRateSimple": mids})
    frame["SwapRateCC"] = np.log1p(frame["SwapRateSimple"])
    return frame


def pchip_interpolate(maturities: np.ndarray, values: np.ndarray, target: np.ndarray | float) -> np.ndarray:
    interpolator = PchipInterpolator(maturities, values, extrapolate=True)
    return interpolator(target)


def apply_figure_style(fig: go.Figure, title: str, height: int = 440, width: int = 980) -> go.Figure:
    fig.update_layout(
        title={"text": title, "x": 0.5, "xanchor": "center"},
        template="plotly_white",
        colorway=COLORWAY,
        font={"family": "Avenir Next, Arial, sans-serif", "size": 13, "color": "#16324f"},
        paper_bgcolor="#f9fafb",
        plot_bgcolor="#ffffff",
        height=height,
        width=width,
        legend={
            "orientation": "h",
            "yanchor": "top",
            "y": -0.20,
            "xanchor": "center",
            "x": 0.5,
            "bgcolor": "rgba(255,255,255,0.85)",
            "bordercolor": "#d9e2ec",
            "borderwidth": 1,
        },
        margin={"l": 60, "r": 30, "t": 80, "b": 80},
        hovermode="x unified",
    )
    fig.update_xaxes(showgrid=True, gridcolor="#e5ecf6", zeroline=False)
    fig.update_yaxes(showgrid=True, gridcolor="#e5ecf6", zeroline=False)
    return fig


def make_curve_figure(curve_table: pd.DataFrame, title: str, rate_col: str, forward_col: str) -> go.Figure:
    fig = make_subplots(rows=1, cols=2, subplot_titles=("Spot Curve", "Forward Curve"))
    fig.add_trace(
        go.Scatter(x=curve_table["MaturityYears"], y=100.0 * curve_table[rate_col], mode="lines", name="Spot"),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=curve_table["MaturityYears"],
            y=100.0 * curve_table[forward_col],
            mode="lines",
            name="Forward",
        ),
        row=1,
        col=2,
    )
    fig.update_xaxes(title_text="Maturity (Years)")
    fig.update_yaxes(title_text="Rate (%)")
    return apply_figure_style(fig, title, height=440, width=1040)


def make_breakeven_curve_figure(curve_table: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=curve_table["MaturityYears"],
            y=100.0 * curve_table["NominalSpotRateCC"],
            mode="lines",
            name="Nominal Spot",
            line={"width": 3},
        )
    )
    fig.add_trace(
        go.Scatter(
            x=curve_table["MaturityYears"],
            y=100.0 * curve_table["RealSpotRateCC"],
            mode="lines",
            name="Real Spot",
            line={"width": 3},
        )
    )
    fig.add_trace(
        go.Scatter(
            x=curve_table["MaturityYears"],
            y=100.0 * curve_table["BreakevenCC"],
            mode="lines",
            name="Breakeven Inflation",
            line={"width": 3, "dash": "dash"},
        )
    )
    fig.update_xaxes(title_text="Maturity (Years)")
    fig.update_yaxes(title_text="Rate (%)")
    return apply_figure_style(fig, "Nominal, Real, and Breakeven Curves")


def make_fit_diagnostics_figure(fit: NelsonSiegelFit) -> go.Figure:
    observations = np.arange(1, len(fit.observed_prices) + 1)
    fig = make_subplots(rows=1, cols=2, subplot_titles=("Observed vs. Fitted Prices", "Pricing Residuals"))
    fig.add_trace(
        go.Scatter(
            x=fit.observed_prices,
            y=fit.fitted_prices,
            mode="markers",
            name="Securities",
            marker={"size": 9},
            showlegend=False,
        ),
        row=1,
        col=1,
    )
    diagonal_min = float(min(fit.observed_prices.min(), fit.fitted_prices.min()))
    diagonal_max = float(max(fit.observed_prices.max(), fit.fitted_prices.max()))
    fig.add_trace(
        go.Scatter(
            x=[diagonal_min, diagonal_max],
            y=[diagonal_min, diagonal_max],
            mode="lines",
            name="45-degree line",
            line={"dash": "dot", "width": 2},
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Bar(
            x=observations,
            y=fit.observed_prices - fit.fitted_prices,
            name="Residual",
            marker_color="#e36414",
            showlegend=False,
        ),
        row=1,
        col=2,
    )
    fig.update_xaxes(title_text="Observed Price", row=1, col=1)
    fig.update_yaxes(title_text="Fitted Price", row=1, col=1)
    fig.update_xaxes(title_text="Security Index", row=1, col=2)
    fig.update_yaxes(title_text="Observed - Fitted", row=1, col=2)
    return apply_figure_style(fig, f"{fit.name} Nelson-Siegel Fit Diagnostics", height=460, width=1080)


def make_history_figure(history: pd.DataFrame) -> go.Figure:
    fig = make_subplots(rows=2, cols=1, subplot_titles=("10-Year Nominal and Real Rates", "2-Year and 10-Year Breakevens"))
    fig.add_trace(go.Scatter(x=history["Date"], y=100.0 * history["SVENY10"] / 100.0, name="10Y Nominal"), row=1, col=1)
    fig.add_trace(go.Scatter(x=history["Date"], y=100.0 * history["TIPSY10"] / 100.0, name="10Y Real"), row=1, col=1)
    fig.add_trace(go.Scatter(x=history["Date"], y=100.0 * history["BE02"], name="2Y Breakeven"), row=2, col=1)
    fig.add_trace(go.Scatter(x=history["Date"], y=100.0 * history["BE10"], name="10Y Breakeven"), row=2, col=1)
    fig.update_yaxes(title_text="Rate (%)")
    return apply_figure_style(fig, "Historical Real, Nominal, and Breakeven Rates", height=760)


def make_pca_figure(loadings: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    for column in ["PC1", "PC2", "PC3"]:
        fig.add_trace(go.Scatter(x=loadings["MaturityYears"], y=loadings[column], mode="lines+markers", name=column))
    fig.update_xaxes(title_text="Maturity (Years)")
    fig.update_yaxes(title_text="Loading")
    return apply_figure_style(fig, "Breakeven Inflation PCA Loadings")


def make_pca_scree_figure(eigen_table: pd.DataFrame) -> go.Figure:
    scree = eigen_table.head(6).copy()
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=scree["Component"],
            y=100.0 * scree["ExplainedVariance"],
            name="Explained Variance",
            marker_color="#0f4c5c",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=scree["Component"],
            y=100.0 * scree["CumulativeVariance"],
            mode="lines+markers",
            name="Cumulative Variance",
            yaxis="y2",
            line={"width": 3},
        )
    )
    fig.update_layout(
        yaxis2={
            "title": "Cumulative Variance (%)",
            "overlaying": "y",
            "side": "right",
            "showgrid": False,
        }
    )
    fig.update_xaxes(title_text="Principal Component")
    fig.update_yaxes(title_text="Explained Variance (%)")
    return apply_figure_style(fig, "Breakeven Inflation PCA Scree Plot")


def make_shock_hedge_figure(shock_hedge_table: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=shock_hedge_table["ShockBps"],
            y=np.abs(shock_hedge_table["ShockMatchedHedgeRatio"]),
            mode="lines+markers",
            name="Absolute Hedge Ratio",
            line={"width": 3},
        )
    )
    fig.update_xaxes(title_text="Parallel Rate Shock (bp)")
    fig.update_yaxes(title_text="Treasury Par per 1 TIPS Par")
    return apply_figure_style(fig, "Finite-Shock Duration Hedge Ratios")


def make_swap_basis_figure(swap_curve: pd.DataFrame) -> go.Figure:
    fig = make_subplots(rows=1, cols=2, subplot_titles=("Bond vs. Swap Inflation Compensation", "Swap-Cash Basis"))
    fig.add_trace(
        go.Scatter(
            x=swap_curve["MaturityYears"],
            y=100.0 * swap_curve["BondBreakevenCC"],
            mode="lines+markers",
            name="Bond Breakeven",
            line={"width": 3},
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=swap_curve["MaturityYears"],
            y=100.0 * swap_curve["SwapRateCC"],
            mode="lines+markers",
            name="Swap Inflation Rate",
            line={"width": 3},
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Bar(
            x=swap_curve["MaturityYears"],
            y=swap_curve["SwapBondBasisBps"],
            name="Basis (bp)",
            marker_color="#5f0f40",
            showlegend=False,
        ),
        row=1,
        col=2,
    )
    fig.update_xaxes(title_text="Maturity (Years)")
    fig.update_yaxes(title_text="Rate (%)", row=1, col=1)
    fig.update_yaxes(title_text="Basis (bp)", row=1, col=2)
    return apply_figure_style(fig, "Inflation Swap vs. Bond Breakeven Comparison", height=460, width=1100)


def make_backtest_figure(backtest: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=backtest["Date"], y=backtest["UnhedgedPnL"], mode="lines+markers", name="Unhedged TIPS"))
    fig.add_trace(go.Scatter(x=backtest["Date"], y=backtest["NominalHedgedPnL"], mode="lines+markers", name="Nominal Hedge"))
    fig.add_trace(go.Scatter(x=backtest["Date"], y=backtest["CombinedHedgedPnL"], mode="lines+markers", name="Nominal + Inflation Hedge"))
    fig.update_xaxes(title_text="Date")
    fig.update_yaxes(title_text="Cumulative PnL ($)")
    return apply_figure_style(fig, "Backtest of JCH TIPS Hedge Performance")


def run_pca(monthly_breakeven: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    change_columns = [f"BE{maturity:02d}" for maturity in range(2, 21)]
    data = monthly_breakeven[change_columns].diff().dropna()
    cov = np.cov(data.to_numpy().T, ddof=1)
    eigenvalues, eigenvectors = np.linalg.eigh(cov)
    order = np.argsort(eigenvalues)[::-1]
    eigenvalues = eigenvalues[order]
    eigenvectors = eigenvectors[:, order]
    explained = eigenvalues / eigenvalues.sum()
    eigen_table = pd.DataFrame(
        {
            "Component": [f"PC{i}" for i in range(1, len(eigenvalues) + 1)],
            "Eigenvalue": eigenvalues,
            "ExplainedVariance": explained,
            "CumulativeVariance": np.cumsum(explained),
        }
    )
    loadings = pd.DataFrame(
        {
            "MaturityYears": np.arange(2, 21, dtype=float),
            "PC1": eigenvectors[:, 0],
            "PC2": eigenvectors[:, 1],
            "PC3": eigenvectors[:, 2],
        }
    )
    return eigen_table, loadings


def run_backtest(
    nominal_hedge_ratio: float,
    swap_notional: float,
    initial_swap_rate_simple: float,
    timeseries: pd.DataFrame,
    swaps: pd.DataFrame,
    cpi: pd.Series,
) -> pd.DataFrame:
    results = []
    base_tips_value = float(timeseries.loc[0, "TIPSMid"] * timeseries.loc[0, "Index Ratio"])
    base_treasury_dirty = float(timeseries.loc[0, "TreasuryMid"] + timeseries.loc[0, "Accrued Interest"])
    base_reference_cpi = reference_cpi(timeseries.loc[0, "Date"], cpi)
    original_horizon = 9.0
    locked_factor = (1.0 + initial_swap_rate_simple) ** original_horizon

    for index, row in timeseries.iterrows():
        tips_value = float(row["TIPSMid"] * row["Index Ratio"])
        tips_coupon = 0.0
        if index > 0:
            tips_coupon = float((0.125 / 2.0) * timeseries.loc[1:index, "Index Ratio"].sum())
        tips_pnl_per_100 = tips_value - base_tips_value + tips_coupon

        treasury_dirty = np.nan
        treasury_total_return_per_100 = np.nan
        if pd.notna(row["TreasuryMid"]) and pd.notna(row["Accrued Interest"]):
            treasury_dirty = float(row["TreasuryMid"] + row["Accrued Interest"])
            treasury_coupons = float(index) * 1.0
            treasury_total_return_per_100 = treasury_dirty - base_treasury_dirty + treasury_coupons

        elapsed = (row["Date"] - timeseries.loc[0, "Date"]).days / 365.25
        remaining = max(original_horizon - elapsed, 1.0)
        curve = midpoint_swap_curve(swaps, row["Date"])
        current_cc_rates = curve["SwapRateCC"].to_numpy()
        current_cc = float(pchip_interpolate(curve["MaturityYears"].to_numpy(), current_cc_rates, remaining))
        realized_factor = reference_cpi(row["Date"], cpi) / base_reference_cpi

        if np.isnan(treasury_dirty):
            discount_rate = 0.0
            discount_factor = 1.0
        else:
            discount_rate = solve_flat_continuous_yield(treasury_dirty, row["Date"], "2022-02-15", 0.02)
            discount_factor = float(np.exp(-discount_rate * remaining))

        swap_value_per_1 = discount_factor * (realized_factor * np.exp(current_cc * remaining) - locked_factor)
        swap_pnl = -swap_notional * swap_value_per_1
        nominal_hedge_pnl = np.nan if np.isnan(treasury_total_return_per_100) else -nominal_hedge_ratio * treasury_total_return_per_100
        combined = np.nan if np.isnan(nominal_hedge_pnl) else tips_pnl_per_100 + nominal_hedge_pnl + swap_pnl
        results.append(
            {
                "Date": row["Date"],
                "UnhedgedPnL": tips_pnl_per_100,
                "NominalHedgedPnL": np.nan if np.isnan(nominal_hedge_pnl) else tips_pnl_per_100 + nominal_hedge_pnl,
                "CombinedHedgedPnL": combined,
                "SwapMtMPer1Notional": swap_value_per_1,
            }
        )
    return pd.DataFrame(results)


def run_full_analysis() -> dict[str, Any]:
    tips, tips_cf, tips_mat = load_tips_cross_section()
    nominal, nominal_cf, nominal_mat = load_nominal_cross_section()
    swaps = load_swap_quotes()
    monthly_nominal, monthly_real = load_monthly_nominal_real()
    monthly_breakeven = build_monthly_breakeven(monthly_nominal.copy(), monthly_real.copy())
    cpi = load_cpi()
    timeseries = load_bond_timeseries()

    real_fit = fit_nelson_siegel(
        "Real",
        tips["MidPrice"].to_numpy(),
        tips_cf,
        tips_mat,
        starting_grid={
            "beta0": [0.00, 0.01, 0.02, 0.03],
            "beta1": [-0.05, -0.02, 0.00],
            "beta2": [-0.10, -0.05, 0.00, 0.05],
            "lambda": [0.30, 1.00, 2.50, 5.00, 10.00],
        },
    )
    nominal_fit = fit_nelson_siegel(
        "Nominal",
        nominal["DirtyPrice"].to_numpy(),
        nominal_cf,
        nominal_mat,
        starting_grid={
            "beta0": [0.01, 0.02, 0.03, 0.04],
            "beta1": [-0.03, -0.01, 0.00],
            "beta2": [-0.05, 0.00, 0.05],
            "lambda": [0.50, 1.50, 5.00, 10.00],
        },
    )

    curve = nominal_fit.curve_table.merge(
        real_fit.curve_table[["MaturityYears", "SpotRateCC", "ForwardRateCC", "DiscountFactor"]].rename(
            columns={
                "SpotRateCC": "RealSpotRateCC",
                "ForwardRateCC": "RealForwardRateCC",
                "DiscountFactor": "RealDiscountFactor",
            }
        ),
        on="MaturityYears",
    ).rename(columns={"SpotRateCC": "NominalSpotRateCC", "ForwardRateCC": "NominalForwardRateCC", "DiscountFactor": "NominalDiscountFactor"})
    curve["BreakevenCC"] = curve["NominalSpotRateCC"] - curve["RealSpotRateCC"]

    tips_index = int(tips.index[tips["Security as of 1/15/2013"].str.contains("01/15/22", regex=False)][0])
    treasury_index = int(
        nominal.index[
            (nominal["Maturity"].astype(str) == "2/15/2022")
            & (nominal["Coupon Rate (percent per annum)"] == 2.0)
        ][0]
    )
    tips_analytics = weighted_duration_convexity(tips_cf[tips_index], tips_mat[tips_index], real_fit.params)
    nominal_analytics = weighted_duration_convexity(nominal_cf[treasury_index], nominal_mat[treasury_index], nominal_fit.params)

    tips_market_price = float(tips.loc[tips_index, "MidPrice"] * tips.loc[tips_index, "Index Ratio"])
    nominal_market_price = float(nominal.loc[treasury_index, "DirtyPrice"])
    nominal_hedge_ratio = (tips_market_price * tips_analytics["duration"]) / (
        nominal_market_price * nominal_analytics["duration"]
    )

    shock_rows = []
    for shift_bps in [-200, -100, 100, 200]:
        shift = shift_bps / 10000.0
        tips_repriced = reprice_parallel_shift(tips_cf[tips_index], tips_mat[tips_index], real_fit.params, shift)
        nominal_repriced = reprice_parallel_shift(nominal_cf[treasury_index], nominal_mat[treasury_index], nominal_fit.params, shift)
        hedge_ratio = -(tips_repriced - tips_analytics["price"]) / (nominal_repriced - nominal_analytics["price"])
        shock_rows.append(
            {
                "ShockBps": shift_bps,
                "TIPSExactPriceChangePer100": tips_repriced - tips_analytics["price"],
                "TreasuryExactPriceChangePer100": nominal_repriced - nominal_analytics["price"],
                "ShockMatchedHedgeRatio": hedge_ratio,
            }
        )
    shock_hedge_table = pd.DataFrame(shock_rows)

    swap_curve = midpoint_swap_curve(swaps, pd.Timestamp("2013-01-15"))
    swap_curve["NominalSpotCC"] = pchip_interpolate(
        curve["MaturityYears"].to_numpy(), curve["NominalSpotRateCC"].to_numpy(), swap_curve["MaturityYears"].to_numpy()
    )
    swap_curve["RealSpotCCFromSwap"] = swap_curve["NominalSpotCC"] - swap_curve["SwapRateCC"]
    swap_curve["BondBreakevenCC"] = pchip_interpolate(
        curve["MaturityYears"].to_numpy(), curve["BreakevenCC"].to_numpy(), swap_curve["MaturityYears"].to_numpy()
    )
    swap_curve["SwapBondBasisBps"] = 10000.0 * (swap_curve["SwapRateCC"] - swap_curve["BondBreakevenCC"])

    inflation_duration = tips_analytics["duration"]
    swap_9y = float(swap_curve.loc[swap_curve["MaturityYears"] == 9, "SwapRateSimple"].iloc[0])
    treasury_proxy_yield = solve_flat_continuous_yield(
        float(timeseries.loc[0, "TreasuryMid"] + timeseries.loc[0, "Accrued Interest"]),
        timeseries.loc[0, "Date"],
        "2022-02-15",
        0.02,
    )
    swap_sensitivity_per_1 = 9.0 * np.exp(-treasury_proxy_yield * 9.0) * (1.0 + swap_9y) ** 9.0
    swap_notional_per_100_tips = (tips_market_price * inflation_duration) / swap_sensitivity_per_1

    backtest = run_backtest(nominal_hedge_ratio, swap_notional_per_100_tips, swap_9y, timeseries.iloc[:4].copy(), swaps, cpi)

    eigen_table, pca_loadings = run_pca(monthly_breakeven)

    parameter_table = pd.DataFrame(
        {
            "Parameter": [r"$\\beta_0$", r"$\\beta_1$", r"$\\beta_2$", r"$\\lambda$"],
            "Real": real_fit.params,
            "Nominal": nominal_fit.params,
        }
    )
    verification_table = pd.DataFrame(
        [
            {
                "Security": "TII 0.125 01/15/22",
                "AnalyticalDuration": tips_analytics["duration"],
                "FiniteDifferenceDuration": finite_difference_greeks(tips_cf[tips_index], tips_mat[tips_index], real_fit.params)[
                    "duration"
                ],
                "AnalyticalConvexity": tips_analytics["convexity"],
                "FiniteDifferenceConvexity": finite_difference_greeks(
                    tips_cf[tips_index], tips_mat[tips_index], real_fit.params
                )["convexity"],
            },
            {
                "Security": "T 2 02/15/22",
                "AnalyticalDuration": nominal_analytics["duration"],
                "FiniteDifferenceDuration": finite_difference_greeks(
                    nominal_cf[treasury_index], nominal_mat[treasury_index], nominal_fit.params
                )["duration"],
                "AnalyticalConvexity": nominal_analytics["convexity"],
                "FiniteDifferenceConvexity": finite_difference_greeks(
                    nominal_cf[treasury_index], nominal_mat[treasury_index], nominal_fit.params
                )["convexity"],
            },
        ]
    )
    security_table = pd.DataFrame(
        [
            {
                "Security": "TII 0.125 01/15/22",
                "ModelPricePer100": tips_analytics["price"],
                "MarketNominalPricePer100": tips_market_price,
                "Duration": tips_analytics["duration"],
                "Convexity": tips_analytics["convexity"],
            },
            {
                "Security": "T 2 02/15/22",
                "ModelPricePer100": nominal_analytics["price"],
                "MarketNominalPricePer100": nominal_market_price,
                "Duration": nominal_analytics["duration"],
                "Convexity": nominal_analytics["convexity"],
            },
        ]
    )
    hedge_table = pd.DataFrame(
        {
            "Metric": [
                "Nominal duration hedge ratio (Treasury par per 1 TIPS par)",
                "Treasury par to short against $200mm TIPS",
                "Inflation duration of TIPS",
                "9Y inflation swap notional per 100 TIPS par",
                "9Y inflation swap notional for $200mm TIPS par",
            ],
            "Value": [
                nominal_hedge_ratio,
                nominal_hedge_ratio * 200_000_000.0,
                inflation_duration,
                swap_notional_per_100_tips,
                swap_notional_per_100_tips * 2_000_000.0,
            ],
        }
    )
    arbitrage_table = swap_curve[["MaturityYears", "BondBreakevenCC", "SwapRateCC", "SwapBondBasisBps"]].copy()
    summary_metrics = {
        "tips_market_price": tips_market_price,
        "nominal_market_price": nominal_market_price,
        "nominal_hedge_ratio": nominal_hedge_ratio,
        "inflation_duration": inflation_duration,
        "swap_9y_simple": swap_9y,
        "swap_9y_cc": float(np.log1p(swap_9y)),
        "swap_sensitivity_per_1": float(swap_sensitivity_per_1),
        "treasury_proxy_yield": float(treasury_proxy_yield),
    }

    summary = {
        "real_fit": real_fit,
        "nominal_fit": nominal_fit,
        "curve": curve,
        "monthly_breakeven": monthly_breakeven,
        "parameter_table": parameter_table,
        "security_table": security_table,
        "verification_table": verification_table,
        "shock_hedge_table": shock_hedge_table,
        "hedge_table": hedge_table,
        "swap_curve": swap_curve,
        "backtest": backtest,
        "pca_eigen_table": eigen_table,
        "pca_loadings": pca_loadings,
        "arbitrage_table": arbitrage_table,
        "summary_metrics": summary_metrics,
        "figures": {
            "real_curve": make_curve_figure(
                real_fit.curve_table.rename(columns={"SpotRateCC": "RealSpotRateCC", "ForwardRateCC": "RealForwardRateCC"}),
                "Real Yield and Forward Curves",
                "RealSpotRateCC",
                "RealForwardRateCC",
            ),
            "real_fit_diagnostics": make_fit_diagnostics_figure(real_fit),
            "nominal_curve": make_curve_figure(
                nominal_fit.curve_table.rename(columns={"SpotRateCC": "NominalSpotRateCC", "ForwardRateCC": "NominalForwardRateCC"}),
                "Nominal Yield and Forward Curves",
                "NominalSpotRateCC",
                "NominalForwardRateCC",
            ),
            "nominal_fit_diagnostics": make_fit_diagnostics_figure(nominal_fit),
            "breakeven_curve": make_breakeven_curve_figure(curve),
            "history": make_history_figure(monthly_breakeven),
            "pca": make_pca_figure(pca_loadings),
            "pca_scree": make_pca_scree_figure(eigen_table),
            "shock_hedge": make_shock_hedge_figure(shock_hedge_table),
            "swap_basis": make_swap_basis_figure(swap_curve),
            "backtest": make_backtest_figure(backtest),
        },
    }
    return summary
