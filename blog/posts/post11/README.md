# What Happens After a Surprise Rate Hike?
Scarlett Xie · Blog 11 · Quarto article

Use a Python 3.12 environment with Quarto 1.11.9 on PATH. In the extracted post11 folder run

    python -m pip install -r requirements.txt
    quarto render index.qmd

Edit index.qmd directly. Named BVAL...END markers are replaced by code/estimate.lua during rendering. This document filter runs code/model.py and code/display.py, then reads results/tables/values.txt. No nested _quarto.yml or generated Markdown include is required. Keep the Python environment active or set BLOG11_PYTHON to an absolute interpreter path. For a layout-only preview set BLOG11_SNAPSHOT=1 in the environment to use bundled estimates. Unset it to rerun inference. Review the prose after changing data or assumptions.

For a website, copy the whole post11 folder under blog/posts and run quarto render from the website root. Do not replace your site configuration. Check that the listing includes posts/*/index.qmd. The supplied preview is separate. Keep the figures for listing thumbnails. The standalone page embeds its own plots.

## Data
https://fred.stlouisfed.org/graph/fredgraph.csv?id=INDPRO,PCEPI,FEDFUNDS
Snapshot retrieved 2026-12-13, subset to 1983-12 through 2007-12 inclusive in data/raw/fred.csv. Federal Reserve Board INDPRO and FEDFUNDS and BEA PCEPI via FRED. Series metadata and terms at https://fred.stlouisfed.org/series/INDPRO, https://fred.stlouisfed.org/series/PCEPI and https://fred.stlouisfed.org/series/FEDFUNDS. Revised historical data, not real-time releases. Use the included snapshot for replication. FRED revisions can change estimates. No interpolation or seasonal adjustments added. The code asserts 289 unique consecutive monthly dates and positive complete data. First differences of log indexes times 100 plus the effective rate in percent give 288 rows in data/processed/monthly.csv.

## Estimation
Standardize all series with full-sample means and population SDs. Gaussian VAR with intercept and six lags. Matrix-normal coefficient prior conditional on covariance Sigma, row covariance diagonal with intercept variance factor 100 and lag j factor (0.25/j)^2 for each regressor. Column covariance Sigma. Means zero except first own rate lag 0.95. Sigma ~ inverse Wishart(6, 2I). Four overdispersed covariance starts 0.1, 0.3, 0.9, 2.7 times identity. Gibbs updates use full conditionals including k coefficient rows in conditional inverse Wishart degrees of freedom. Fixed seeds and independent random streams across chains. Three-lag fit uses the same seeds. No thinning. Horizon 0 through 36. Cholesky on each draw, shock scaled to +0.25 percentage points in original units. Accumulate growth responses before 100*expm1 conversion. Rate response in bp. Quantile bands pointwise. Same coefficient draws for funds-first sensitivity, followed by production and prices.

## Outputs
results/tables contains adf.csv (ADF p-values, intercept, AIC), checks.csv (rank split R-hat, bulk and tail ESS, lag-one autocorrelation), radius6.csv and radius3.csv (spectral radii), irf6.csv, irf3.csv, irffirst.csv (5/16/50/84/95 percentiles and negative share), paths.npy (baseline, chains stacked, IP/PCE/FF). Unrestricted posterior includes explosive draws for finite horizons. Do not extrapolate to long-run multipliers. Diagnostics apply to baseline only. results/figures contains 300 dpi panels and traces. Figure 1 uses HTML and CSS.

## Reader and stability check
The month slider reads stored quantiles embedded by code/display.py, without a network request or re-estimation. The three plots remain visible with scripting disabled. The finite-horizon checks in results/tables/stability.csv compare the unrestricted fit with the subset with companion radius below one. Raw chain paths are regenerated locally during rendering and omitted from the archive. Do not use code/display.py by itself before the first model run.

