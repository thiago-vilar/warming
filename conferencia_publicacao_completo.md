# Release check — mode completo

- Signature: `31187acb48a30e1a`; code `107cc817621a2f28`; data `f636abc3aa900ce9`
- Environment: Python 3.13.15, PyTorch 2.14.1+cu126, Windows AMD64, threads {'pytorch (intra-op)': 10, 'pytorch (inter-op)': 6, 'BLAS e OpenMP': 'openblas 10; openmp 1; openmp 10; openmp 12', 'processos paralelos (joblib)': 10}

| status | check | detail |
|---|---|---|
| ok | notebook executed from start to end, without errors | 25 code cells; 0 errors |
| ok | code of source, executed notebook and signature | 107cc817621a2f28 |
| ok | SHA-256 manifest matches the files | 812 files; 0 differing; 0 outside the manifest |
| ok | RPSS recomputed from forecasts = hypothesis table | 81 combinations; largest difference 5.3e-14 p.p. |
| ok | verdict follows the declared rule | não detectada: 72, sustentada: 8, inconclusiva (sensível à tendência): 1 |
| ok | inventory figures in PNG and PDF | 35 figures; 0 missing files |
| ok | figures meet the IJoC standard (width, height, panels, no warning) | 35 of 35 within the standard |
| ok | outputs without absolute machine paths | 0 occurrences |
| ok | temporal cuts common to the three targets | final training until 12/2010; test from 01/2011 (3 targets); cross-validation only within training |
| ok | every model with the index differs from its control | 81 combinations; identical to the control: none |

Result: passed.
