# warming

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25462270.svg)](https://doi.org/10.5281/zenodo.25462270)

Ocean indices (NINO3.4, TSA and AMM) and monthly quartile forecasts of rainfall in Northeast Brazil: assessed lags, cross-validation and three machine learning models (Ridge regression, Random Forest and a dense neural network).

This repository holds the notebook, the runner, the release check and the article scripts used to test whether lagged associations between three ocean indices and monthly CHIRPS rainfall in three regions of Northeast Brazil translate into out-of-sample monthly forecast skill. Each model is compared with the same model without the index. The notebook downloads all input data from the original sources, fixes every random seed and writes a SHA-256 manifest of its outputs.

## Research question

Do the lagged associations between each index and monthly rainfall translate into out-of-sample forecast skill? Each index is evaluated on its own, in three targets (NNEB, INEB and ENEB), three cases (hydrological year, rainy season and dry season), for the whole target and for each 0.05° pixel.

The design keeps three things apart:

- **Association:** lagged correlation between the index at month t − L and the rainfall quantile at month t, assessed in 1981–2010.
- **Forecast skill:** RPSS of each model over the same model without the index (the hypothesis test) and over the standard climatology N (25% in each quartile), in 2011–2025.
- **Physical interpretation:** a reading of the evidence, with no causal effect estimated.

## How each ocean signal reaches the rain

- **NINO3.4 (equatorial Pacific).** A warm Pacific (El Niño) shifts the Walker circulation and brings sinking air over northern Northeast Brazil, which suppresses rain; La Niña does the opposite. Expected sign: negative.
- **TSA (tropical South Atlantic, 0–20°S, 30°W–10°E).** A warm South Atlantic draws the Intertropical Convergence Zone towards the region and adds moisture. Expected sign: positive.
- **AMM (Atlantic Meridional Mode).** A positive phase (warmer North Atlantic) holds the convergence zone farther north. Expected sign: negative.

## Main results

Numbers from the published full run (tables in `results/full/tables`; release check in `release_check_full.md`):

- **Association (1981–2010):** detected in 11 of the 27 combinations of target, case and index (q < 0.05), with |r| from 0.19 to 0.39. NINO3.4 had the expected negative sign in every target; TSA the expected positive sign; AMM passed only in the INEB dry season.
- **Forecast (2011–2025):** 8 of the 81 gain hypotheses (27 combinations × 3 models) were supported (p < 0.05), all in the north (NNEB); 1 was inconclusive because of trend sensitivity; 72 detected no gain.
  - NINO3.4 four months ahead, NNEB dry season, all three models: RPSS over the control of 9.5% (Ridge), 7.1% (Random Forest) and 9.0% (neural network), CI95 above zero in all three, p = 0.002, q = 0.052. Each standard deviation of NINO3.4 raises the Ridge probability of a very dry month by 11.6 percentage points.
  - TSA two months ahead, NNEB rainy season, all three models: RPSS of 2.9% to 4.3%, p from 0.025 to 0.039, CI95 including zero.
  - NINO3.4 four months ahead, NNEB hydrological year: Ridge (3.3%) and neural network (3.4%).
- **TSA and the eastern coast (ENEB):** the strongest training correlation on this coast (r = 0.38, TSA eight months ahead, rainy season) gave no gain in the test (RPSS from −2.2% to −4.9%). In the test period the correlation peaked one to four months ahead (0.36 to 0.41) and fell to 0.18 at eight months. The diagnostics are in `article/tsa_eneb.py`.
- **Models:** two of the 81 pairwise model comparisons had q < 0.05, both favouring Ridge in combinations without gain. Ridge had the lowest false-positive rate under the null (4.1%; neural network 5.7%; Random Forest 8.0%).
- **Reading:** a lagged association did not always imply monthly forecast skill with single indices. Absence of confirmation is not absence of effect.

## Periods

| use | years |
|---|---|
| rainfall data (monthly CHIRPS v2.0) | 1981–2025 (45 years) |
| reference: quartiles, classes, climatology N, lags and final fit | Jan 1981–Dec 2010 |
| cross-validation (description of skill within the reference) | 1981–2010, 3 years left out per round |
| test | Jan 2011–Dec 2025 |

Each role is a calendar window common to the three targets, and only hydrological years with all 12 months inside it are used. NNEB (January to December) therefore has 30 training years and 15 test years; INEB (November to October) and ENEB (March to February) have 29 and 14.

## Declared scope and limits

- The test period was examined during the development of the study. Configuration choices were fixed with 1981–2010, but the evaluation is not an entirely unseen test.
- The p-value of the hypothesis comes from circular shifts of the index in 1-month steps: all 517 shifts from 24 months to the series length minus 24. The smallest possible p-value is 1/518; with Benjamini–Hochberg over 27 combinations, the smallest possible q for a single combination at the floor is 27/518 ≈ 0.052.
- The shift test was checked only with Ridge, only for whole targets and in one scenario containing the index trend. Under the stated null hypothesis, a shared trend counts as information from the index; rejections in that scenario measure the sensitivity of the test to the trend, not type I error. The check does not extend to the other models or to the maps.
- Inference is conditional on the fixed configuration and on L*; confidence intervals are marginal, not simultaneous.
- Pixel maps are exploratory: significance is controlled by the false discovery rate and read together with magnitude.

## Contents

| file | what it is |
|---|---|
| `climate.ipynb` | the study notebook, executed and with all outputs (tables, figures and text): methodological cover, Acquisition, Sections 1 to 10 and Closing |
| `run_all.bat`, `run_all.py` | full pipeline: GPU check, kernel, pilot, pilot check, full study, release check and article scripts |
| `run_climate.py` | terminal runner for the notebook, with the expected completion of each section every hour; at the end of the full run, it writes the outputs into `climate.ipynb` |
| `check_release.py`, `release_check_full.md` | release check (see below) and its report for this run |
| `requirements.txt` | direct dependencies, with pinned versions |
| `requirements-lock-windows.txt` | full environment of the reference run on Windows |
| `results/full/` | `tables/` (T01–T72), `figures/` (F01–F35), `forecasts/` (stored forecasts, one file per model, target, case, index and variant), `pixels/`, `models/` and `records/` (logs, configuration, run signature `signature.json` and SHA-256 manifest `manifest.json`) |
| `data/record.json` | URL, access date, size and SHA-256 of each data file used |
| `article/` | scripts that read the results and produce the extra numbers and figures of the article (`article/README.md`) |
| `LICENSE`, `LICENSE-RESULTS.md`, `CITATION.cff` | licences and citation |

In the forecast files, `assigned` is the model with the index at the assigned lag L*, `control` is the same model without the index, and `L1` is the model with the index at lag 1 (diagnostic). Sample files hold the observed test classes (`cl`) and hydrological years (`h`).

Each random seed is derived from a fixed task label (function `legacy_label` in the notebook), kept from the first version of the code so that the reported numbers are reproduced exactly.

## Environment

Reference run: Windows 11, Python 3.13.15, PyTorch 2.14.1 with CUDA 12.6 on an NVIDIA Quadro T1000 GPU; 12 cores, 10 used. The pilot was also run on Linux (Python 3.13.18, CPU only).

The commands below are for PowerShell, inside the repository folder. They call the environment's Python directly, without `Activate.ps1`. On Linux or macOS, replace `.\.venv\Scripts\python.exe` with `.venv/bin/python`.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install torch==2.14.1 --index-url https://download.pytorch.org/whl/cu126
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m ipykernel install --user --name warming --display-name "Python (warming)"
```

To reproduce the reference environment exactly on Windows, use `requirements-lock-windows.txt` instead of the two installation lines for PyTorch and `requirements.txt`.

## Running

The whole pipeline runs with one command, which stops at the first step with an error:

```powershell
.\run_all.bat                 # GPU check, kernel, pilot, full study, release check, article scripts
.\run_all.bat --skip-pilot    # the same, without the pilot
```

To run only the notebook:

```powershell
.\.venv\Scripts\python.exe run_climate.py --mode pilot   # quick check, results/pilot
.\.venv\Scripts\python.exe run_climate.py                # full study, results/full
```

- **Data:** on the first run, the notebook downloads the data from the original sources (CHIRPS, NOAA PSL and IBGE) into `data/` and records each file. Internet access is needed for this step. If `data/record.json` lists a file that is missing from `data/`, the run stops; delete that entry to download the file again.
- **Progress:** the terminal shows the expected completion of each section every hour.
- **Resuming:** Ctrl+C interrupts, and the same command resumes where it stopped. Stored files are reused only if data values, code, configuration, library versions and execution environment are the same.
- **GPU:** the neural networks and the Random Forest run on a CUDA GPU; without one, the run stops before starting. Ridge, correlations and tests run on the CPU at low priority, leaving 2 cores free.
- **Time:** the full study took about 13 h on the reference machine (pixel analysis 8 h 26 min; model comparison and validity checks 3 h 41 min; table T71).

## Randomness

- **Seeds:** the root seed is 42. Each task uses a seed derived from the root and the task name (SHA-256).
- **PyTorch:** strict deterministic mode (`torch.use_deterministic_algorithms(True)`, `CUBLAS_WORKSPACE_CONFIG=:4096:8`). The depth-1 Random Forest was re-implemented in PyTorch with the scikit-learn rule; with the same bootstrap draws, the probabilities differ by at most 7e-16.
- **Limit:** identical seeds do not guarantee identical numbers across platforms or library versions. On the same machine and with the same versions, the numbers repeat.

## Provenance

- **Data:** each downloaded file has its URL, access date and SHA-256 in `data/record.json`. The run signature uses a SHA-256 of the values read.
- **Results:** every file in `results/full/` is in the SHA-256 manifest (`results/full/records/manifest.json`), together with the configuration, the environment and the numbering of tables and figures. The code hash of the run is in `results/full/records/signature.json`.

## Release check

```powershell
.\.venv\Scripts\python.exe check_release.py
```

The script checks nine points and writes the report to `release_check_full.md`: the notebook ran without errors and in order; the notebook code matches the source and the signature; the SHA-256 manifest matches the files; the RPSS recomputed from the stored forecasts equals the hypothesis table; the verdict follows the declared rule; every figure exists in PNG and PDF and meets the International Journal of Climatology standard; the outputs contain no machine paths; the temporal cuts are respected; and no model with the index is identical to its control.

## Citation and licence

Cite the archived release: Vilar, T. C., Veleda, D. and Silva, T. L. V. (2026) *warming: ocean indices (NINO3.4, TSA and AMM) and monthly rainfall quartile forecasts in Northeast Brazil*, version 1.0.0. Zenodo. <https://doi.org/10.5281/zenodo.25462270> (see also `CITATION.cff`). The code is under the MIT licence, and the results under CC BY 4.0 (`LICENSE-RESULTS.md`).
