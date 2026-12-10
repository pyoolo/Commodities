# Roadmap

What is planned next, the scope of the areas not yet covered by a project, and the reading behind the work. Finished projects are listed in the [main README](../README.md).

---

## Planned projects

In rough dependency order. Each will follow [CONTRIBUTING.md](CONTRIBUTING.md): a question, a baseline, tests, a seeded `run_analysis.py`.

| Project | Question |
|---------|----------|
| Storage valuation | What is a gas storage asset worth — rolling intrinsic vs full extrinsic value via Least-Squares Monte Carlo? |
| Spread option pricing | How far apart are Kirk, Margrabe and Monte Carlo on a spark spread, and where does each break down? |
| Weather-driven demand | How much of day-ahead gas demand is explained by HDD, and what does an ensemble forecast imply for the price distribution? |
| Swing contract valuation | What is the optionality in a take-or-pay contract worth under volume constraints? |
| LNG netback arbitrage | When does a US cargo go to Europe rather than Asia, and what is the diversion option worth? |
| TTF volatility playbook | Do the Henry Hub results of project 03 (event vol, seasonal premium, call skew) carry over to TTF, where LNG, Norwegian flows and storage regulation drive the market? |

---

## Areas not yet covered

These were placeholder folders in an earlier layout. Their scope is kept here until a project covers it.

### Derivatives pricing

Pricing and calibration for commodity derivatives.

- **Futures & forwards**: cost of carry, convenience yield extraction from the curve
- **Options**: Black-76 on futures, American options on physicals, Asian options (very common in commodities, since settlement is usually against a monthly average)
- **Spread options**: Margrabe, Kirk's approximation, Bachelier for spreads that can go negative
- **Swaps**: fixed-for-floating on a monthly index average
- **Term-structure models**: Gibson-Schwartz, Schwartz-Smith two-factor, seasonal extensions
- **Volatility**: implied surfaces, the Samuelson effect (vol rises approaching expiry), seasonal vol in gas and power

Notes specific to commodities:

- Use **Black-76**, not Black-Scholes — the underlying is a futures contract.
- Many payoffs are **average-price (Asian)**; do not price them as European.
- Spreads and some outright prices can be **negative** → normal (Bachelier) rather than lognormal dynamics.
- Power and gas need **spikes and mean reversion**, not GBM.

### Risk management

Measuring and controlling exposure on commodity positions.

- **VaR and Expected Shortfall**: historical, parametric, Monte Carlo
- **Stress testing**: 2008, 2014-16 oil crash, April 2020 negative WTI, 2021-22 European gas, LME nickel March 2022
- **Hedging**: optimal hedge ratio (OLS and dynamic), minimum-variance hedging, cross-hedging with a proxy commodity
- **Basis risk** — the main reason hedges fail in practice
- **Margining**: initial and variation margin, SPAN, margin-call simulation and liquidity buffers
- **Exposure limits**: per commodity, per sector, per maturity bucket

Reminders:

- Fat tails mean Gaussian VaR understates risk. Use ES and stress scenarios alongside it.
- A futures hedge that is right on price can still bankrupt you on cash flow if margin calls arrive before the physical settles.
- Correlations across commodity sectors break down exactly when you need them.

### Macro and cross-asset

How commodities interact with the rest of the financial system.

- **Inflation**: commodities as a hedge, pass-through to CPI/PPI, breakevens
- **US dollar**: the pricing-currency effect and the demand channel
- **Rates**: real rates and gold, cost of carry, financing of inventory
- **Business cycle**: copper and oil as leading indicators, China credit impulse
- **Equity links**: producers vs the underlying commodity, beta and operating leverage
- **Positioning & flows**: CFTC COT, index rebalancing (BCOM, S&P GSCI), ETF/ETC flows
- **Regimes**: correlation with equities and bonds conditional on the inflation regime

Benchmarks: Bloomberg Commodity Index (BCOM) · S&P GSCI (energy-heavy) · Rogers International Commodity Index. Note how differently they weight energy — index choice drives most of the performance difference.

### Market data

Ingestion, cleaning and storage of commodity time series. The contract calendars and roll logic already live in [`commodities_core`](../commodities_core); the rest is open.

- Download scripts per source (EIA, USDA, CFTC, exchanges, vendor APIs)
- **Continuous contract construction**: document, for every series, the roll rule (fixed calendar day, N days before expiry, open-interest or volume crossover), the adjustment (none, panama/difference, ratio) and which leg (front, second, constant-maturity blend). Unadjusted series give correct price levels but broken returns; adjusted series give correct returns but meaningless levels. Keep both.
- Data validation: gaps, stale prints, outliers, timezone and settlement alignment
- Local storage: Parquet or DuckDB, partitioned by commodity and date

### Physical and logistics

The physical layer: where the commodity actually is, and what it costs to move or store it. Project 04 covers spatial arbitrage; the rest is open.

- **Freight**: Baltic Dry Index, dirty/clean tanker rates (Worldscale), LNG shipping rates
- **Storage economics**: when contango pays for a storage trade, tank and warehouse capacity, floating storage
- **Refining**: configurations, yields, crack economics, turnaround seasonality
- **Trade flows**: exporter/importer maps, tracking via Kpler and Vortexa
- **Chokepoints**: Hormuz, Suez, Panama, Bosphorus, Malacca
- **Quality & grades**: API gravity, sulphur content, LME warrant brands, wheat protein specs
- **Contracts**: Incoterms (FOB, CIF, DES), assay, demurrage

Location and quality spreads, storage capacity and freight costs are the real economic constraints that anchor the futures curve. A carry signal without a storage-capacity check will eventually trade a spread that physically cannot converge.

### Fundamentals

Project 05 covers oil and soybean balances. Planned: metals balances, cost curves (marginal cost of production, breakeven by producer and region), policy notes (OPEC+ quotas, export bans, biofuel mandates, tariffs, strategic reserves) and structural themes (energy transition, electrification, critical minerals, food security).

Key reports to track: EIA STEO & Weekly Petroleum Status Report · IEA OMR · OPEC MOMR · USDA WASDE · ICSG / IAI / WBMS for metals · IGC for grains · GIE AGSI+ for EU gas storage.

---

## Reading list

**Books**
- *Commodity Option Pricing* — Iain Clark
- *Energy and Power Risk Management* — Eydeland & Wolyniec
- *The Economics of Commodity Markets* — Chevallier & Ielpo
- *Trading and Investing in Commodity Markets* — Radoslav Radev
- *Expected Returns* — Antti Ilmanen (commodities chapter)
- *Oil 101* — Morgan Downey
- *The Prize* — Daniel Yergin (history and context)

**Papers**
- Keynes (1930) — *Theory of Normal Backwardation*
- Working (1949) — *Theory of the Inverse Carrying Charge*
- Schwartz (1997) — *The Stochastic Behavior of Commodity Prices*
- Gorton & Rouwenhorst (2006) — *Facts and Fantasies about Commodity Futures*
- Erb & Harvey (2006) — *The Strategic and Tactical Value of Commodity Futures*
- Szymanowska et al. (2014) — *An Anatomy of Commodity Futures Risk Premia*

**Data portals**
EIA · IEA · OPEC · USDA · CFTC COT · GIE AGSI+ · LME · CME · ICE · Baker Hughes

**Glossary to write**
backwardation, basis, contango, convenience yield, crack spread, crush spread, EFP, first notice day, heat rate, prompt date, roll yield, stocks-to-use, theory of storage, warrant, Worldscale.
