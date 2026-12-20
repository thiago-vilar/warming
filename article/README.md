# Article scripts

The scripts in this folder read the published results (`results/full/`) and the data downloaded by the notebook (`data/`), and write their outputs to `article/outputs/full/`. None of them refits a model or repeats a test of the notebook; they compute descriptive quantities used in the article and draw figures that are not part of the notebook.

| script | what it writes | used in the article |
|---|---|---|
| `rpss_climatology.py` | `rpss_climatology.csv`: RPSS of each model over climatology N, with 95% CI from circular 3-year block resampling (2000 replicates), and the RPSS of the no-index control over N | Table 3 and Table S6 |
| `tsa_eneb.py` | `tsa_eneb_profile.csv`, `tsa_eneb_running.csv`, `tsa_eneb_annual.csv`, `tsa_eneb_partial.csv` and `figures/fig6_tsa_eneb` | Section 3.7, Section 4.3, Figure 6 and Table S12 |
| `figure_targets_cycle.py` | `figures/fig2_targets_cycle` (map of the targets and annual cycle) | Figure 1 |
| `link_stability.py` | `link_stability.csv` (correlation at L* in training and test for the 27 combinations) and `figures/fig_summary` (auxiliary chart, not used in the article) | Section 3.6, Section 4.1, Table 4 and Table S14 |
| `index_relations.py` | `indices_correlation.csv`, `indices_lag_nino_amm.csv`, `indices_monthly_sd.csv`, `indices_periods.csv` | Sections 4.1 and 4.4 |
| `graphical_abstract.py` | `figures/graphical_abstract.png` | graphical abstract, below the abstract |

Run from the repository folder, after the full run of the notebook (so that `data/indices/` and `data/ibge/` exist):

```powershell
.\.venv\Scripts\python.exe article\rpss_climatology.py
.\.venv\Scripts\python.exe article\tsa_eneb.py
.\.venv\Scripts\python.exe article\graphical_abstract.py
.\.venv\Scripts\python.exe article\link_stability.py
.\.venv\Scripts\python.exe article\figure_targets_cycle.py
.\.venv\Scripts\python.exe article\index_relations.py
```

All other numbers in the article come directly from the tables in `results/full/tables/`:

| article item | notebook table |
|---|---|
| Table 1 (targets, calendars, periods) | T02, T05 |
| Table 2 and Table S2 (lagged association) | T11 |
| Field test (Section 3.2, Table S3) | T14 |
| Predominant index (Section 3.2) | T16 |
| Gain hypotheses and verdicts (Section 3.3, Tables 3 and S5) | T57 |
| Effect of +1 SD and permutation importance (Section 3.4, Table S11) | T60 |
| Reliability (Section 3.4, Table S10) | T61 |
| Null false positives and block sensitivity (Section 3.5, Table S8) | T62, T64 |
| Trend check (Sections 2.7, 4.3 and 4.6, Table S7) | T63 |
| Pairwise model comparison (Section 3.5, Table S9) | T55 |
| Cross-validation (Section 3.5, Table S4) | T19 |
| Pixel skill (Section 3.5, Table S13) | T65, T67 |

## Limits of these diagnostics

- The running-window correlations in `tsa_eneb.py` are descriptive. With 15-year windows, correlations fluctuate by chance even when the true relationship is stable, so the windows show how the link evolved in this record without testing a change.
- The TSA–ENEB profiles in the test period use 70 rainy-season months (14 years); they are not part of the hypothesis test, which remains that of the notebook.
