# WaterSafe AI

WaterSafe AI is an environmental monitoring prototype for the HackTheCure Environmental Development track. It forecasts the next calendar day's average river turbidity using historical USGS measurements. It runs locally and requires no API key, account or external inference service.

## Run the application

Open `WaterSafeAI.html` directly in a modern browser. All UI features and ML inference work offline. Or host the `site/` folder as a static website. For an optional local Flask server:

```bash
python -m venv .venv
# Activate the virtual environment for your operating system.
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:8000. No external API is called during use. The browser executes the numerical inference for all four fitted models from the exported trees or coefficients, including the comparison baseline.

## Features

- Overview of archived water sensor measurements and next-day forecast.
- Forecast plot, station test history and empirical prediction interval.
- Offline map with three real USGS monitoring stations and station selection.
- Interactive scenario lab, live predictions from four model types and persistence baseline.
- Validation/test metrics, permutation importance and split methodology.
- Filterable data table and CSV export.
- Responsive layout and light/dark theme.

## Data and method

USGS [Water Data for the Nation](https://waterdata.usgs.gov/) provides daily means (statistic code 00003) for January 1, 2020 through December 31, 2025. Bundled raw CSVs are in `data/raw/`. The public source can be retrieved using `download_data.py` and does not require credentials. The app includes a fixed historical snapshot, not live readings.

| Station | USGS ID |
|---|---|
| Potomac River at Little Falls | [01646500](https://waterdata.usgs.gov/monitoring-location/USGS-01646500/) |
| Potomac River at Point of Rocks | [01638500](https://waterdata.usgs.gov/monitoring-location/USGS-01638500/) |
| Delaware River at Trenton | [01463500](https://waterdata.usgs.gov/monitoring-location/USGS-01463500/) |

Parameters: turbidity (63680, FNU), discharge (00060, cubic feet per second), water temperature (00010, °C), specific conductance (00095, µS/cm), dissolved oxygen (00300, mg/L). pH was requested but no matching daily mean records were returned for these sites, so it is not included. Raw files retain source qualifiers and approval status. Only approved readings are used; readings flagged for equipment or maintenance are excluded. Other qualifiers (including estimated values and below-detection-limit values) retain their reported numeric value; this is a limitation. Missing observations are not filled. A training example requires complete model inputs and a next-day turbidity measurement. Lag features are taken from earlier calendar dates; rolling means exclude the current day. Stations have different available observation periods.

Target is tomorrow's daily mean turbidity in FNU, modeled as log(1 + turbidity) and transformed back to the original units. Inputs include current and recent turbidity, prior-week mean, flow, previous-day flow, temperature, conductivity, oxygen, cyclic seasonal terms and station indicators. Training uses target dates in 2020–2023. Validation uses 2024 and chooses the model by MAE. 2025 is held out for testing. All four models use the same examples and features. The persistence baseline predicts tomorrow will equal today. The empirical 80% interval adds/subtracts the 80th percentile of absolute validation error, with a nonnegative lower bound. It is not a guaranteed confidence interval or a health threshold. The station training-period 90th percentile is an environmental reference only, not a regulatory standard.

### Reproduce the models

```bash
python train.py
python build.py
python -m pytest -q
node tests/model_parity.cjs
```

`train.py` exports JSON coefficients and decision trees to `site/assets/dataset.json`, along with statistics and history. `build.py` creates the browser bundle and fully offline standalone HTML. `data/metrics.json` contains the exact held-out metrics. `download_data.py` is optional and only needed to retrieve missing raw files. It queries USGS daily observations via the public Water Data download service. All data retrieval occurs outside app runtime.

## Results

The model comparison uses 3,226 training examples, 950 validation examples and 764 test examples. Linear Regression was selected by 2024 validation MAE, even though Gradient Boosting has a marginally smaller 2025 MAE. The latter was not used for model selection. Selected-model test MAE is 3.680 FNU, compared with 4.520 FNU for the persistence baseline (18.6% lower). RMSE is 18.828 FNU and R² is 0.406, showing that large errors remain. Interval test coverage is 78.3%. No claim of certification or medical safety is made.

## Limitations

This research prototype estimates a physical indicator, turbidity (cloudiness). Low turbidity does not establish that water is safe to drink. Chemical or microbial contamination cannot be diagnosed using this model. It only covers three US river stations and the archived measurement period. It may underpredict extreme events. The scenario panel explores statistical associations, not causal impact. No user health data is collected. Public deployment and use for actual operational decisions would require updated data, broader validation and appropriate water-quality expertise.

## Attribution

- USGS Water Data for the Nation, public daily measurements. [Data download](https://api.waterdata.usgs.gov/download). Raw data are included for reproducibility. The USGS is not affiliated with this project and does not endorse it.
- Natural Earth [1:50m Admin-1 states and provinces, public-domain map data](https://www.naturalearthdata.com/). The included subset was retrieved from the [Natural Earth vector repository](https://github.com/nvkelso/natural-earth-vector).
- scikit-learn, XGBoost, NumPy, pandas and Flask, open-source libraries used for training or optional local serving.

## Verification

The reference build used Python 3.12, pandas 2.2.3, NumPy 2.3.5, scikit-learn 1.8.0, XGBoost 3.5.0 and Flask 3.1.3. Three Python tests and 15 cross-runtime inference comparisons passed. A Chromium/Playwright smoke test exercised all six screens, the station selector, scenario sliders, algorithm switch, reset, CSV download, theme and mobile navigation. To repeat the optional browser smoke test, install `playwright`, run `python -m playwright install chromium`, then `python tests/browser_test.py` (or set `CHROMIUM_PATH` to an installed Chromium binary). It writes screenshots to the project's parent directory.

The `PITCH.md` file contains a suggested English narration for the submission. Review it and record your own explanation before submitting. A separate captioned demo video is provided.
