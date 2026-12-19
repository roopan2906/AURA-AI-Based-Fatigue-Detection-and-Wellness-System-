# Fatigue indicator and model documentation

## Deployed implementation

The service health response intentionally reports `model: transparent_heuristic_baseline` and `trained_model_loaded: false`. There is no LightGBM model file, labeled training set, or model evaluation result in this repository. In particular, no accuracy or confidence value is claimed.

The scorer combines four hand-authored, bounded feature contributions: eye closure (EAR below the locally calibrated threshold plus closure duration), blink-rate deviation, mouth opening plus sustained-yawn frequency, and absolute 2D head-position proxy. The weights sum to 1. Output is a 0–100 indicator with descriptive tiers. Weights, thresholds and levels are not empirically calibrated; output is not a probability, diagnosis, validated alertness estimate, or evidence of safe driving. A model confidence is therefore always null.

No-face/invalid-EAR conditions return `score: null`, `insufficient_data`, and a low quality label. The heuristic's displayed feature contributions explain the code's arithmetic, not medical causation.

## Optional training function

`backend/app/models/model_training.py` expects a user-provided CSV with one row per labeled feature sample and a target column. Optional `subject_column` uses GroupShuffleSplit so a person's rows do not cross train/test partitions. Otherwise a stratified random split is used. The function fits LightGBM, saves a Joblib model, and writes accuracy, weighted precision/recall/F1, confusion matrix, sample counts and feature names to a `.metrics.json` file. It does not automatically tune hyperparameters, establish clinical validity, compute ROC-AUC, check label validity, or guarantee the data are appropriate. Review class balance, data provenance and subject distribution before using it.

Example (after installing `backend/requirements-training.txt` and preparing your licensed dataset):

```python
from app.models.model_training import train_lightgbm
results = train_lightgbm(
    csv_path="dataset/processed/my_labeled_features.csv",
    target_column="label",
    subject_column="subject_id",  # omit only if no subject-level split is possible
    output_path="trained_models/my_experiment.joblib",
)
print(results)
```

This example is an instruction, not an executed experiment. No dataset is supplied, so there are no actual training or evaluation results to report. Train/test subject split, label definitions, dataset license, class-specific metrics, threshold selection, robustness and calibration require researcher review. Do not replace the default baseline silently with an unevaluated model.

## MediaPipe feature flow

The browser loads Face Landmarker and computes normalized landmark ratios on-device. Calibration estimates a personal EAR baseline and an EAR threshold. Blink events are timestamp-gated, and possible yawns require sustained opening. The current camera position proxy is not a 3D pose solution. Optional Python OpenCV solvePnP utility is not connected to the browser pipeline.
