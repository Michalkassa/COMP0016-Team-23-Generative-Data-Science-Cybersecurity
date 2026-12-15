# Anomaly detection

Does TabPFN find malicious log activity better than standard detectors?

| Step | Output |
|---|---|
| 1. Load + label data | Clean dataset, splits (prefer time-based) |
| 2. Baselines | Logistic regression, random forest / XGBoost, Isolation Forest |
| 3. TabPFN | Same splits and features |
| 4. Freeze protocol | Metrics and thresholds fixed before test |
| 5. Evaluate | Recall at agreed false-alert rate, PR-AUC, uncertainty, compute cost |

Data: [DATACARD-wendover.md](data/DATACARD-wendover.md).

## Reproduce the Wendover pilot splits

From the repository root, run the following with Python 3.11 or later. Set
`input_dir` to the directory containing `access_log.csv`, `error_log.csv`
and `attack_labels.csv`. Choose a fresh output directory for each run.

```sh
input_dir="/path/to/wendover"
python3 D1-Models-Benchmark/prepare_wendover.py \
  --input-dir "$input_dir" --output-dir data/processed/wendover-pilot
python3 -m unittest discover -s D1-Models-Benchmark/tests -v
```

The output CSVs contain one row per visitor and occupied 10-minute window.
For modelling, use `request_count`, `unique_paths`, `count_403`, `count_404`
and `bytes_total`. Use `label` as the target. Keep `window_start` for daily
reporting and `ip_id` for visitor-level resampling. The error log supplies
coverage bounds only. Keep the generated CSVs in the ignored output directory.

| File | Windows | Positive windows |
|---|---:|---:|
| `train.csv` | 17,792 | 224 |
| `validation.csv` | 5,733 | 48 |
| `test.csv` | 5,782 | 82 |

These reference counts apply to the September–October 2026 export.
See the [data card](data/DATACARD-wendover.md#coverage-check-for-the-http-benchmark)
for timestamp boundaries, label rules and the pilot evaluation proposal.
