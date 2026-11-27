import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib import pyplot as plt
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


FEATURES = ["age", "age_squared", "year", "sex", "country_code"]
NUMERIC_FEATURES = ["age", "age_squared", "year"]
CATEGORICAL_FEATURES = ["sex", "country_code"]
ALIASES = {
    "country": "country_code",
    "country code": "country_code",
    "countrycode": "country_code",
    "gender": "sex",
    "year": "year",
    "age": "age",
    "qx": "qx",
    "q(x)": "qx",
    "ex": "ex",
    "e(x)": "ex",
}


def load_life_table_csv(path):
    frame = pd.read_csv(path)
    normalized = {column: ALIASES.get(str(column).strip().lower(), str(column).strip().lower()) for column in frame.columns}
    frame = frame.rename(columns=normalized)
    required = {"country_code", "sex", "year", "age", "qx", "ex"}
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(
            "Input CSV is missing required columns: {}.".format(
                ", ".join(sorted(missing))
            )
        )
    frame = frame[list(required)].copy()
    frame["country_code"] = frame["country_code"].astype(str).str.strip().str.upper()
    frame["sex"] = frame["sex"].astype(str).str.strip().str.lower()
    frame["sex"] = frame["sex"].replace(
        {"f": "female", "m": "male", "women": "female", "men": "male"}
    )
    frame["year"] = pd.to_numeric(frame["year"], errors="coerce")
    frame["age"] = (
        frame["age"].astype(str).str.extract(r"(\d+)")[0].pipe(pd.to_numeric, errors="coerce")
    )
    for target in ("qx", "ex"):
        frame[target] = pd.to_numeric(frame[target], errors="coerce")
    frame = frame.replace([np.inf, -np.inf], np.nan)
    frame = frame.dropna(subset=["country_code", "sex", "year", "age", "qx", "ex"])
    frame = frame[
        frame["sex"].isin(["female", "male"])
        & frame["age"].between(0, 110)
        & frame["qx"].between(0, 1)
        & frame["ex"].ge(0)
    ].copy()
    if frame.empty:
        raise ValueError("No valid HMD life-table rows remain after cleaning.")
    frame["age"] = frame["age"].astype(int)
    frame["year"] = frame["year"].astype(int)
    frame["age_squared"] = frame["age"] ** 2
    return frame


def _make_pipeline(estimator):
    numeric = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="median")),
            ("scale", StandardScaler()),
        ]
    )
    categorical = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encode", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )
    prepare = ColumnTransformer(
        [
            ("numeric", numeric, NUMERIC_FEATURES),
            ("categorical", categorical, CATEGORICAL_FEATURES),
        ]
    )
    return Pipeline([("prepare", prepare), ("regressor", estimator)])


def _candidates():
    return {
        "random_forest": RandomForestRegressor(
            n_estimators=100,
            min_samples_leaf=3,
            max_features=0.8,
            random_state=42,
            n_jobs=-1,
        ),
        "gradient_boosting": GradientBoostingRegressor(
            n_estimators=100,
            max_depth=2,
            learning_rate=0.05,
            random_state=42,
        ),
    }


def train_model(input_path, output_path):
    frame = load_life_table_csv(input_path)
    groups = frame["country_code"] + ":" + frame["sex"] + ":" + frame["year"].astype(str)
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
    train_indices, test_indices = next(
        splitter.split(frame[FEATURES], frame["qx"], groups=groups)
    )
    train = frame.iloc[train_indices]
    test = frame.iloc[test_indices]
    if train["country_code"].nunique() < 1 or test.empty:
        raise ValueError("Dataset is too small to create a grouped train/test split.")

    results = {}
    fitted = {}
    for target in ("qx", "ex"):
        results[target] = {}
        for name, estimator in _candidates().items():
            pipeline = _make_pipeline(estimator)
            pipeline.fit(train[FEATURES], train[target])
            predictions = pipeline.predict(test[FEATURES])
            results[target][name] = {
                "mae": float(mean_absolute_error(test[target], predictions)),
                "rmse": float(np.sqrt(mean_squared_error(test[target], predictions))),
                "r2": float(r2_score(test[target], predictions)),
            }
            fitted[(target, name)] = pipeline
    selected_qx = min(results["qx"], key=lambda name: results["qx"][name]["mae"])
    selected_ex = min(results["ex"], key=lambda name: results["ex"][name]["mae"])
    qx_model = _make_pipeline(_candidates()[selected_qx])
    ex_model = _make_pipeline(_candidates()[selected_ex])
    qx_model.fit(frame[FEATURES], frame["qx"])
    ex_model.fit(frame[FEATURES], frame["ex"])

    importance_sample = test.sample(min(5000, len(test)), random_state=42)
    from sklearn.inspection import permutation_importance

    importance_result = permutation_importance(
        fitted[("qx", selected_qx)],
        importance_sample[FEATURES],
        importance_sample["qx"],
        n_repeats=3,
        random_state=42,
        n_jobs=-1,
    )
    importance = sorted(
        [
            {"feature": feature, "importance": float(score)}
            for feature, score in zip(FEATURES, importance_result.importances_mean)
        ],
        key=lambda item: item["importance"],
        reverse=True,
    )

    latest = (
        frame.groupby(["country_code", "sex"])["year"]
        .max()
        .reset_index()
    )
    latest_years = {
        "{}:{}".format(row.country_code, row.sex): int(row.year)
        for row in latest.itertuples(index=False)
    }
    metadata = {
        "source": "Human Mortality Database period life tables",
        "license": "Creative Commons Attribution 4.0 International (CC BY 4.0)",
        "citation": (
            "HMD. Human Mortality Database. Max Planck Institute for Demographic "
            "Research, University of California, Berkeley, and French Institute for "
            "Demographic Studies. Available at https://www.mortality.org."
        ),
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "rows_after_cleaning": int(len(frame)),
        "countries": sorted(frame["country_code"].unique().tolist()),
        "latest_years": latest_years,
        "selected_qx_model": selected_qx,
        "selected_ex_model": selected_ex,
        "metrics": results,
        "feature_importance": importance,
        "features": FEATURES,
    }
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {
            "mortality_model": qx_model,
            "remaining_model": ex_model,
            "metadata": metadata,
        },
        output_path,
    )
    _write_evaluation_report(results, importance, output_path.parent)
    return metadata


def _write_evaluation_report(results, importance, output_dir):
    output_dir.mkdir(parents=True, exist_ok=True)
    model_names = sorted(results["qx"])
    metrics = pd.DataFrame(
        {
            "Model": model_names,
            "MAE (annual death probability)": [
                results["qx"][name]["mae"] for name in model_names
            ],
            "MAE (remaining years)": [
                results["ex"][name]["mae"] for name in model_names
            ],
        }
    ).melt(id_vars="Model", var_name="Evaluation target", value_name="MAE")
    sns.set_theme(style="whitegrid")
    figure, axes = plt.subplots(1, 2, figsize=(12, 4))
    sns.barplot(data=metrics, x="Model", y="MAE", hue="Evaluation target", ax=axes[0])
    axes[0].set_title("Held-out grouped test-set MAE")
    feature_frame = pd.DataFrame(importance[:5])
    sns.barplot(
        data=feature_frame,
        x="importance",
        y="feature",
        color="#7c2342",
        ax=axes[1],
    )
    axes[1].set_title("Permutation importance (qx model)")
    axes[1].set_xlabel("Change in test-set MAE")
    figure.tight_layout()
    figure.savefig(output_dir / "model_evaluation.png", dpi=150)
    plt.close(figure)
