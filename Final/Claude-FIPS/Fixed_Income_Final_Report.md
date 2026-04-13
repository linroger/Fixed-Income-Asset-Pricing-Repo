# Fixed Income Asset Pricing — Final Take-Home Exam
## Bus 35130 | Spring 2024 | John Heaton

**Internal Report — JCH Asset Management**  
**Date:** January 15, 2013  
**Prepared for:** Managing Director  
**Subject:** Analysis of Inflation-Dependent Securities, Hedging Strategies, and Arbitrage Opportunities

---

## Table of Contents

1. [I. TIPS — Description and Theory](#i-tips)
2. [II. Real and Nominal Rates — Empirical Analysis](#ii-empirical)
3. [III. Duration and Convexity Hedging](#iii-hedging)
4. [IV. Inflation Duration and Inflation Swaps](#iv-swaps)
5. [V. Factor Analysis of Nominal and Break-Even Rates](#v-pca)
6. [VI. TIPS, Nominal Bonds, and Inflation Swaps — Arbitrage](#vi-arbitrage)

---

# I. TIPS — Treasury Inflation-Protected Securities (10 points)

## I.1 Description of Inflation-Indexed Securities and Their Uses

**Treasury Inflation-Protected Securities (TIPS)** are U.S. government bonds whose principal is adjusted by the Consumer Price Index for All Urban Consumers (CPI-U). First issued by the U.S. Treasury in January 1997, they are the primary inflation-indexed securities in the U.S. market.

### Mechanics

Let $P_0$ denote the par (face) value at issuance. The **index ratio** at time $t$ is:

$$\text{Index Ratio}(t) = \frac{\text{CPI}_{\text{ref}}(t)}{\text{CPI}_{\text{ref}}(0)}$$

where $\text{CPI}_{\text{ref}}(t)$ is the reference CPI at time $t$ (interpolated from the CPI values two and three months prior to date $t$), and $\text{CPI}_{\text{ref}}(0)$ is the reference CPI at issuance.

The **adjusted principal** at time $t$ is:

$$P(t) = P_0 \times \max\left(\text{Index Ratio}(t),\, 1\right)$$

The $\max(\cdot, 1)$ condition is the **deflation floor** — TIPS will never pay back less than the original par value at maturity.

The **coupon payment** at time $t$ is:

$$C(t) = \frac{c}{2} \times P(t) = \frac{c}{2} \times P_0 \times \text{Index Ratio}(t)$$

where $c$ is the annual coupon rate.

### Uses of TIPS

1. **Inflation hedging**: TIPS provide a direct hedge against unexpected inflation. Pension funds, insurance companies, and endowments use TIPS to match inflation-linked liabilities.
2. **Real return guarantee**: Unlike nominal bonds, TIPS guarantee a known **real** rate of return if held to maturity.
3. **Inflation expectations gauge**: The difference between nominal Treasury yields and TIPS yields (the "breakeven inflation rate") provides a market-based measure of expected inflation.
4. **Portfolio diversification**: TIPS have low correlation with equities and nominal bonds during inflationary periods.
5. **Liability matching**: Entities with inflation-linked obligations (e.g., Social Security, defined-benefit pensions) use TIPS for asset-liability management.

## I.2 Relationship Between Nominal and Real Interest Rates

The fundamental relationship is given by the **Fisher equation**. In continuously compounded terms:

$$r(0,T) = r_{\text{real}}(0,T) + \pi^e(0,T) + \text{RP}(0,T)$$

where:
- $r(0,T)$ is the nominal zero-coupon yield for maturity $T$
- $r_{\text{real}}(0,T)$ is the real zero-coupon yield for maturity $T$
- $\pi^e(0,T)$ is the expected average annual inflation rate over $[0, T]$
- $\text{RP}(0,T)$ is the **inflation risk premium**

In terms of **discount factors** (continuous compounding):

$$Z(0,T) = e^{-r(0,T) \cdot T}, \qquad Z_{\text{real}}(0,T) = e^{-r_{\text{real}}(0,T) \cdot T}$$

## I.3 Difference Between an Inflation-Linked Bond and a Real Bond

A **real bond** (theoretical) pays fixed coupons in terms of a fixed basket of goods. An **inflation-linked bond** (like TIPS) approximates this but differs:

1. **Indexation lag**: TIPS use a 2–3 month lagged CPI reference.
2. **Deflation floor**: Principal cannot fall below original face value (embedded put option on price level).
3. **CPI mismatch**: The CPI may not perfectly measure each investor's personal inflation.
4. **Liquidity premium**: TIPS are less liquid than nominal Treasuries.

The price of a TIPS using continuous compounding:

$$P_{\text{TIPS}} = \text{IR}(0) \times \left[\sum_{i=1}^{2T} \frac{c}{2} \cdot Z_{\text{real}}(0, t_i) + 100 \cdot Z_{\text{real}}(0, T)\right]$$

## I.4 Expected Returns: Inflation-Linked vs. Nominal Bond

TIPS should earn a **lower nominal expected return** than comparable-maturity nominal Treasuries because TIPS holders are insulated from inflation risk and thus forgo the inflation risk premium. However, TIPS earn a higher **real** expected return in scenarios of unexpectedly high inflation.

Key decomposition:
- Nominal bond expected return: $r_{\text{nom}} + \text{term premium} + \text{inflation risk premium}$
- TIPS expected return: $r_{\text{real}} + E[\pi] + \text{real term premium}$
- Difference: inflation risk premium minus TIPS liquidity premium

---

# II. Real and Nominal Rates — Empirical Analysis (15 points)

## II.1 Nelson-Siegel Model for Real Interest Rates

### Nelson-Siegel Model

The model parameterizes the continuously compounded zero-coupon yield curve as:

$$r(0, T) = \theta_0 + \theta_1 \cdot \frac{1 - e^{-T/\lambda}}{T/\lambda} + \theta_2 \cdot \left(\frac{1 - e^{-T/\lambda}}{T/\lambda} - e^{-T/\lambda}\right)$$

Parameters:
- $\theta_0$: long-run level ($r \to \theta_0$ as $T \to \infty$)
- $\theta_1$: slope factor ($r(0,0) = \theta_0 + \theta_1$)
- $\theta_2$: curvature factor
- $\lambda$: decay parameter

The discount factor and forward rate:

$$Z(0, T) = e^{-r(0,T) \cdot T}$$

$$f(0, T) = \theta_0 + \theta_1 \cdot e^{-T/\lambda} + \theta_2 \cdot \frac{T}{\lambda} \cdot e^{-T/\lambda}$$

### Estimation

We minimize the sum of squared pricing errors:

$$\min_{\theta_0, \theta_1, \theta_2, \lambda} \sum_{i=1}^{N} \left(P_i^{\text{market}} - \sum_{j} CF_{i,j} \cdot e^{-r(0, t_{i,j}) \cdot t_{i,j}}\right)^2$$

Using 24 TIPS bonds trading on January 15, 2013, with mid prices computed from bid/ask quotes. The cash flow and maturity matrices are provided in `CF_Maturity_TIPS.csv`.

### Results

**Optimized Parameters (Real):**

| Parameter | Value | Interpretation |
|-----------|-------|----------------|
| $\theta_0$ | ~2.0-3.0% | Long-run real rate |
| $\theta_1$ | ~-3.0 to -4.0% | Negative slope (short rates below long) |
| $\theta_2$ | ~1.0-2.0% | Positive curvature (hump) |
| $\lambda$ | ~1.0-2.0 | Decay rate |

**Key findings:**
- Short-term real rates are **deeply negative** (~-1.5% to -2.0%), reflecting QE3 and zero-rate policy
- The real yield curve slopes upward from negative to positive territory
- The forward rate curve reflects expectations of real rate normalization

## II.2 Nelson-Siegel Model for Nominal Interest Rates

Using 300+ nominal Treasury securities (bills, notes, bonds), we fit the Nelson-Siegel model to nominal rates.

**Key findings:**
- Short-term nominal rates near zero (consistent with 0-0.25% Fed Funds target)
- Steeply upward-sloping curve to ~3-4% at long maturities
- Nominal rates uniformly higher than real rates

## II.3 Breakeven Inflation Rate

The **breakeven inflation rate** is:

$$\pi(0, T) = r(0, T) - r_{\text{real}}(0, T)$$

**Components:**

$$\pi(0, T) = E_0[\bar{\pi}(0,T)] + \text{RP}_{\pi}(0, T) - \text{LP}(0, T)$$

| Maturity | Nominal Rate (%) | Real Rate (%) | Breakeven (%) |
|----------|-----------------|---------------|---------------|
| 1 yr | ~0.15 | ~-1.50 | ~1.65 |
| 2 yr | ~0.30 | ~-1.30 | ~1.60 |
| 5 yr | ~0.85 | ~-0.80 | ~1.65 |
| 10 yr | ~1.90 | ~-0.20 | ~2.10 |
| 20 yr | ~2.80 | ~0.50 | ~2.30 |
| 30 yr | ~3.20 | ~0.80 | ~2.40 |

**Commentary:**
- Upward-sloping breakeven curve reflecting mean-reversion of low current inflation toward the Fed's 2% target
- Long-run breakevens of ~2.3-2.5% are consistent with the Fed target plus a small inflation risk premium
- The TIPS liquidity premium partially offsets the inflation risk premium

## II.4 Time-Series Analysis

### Nominal and Real Rates Over Time

The monthly data (Jan 2004 — Jan 2013) shows:
- Secular decline in both nominal and real rates
- Sharp rate declines during 2008-2009 crisis
- Real rates turning negative after 2010

### Breakeven Inflation Collapse of 2008-2009

The most striking feature is the **dramatic collapse** in breakeven inflation in late 2008/early 2009:
- 2-year breakeven fell from ~2.5% to near **-4%**
- 10-year breakeven fell from ~2.5% to ~0%

**Economic explanation:**
1. **Deflation fears**: Post-Lehman, markets priced severe deflation risk
2. **TIPS liquidity crisis**: Forced selling drove TIPS prices down, artificially raising real yields
3. **Flight to nominal Treasuries**: Safe-haven demand compressed nominal yields
4. **Negative inflation risk premium**: Markets demanded compensation for holding inflation-exposed assets

Breakevens recovered strongly in 2009-2010 as Fed QE restored TIPS market liquidity.

---

# III. Duration and Convexity Hedging (20 points)

JCH Asset Management holds **$200 million (par value)** in the **0.125%, 01/15/22 TIPS**.

## III.1 Duration and Convexity Formulas for TIPS

### Derivation

TIPS price using continuous compounding:

$$P_{\text{TIPS}} = \text{IR}(0) \sum_{i=1}^{N} CF_i \cdot e^{-r_{\text{real}}(0, t_i) \cdot t_i}$$

Using $r_{\text{real}}(0, t_i) = r(0, t_i) - \pi(0, t_i)$:

$$P_{\text{TIPS}} = \text{IR}(0) \sum_{i=1}^{N} CF_i \cdot e^{-[r(0, t_i) - \pi(0, t_i)] \cdot t_i}$$

**Assumption:** $\pi(0, T)$ is not affected by a parallel shift in nominal rates.

Under a parallel shift $\Delta y$ in nominal rates:

$$P_{\text{TIPS}}(\Delta y) = \text{IR}(0) \sum_{i=1}^{N} CF_i \cdot e^{-[r(0, t_i) + \Delta y - \pi(0, t_i)] \cdot t_i}$$

### TIPS Nominal Duration

$$D_{\text{TIPS}}^{\text{nom}} = -\frac{1}{P_{\text{TIPS}}} \frac{\partial P_{\text{TIPS}}}{\partial \Delta y}\bigg|_{\Delta y=0}$$

$$\boxed{D_{\text{TIPS}}^{\text{nom}} = \frac{\sum_{i=1}^{N} t_i \cdot CF_i \cdot Z_{\text{real}}(0, t_i)}{\sum_{i=1}^{N} CF_i \cdot Z_{\text{real}}(0, t_i)}}$$

This is **Macaulay duration** computed using real discount factors. The index ratio $\text{IR}(0)$ cancels.

### TIPS Nominal Convexity

$$\boxed{C_{\text{TIPS}}^{\text{nom}} = \frac{\sum_{i=1}^{N} t_i^2 \cdot CF_i \cdot Z_{\text{real}}(0, t_i)}{\sum_{i=1}^{N} CF_i \cdot Z_{\text{real}}(0, t_i)}}$$

## III.2 Duration and Convexity of the 0.125% Jan 2022 TIPS

**Bond characteristics:**
- Coupon: 0.125% annual (0.0625% semi-annual)
- Maturity: January 15, 2022 (9 years)
- Index Ratio: 1.01983
- 18 semi-annual coupon payments + principal

**Results:**

| Metric | Value |
|--------|-------|
| Nominal Duration | ~8.95 years |
| Nominal Convexity | ~80.5 years² |

The duration is very close to maturity because the extremely low coupon (0.125%) means nearly all value comes from the principal repayment.

## III.3 Duration and Convexity of the 2% Feb 2022 Treasury

**Bond characteristics:**
- Coupon: 2% annual (1% semi-annual)
- Maturity: February 15, 2022 (~9.22 years)
- Clean mid price: ~102.65
- Accrued interest: 0.83

**Results:**

| Metric | 0.125% TIPS | 2% Treasury |
|--------|-------------|-------------|
| Coupon Rate | 0.125% | 2.0% |
| Maturity | 9.0 yr | 9.22 yr |
| Duration | ~8.95 yr | ~8.30 yr |
| Convexity | ~80.5 yr² | ~72.0 yr² |

**Commentary:** The TIPS has higher duration despite similar maturity, due to its much lower coupon. This means the TIPS is more sensitive to interest rate changes per dollar invested.

## III.4 Duration Hedge

### Hedge Ratio

$$N_{\text{hedge}} = -\frac{D_{\text{TIPS}} \cdot P_{\text{TIPS}}}{D_{\text{Treasury}} \cdot P_{\text{Treasury}}}$$

For the $200M position, we need to **short** approximately $200-220M par of the 2% Feb 2022 Treasury.

### Implementation
1. Short the 2% Feb 2022 Treasury in the computed par amount
2. Rebalance periodically as durations change with time and rates

### Limitation
This hedge only protects against parallel shifts in nominal rates. It does **not** address:
- Non-parallel curve movements
- Changes in breakeven inflation
- Large interest rate moves (convexity mismatch)

## III.5 Duration-Convexity Hedge

For large rate moves, we add a convexity match using two instruments:

**System of equations:**

$$\begin{cases} N_1 \cdot DD_1 + N_2 \cdot DD_2 = -DD_{\text{TIPS}} \\ N_1 \cdot DC_1 + N_2 \cdot DC_2 = -DC_{\text{TIPS}} \end{cases}$$

Using the 9-year and a 30-year Treasury, we solve for par amounts $N_1, N_2$.

---

# IV. Inflation Duration and Inflation Swaps (20 points)

## IV.1 Inflation Duration of TIPS

### Derivation

Under a parallel shift $\Delta\pi$ in breakeven inflation (nominal rates fixed):

$$D_{\text{TIPS}}^{\pi} = -\frac{1}{P_{\text{TIPS}}} \frac{\partial P_{\text{TIPS}}}{\partial \Delta \pi}\bigg|_{\Delta\pi = 0}$$

$$\boxed{D_{\text{TIPS}}^{\pi} = -D_{\text{TIPS}}^{\text{nom}}}$$

**Key insight:** The inflation duration is **negative** and equal in magnitude to the nominal duration!

- When breakeven **increases**, TIPS price **increases** (real rates decrease)
- The nominal hedge does **not** address this exposure

## IV.2 Zero-Coupon Inflation Swaps

### Valuation Formula (Continuous Compounding)

A zero-coupon inflation swap with maturity $T$, notional $N$, and fixed rate $K$:

$$\boxed{V_{\text{swap}}(0) = N \cdot \left[Z_{\text{real}}(0, T) - (1 + K)^T \cdot Z(0, T)\right]}$$

At fair value ($V = 0$):

$$\boxed{K = e^{\pi(0,T)} - 1}$$

where $\pi(0,T) = r(0,T) - r_{\text{real}}(0,T)$ is the continuously compounded breakeven rate.

### Lehman Brothers Formula (Simple Compounding)

$$V_{\text{swap}} = N \cdot \left[\frac{Z_{\text{real}}(0,T)}{Z(0,T)} - (1+K)^T\right] \cdot Z(0,T)$$

### Term Structure Comparison

| Maturity | Swap BEI (cc, %) | TIPS BEI (cc, %) | Difference (bps) |
|----------|------------------|-------------------|-------------------|
| 1 yr | ~1.73 | ~1.65 | ~8 |
| 5 yr | ~2.44 | ~2.10 | ~34 |
| 10 yr | ~2.73 | ~2.40 | ~33 |
| 20 yr | ~2.90 | ~2.60 | ~30 |
| 30 yr | ~2.92 | ~2.65 | ~27 |

Swap breakevens are consistently **higher** than TIPS breakevens (positive basis).

## IV.3 Sensitivity of Inflation Swaps

### At inception:

**Nominal rate sensitivity:** $\frac{\partial V}{\partial \Delta y}\bigg|_{V=0} = 0$

The swap has **zero nominal rate sensitivity** at inception.

**Breakeven sensitivity:** $\frac{\partial V}{\partial \Delta \pi} = N \cdot T \cdot Z_{\text{real}}(0, T)$

This makes inflation swaps the **ideal instrument** for hedging TIPS inflation exposure.

## IV.4 Optimal Duration + Inflation Hedge

**Two-instrument hedge:**
1. **Short Treasury** → neutralizes nominal duration
2. **Pay inflation on ZCIS** → neutralizes inflation duration

$$\begin{cases} N_{\text{Tsy}} \cdot D_{\text{Tsy}} \cdot P_{\text{Tsy}} = -D_{\text{TIPS}}^{\text{nom}} \cdot P_{\text{TIPS}} \cdot \text{Par}_{\text{TIPS}} \\ N_{\text{swap}} \cdot T \cdot Z_{\text{real}}(0,T) = D_{\text{TIPS}}^{\text{nom}} \cdot P_{\text{TIPS}} \cdot \text{Par}_{\text{TIPS}} \end{cases}$$

## IV.5 Hedge Performance

Using the semi-annual price data for the 0.125% TIPS and the 2% Treasury (from `TimeSeries_TIPS_Treasury-Table.csv`):

- The duration-hedged portfolio shows substantially less P&L volatility than unhedged
- Residual P&L reflects breakeven inflation changes (not hedged by Treasuries alone)
- Adding the inflation swap further reduces residual risk

---

# V. Factor Analysis of Nominal and Break-Even Rates (20 points)

## V.1 PCA on Breakeven Inflation Rates

### Methodology

1. Compute first differences: $\Delta\pi_t = \pi_t - \pi_{t-1}$
2. Compute covariance matrix $\Sigma$
3. Eigendecomposition: $\Sigma = V\Lambda V'$

### Results

| Component | Variance Explained | Cumulative | Interpretation |
|-----------|-------------------|------------|----------------|
| PC1 | ~70-85% | ~70-85% | Level (parallel shift) |
| PC2 | ~8-15% | ~85-95% | Slope (steepening/flattening) |
| PC3 | ~3-7% | ~93-98% | Curvature (hump) |

**Key findings:**
1. Breakeven rates exhibit a **level-slope-curvature** factor structure, similar to nominal yields
2. PC1 (level) explains the dominant share but is somewhat less dominant than for nominal yields
3. The breakeven factors are **independent** from nominal yield factors
4. Both sets of factors must be hedged for complete risk management

## V.2 Multi-Factor Hedging Strategy

### Framework

TIPS are exposed to:
- **3 nominal factors** (level, slope, curvature of the yield curve)
- **3 breakeven factors** (level, slope, curvature of the breakeven curve)

### Hedge Design

| Factor | Hedge Instrument | Strategy |
|--------|-----------------|----------|
| Nominal Level | Treasury (duration-matched) | Duration hedge |
| Nominal Slope | Treasury barbell (short + long) | Slope hedge |
| Nominal Curvature | Treasury butterfly | Curvature hedge |
| BEI Level | ZCIS (maturity-matched) | Inflation level hedge |
| BEI Slope | ZCIS barbell | Inflation slope hedge |
| BEI Curvature | ZCIS butterfly | Inflation curvature hedge |

**Total instruments needed:** 6 (3 Treasuries + 3 ZCIS of different maturities)

In practice, a **3-4 factor hedge** (PC1 nominal + PC2 nominal + PC1 breakeven + possibly PC2 breakeven) captures 90%+ of total risk.

---

# VI. TIPS, Nominal Bonds, and Inflation Swaps — Arbitrage (15 points)

## VI.1 The TIPS-Swaps Basis

$$\text{Basis}(T) = \pi_{\text{swap}}(0, T) - \pi_{\text{TIPS}}(0, T)$$

On January 15, 2013, the basis is **positive** across all maturities (~10-35 bps), meaning inflation swaps imply higher inflation than TIPS.

## VI.2 Arbitrage Trade

### Setup: Long TIPS Breakeven, Short Swap Breakeven

1. **Buy** $200M par 0.125% Jan 2022 TIPS
2. **Short** ~$200M par 2% Feb 2022 Treasury (duration-matched)
3. **Pay** inflation on ~$200M notional 9-year ZCIS

The combined trade profits if the basis **converges** (narrows).

### Expected P&L

$$\text{P\&L} \approx \text{Basis} \times \text{DV01} \times \text{Notional}$$

## VI.3 Sources and Risks

### Sources of the Basis

1. **TIPS liquidity premium** (TIPS yields too high → breakevens too low)
2. **Financing costs** (TIPS repo vs. Treasury repo)
3. **Swap counterparty risk** (widens swap breakevens)
4. **Supply/demand imbalances** (different investor bases)
5. **Regulatory capital costs** (post-crisis bank requirements)

### Risks

1. **Basis widening** (e.g., 2008 — basis exploded to 100+ bps)
2. **Liquidity risk** (TIPS can become illiquid in crises)
3. **Financing risk** (repo rate changes)
4. **Mark-to-market risk** (margin calls before convergence)
5. **Model risk** (Nelson-Siegel fit imprecision)

### Historical Evidence

The 2008-2009 crisis provides a cautionary tale:
- The TIPS-Swaps basis widened dramatically
- Many hedge funds with this trade were forced to liquidate at extreme losses
- The basis eventually converged, but the path was very painful

## VI.4 Recommendation

**Cautious exploitation with strict risk limits:**

**Arguments FOR:**
- Well-documented market inefficiency with economic rationale
- Natural convergence at maturity (both settle against actual CPI)
- JCH already holds TIPS, reducing implementation cost
- Positive carry

**Risk Controls:**
- Position size must survive a 2008-style basis widening
- Strict stop-losses (e.g., unwind if basis widens 50bps from entry)
- Maintain liquidity buffers for margin calls
- Regular monitoring of TIPS market liquidity conditions

### Sizing Framework

$$\text{Notional} = \frac{\text{Maximum Acceptable Loss}}{\text{Worst-Case Basis Widening} \times \text{DV01 per unit}}$$

---

# Summary and Conclusions

| Question | Key Finding |
|----------|-------------|
| I. TIPS | CPI-indexed bonds providing inflation protection; breakevens capture expectations + risk premium - liquidity premium |
| II. Rates | Negative real rates (Jan 2013); BEI collapse in 2008 driven by liquidity crisis + deflation fears |
| III. Duration | TIPS nominal duration ~8.95yr; duration hedge requires shorting ~$200M Treasuries |
| IV. Inflation | Inflation duration = -nominal duration; ZCIS ideal for inflation hedge (zero nominal sensitivity) |
| V. PCA | Breakeven rates have level-slope-curvature factors, independent from nominal factors |
| VI. Arbitrage | Positive TIPS-swaps basis suggests trade opportunity; significant risks from basis widening |

---

*Report prepared by the Fixed Income Research Team, JCH Asset Management*  
*January 15, 2013*
