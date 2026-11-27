# Blog 10 — Can Machine Learning Predict Tomorrow’s Bike-Sharing Rush?

Open `index.html` for the rendered article. The figures are embedded for offline viewing. Edit `index.qmd` to change the article.

## Rebuild

Install Quarto and Python. The project was verified with Quarto 1.7.34 and Python 3.12. In a terminal, switch to the extracted project folder and run:

```sh
python -m pip install -r requirements.txt
quarto render index.qmd
```

The Quarto project runs `code/prepare_quarto.py` before rendering. That script invokes `code/analyze.py` with the same Python interpreter. It reads the bundled raw data and rewrites the processed data, validation scores, held-out forecasts, test metrics and three 300-dpi figures. The random forest uses seed 41. The prose and embedded table figures in `index.qmd` represent the verified run. If you change the data or model settings, compare the article against the refreshed results before publishing.

## Files

- `index.qmd` contains the article, layout, figure references, footnotes and reproducibility notes.
- `_quarto.yml` configures the standalone render and analysis hook.
- `code/` contains the analysis and render preparation scripts.
- `data/raw/` contains the original UCI Bike Sharing files. The analysis uses `hour.csv`.
- `data/processed/model_hours.csv` records the forecast features and time split.
- `results/figures/` contains the article charts.
- `results/tables/` contains the hourly profile, validation grid, test predictions, test metrics and analysis summary.

The source dataset is Hadi Fanaee-T (2013), [Bike Sharing](https://doi.org/10.24432/C5W894), UCI Machine Learning Repository, CC BY 4.0. The [official download](https://archive.ics.uci.edu/static/public/275/bike+sharing+dataset.zip) contains the original snapshot.

## Add to a Quarto website

Place `index.qmd`, `code/`, `data/` and `results/` under `blog/posts/post10/`. Use the website’s existing project configuration. To refresh the analysis, run `python code/prepare_quarto.py` from the article folder before rendering the website. Keep the figure paths relative to `index.qmd`.
