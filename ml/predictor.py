from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = BASE_DIR / "ml" / "models" / "hmd_lifetables.joblib"
NUMERIC_FEATURES = [
    "age",
    "bmi",
    "sleep_hours",
    "exercise_minutes",
    "water_liters",
    "medical_count",
]
CATEGORICAL_FEATURES = [
    "sex",
    "country_code",
    "diet_type",
    "fruit_frequency",
    "vegetable_frequency",
    "processed_food_frequency",
    "fast_food_frequency",
    "sugary_food_frequency",
    "overall_diet",
    "smoking_status",
    "activity_level",
    "sleep_quality",
    "sleep_schedule",
    "sleep_disturbances",
    "alcohol_use",
    "sedentary",
]
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES + ["family_history"]
HORIZONS = [5, 10, 20, 30, 40]


def _preprocessor():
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
    return ColumnTransformer(
        [
            ("numeric", numeric, NUMERIC_FEATURES),
            ("categorical", categorical, CATEGORICAL_FEATURES + ["family_history"]),
        ]
    )


def _demo_frame(rng, count):
    ages = rng.integers(18, 101, count)
    bmi = rng.uniform(17, 38, count)
    sleep = rng.uniform(4.0, 11.0, count)
    exercise = rng.integers(0, 181, count)
    water = rng.uniform(0, 5, count)
    medical_count = rng.integers(0, 5, count)
    sex = rng.choice(["female", "male"], count)
    diet_type = rng.choice(["vegetarian", "non_vegetarian", "vegan", "other"], count)
    fruit = rng.choice(["rarely", "sometimes", "often", "daily"], count)
    vegetables = rng.choice(["rarely", "sometimes", "often", "daily"], count)
    processed_food = rng.choice(["rarely", "sometimes", "often", "daily"], count)
    fast_food = rng.choice(["rarely", "sometimes", "often", "daily"], count)
    sugary_food = rng.choice(["rarely", "sometimes", "often", "daily"], count)
    overall_diet = rng.choice(["balanced", "plant_forward", "mixed", "other"], count)
    smoking = rng.choice(["never", "former", "current"], count)
    activity = rng.choice(["low", "moderate", "high"], count)
    sleep_quality = rng.choice(["poor", "fair", "good", "very_good"], count)
    sleep_schedule = rng.choice(["regular", "irregular"], count)
    sleep_disturbances = rng.choice([False, True], count)
    alcohol = rng.choice(["none", "occasional", "regular"], count)
    sedentary = rng.choice([False, True], count)
    countries = rng.choice(["USA", "GBR_NP", "CAN", "JPN", "AUS"], count)
    family_history = rng.integers(0, 2, count)
    synthetic_remaining = (
        83
        - ages
        + np.where(sex == "female", 1.5, 0)
        - np.where(smoking == "current", 4.0, np.where(smoking == "former", 1.0, 0))
        - np.abs(bmi - 22) * 0.22
        - np.abs(sleep - 8) * 0.28
        + np.minimum(exercise, 150) * 0.012
        + np.where(
            diet_type == "vegetarian",
            0.3,
            np.where(diet_type == "vegan", 0.2, 0),
        )
        + np.where(activity == "high", 1.0, np.where(activity == "moderate", 0.4, -0.5))
        + np.where(sleep_quality == "very_good", 0.7, np.where(sleep_quality == "poor", -0.7, 0))
        + np.where(sleep_schedule == "regular", 0.4, -0.4)
        - sleep_disturbances * 0.5
        - np.where(alcohol == "regular", 0.8, 0)
        + np.where(fruit == "daily", 0.4, 0)
        + np.where(vegetables == "daily", 0.4, 0)
        - np.where(processed_food == "daily", 0.5, 0)
        - np.where(fast_food == "daily", 0.5, 0)
        - np.where(sugary_food == "daily", 0.4, 0)
        + np.where(overall_diet == "balanced", 0.4, 0)
        - sedentary * 0.4
        + np.minimum(water, 3) * 0.05
        - medical_count * 0.65
        - family_history * 0.6
        + rng.normal(0, 2.5, count)
    )
    frame = pd.DataFrame(
        {
            "age": ages,
            "bmi": bmi,
            "sleep_hours": sleep,
            "exercise_minutes": exercise,
            "water_liters": water,
            "medical_count": medical_count,
            "sex": sex,
            "country_code": countries,
            "diet_type": diet_type,
            "fruit_frequency": fruit,
            "vegetable_frequency": vegetables,
            "processed_food_frequency": processed_food,
            "fast_food_frequency": fast_food,
            "sugary_food_frequency": sugary_food,
            "overall_diet": overall_diet,
            "smoking_status": smoking,
            "activity_level": activity,
            "sleep_quality": sleep_quality,
            "sleep_schedule": sleep_schedule,
            "sleep_disturbances": sleep_disturbances.astype(int).astype(str),
            "alcohol_use": alcohol,
            "sedentary": sedentary.astype(int).astype(str),
            "family_history": family_history.astype(str),
        }
    )
    return frame, np.clip(synthetic_remaining, 0.5, 70)


@lru_cache(maxsize=1)
def _demo_model():
    rng = np.random.default_rng(42)
    frame, target = _demo_frame(rng, 6000)
    model = Pipeline(
        [
            ("prepare", _preprocessor()),
            (
                "regressor",
                RandomForestRegressor(
                    n_estimators=80,
                    min_samples_leaf=5,
                    random_state=42,
                    n_jobs=-1,
                ),
            ),
        ]
    )
    model.fit(frame[FEATURES], target)
    return model


def _profile_frame(profile, sex=None):
    actual_sex = sex or profile.gender
    data = {
        "age": profile.age,
        "bmi": profile.bmi,
        "sleep_hours": float(profile.sleep_hours),
        "exercise_minutes": profile.exercise_minutes,
        "water_liters": float(profile.water_liters),
        "medical_count": len(profile.medical_conditions),
        "sex": actual_sex,
        "country_code": profile.country_code,
        "diet_type": profile.diet_type,
        "fruit_frequency": profile.fruit_frequency,
        "vegetable_frequency": profile.vegetable_frequency,
        "processed_food_frequency": profile.processed_food_frequency,
        "fast_food_frequency": profile.fast_food_frequency,
        "sugary_food_frequency": profile.sugary_food_frequency,
        "overall_diet": profile.overall_diet,
        "smoking_status": profile.smoking_status,
        "activity_level": profile.activity_level,
        "sleep_quality": profile.sleep_quality,
        "sleep_schedule": profile.sleep_schedule,
        "sleep_disturbances": str(int(bool(profile.sleep_disturbances))),
        "alcohol_use": profile.alcohol_use,
        "sedentary": str(int(bool(profile.sedentary))),
        "family_history": str(int(bool(profile.family_history))),
    }
    return pd.DataFrame([data], columns=FEATURES)


def _demo_estimate(profile):
    model = _demo_model()
    remaining = float(model.predict(_profile_frame(profile))[0])
    horizons = [horizon for horizon in HORIZONS if horizon <= max(5, remaining * 2)]
    survival = [
        {
            "years": horizon,
            "probability": round(float(np.exp(-horizon / max(remaining, 0.5))), 3),
        }
        for horizon in horizons
    ]
    return {
        "mode": "demo",
        "remaining_years": round(remaining, 1),
        "survival": survival,
        "supported_features": [
            "Synthetic model input: age, BMI, country, all lifestyle sections, and medical-condition counts"
        ],
        "feature_importance": [],
        "data_note": (
            "Demonstration only: this estimate comes from an illustrative model trained "
            "on generated synthetic data, not observed human outcomes."
        ),
    }


def _model_bundle():
    if not MODEL_PATH.is_file():
        return None
    return joblib.load(MODEL_PATH)


def _real_estimate(profile, bundle):
    metadata = bundle["metadata"]
    if profile.country_code not in metadata["countries"]:
        raise ValueError(
            "The trained mortality data does not contain this selected country."
        )
    sexes = ["female", "male"] if profile.gender == "unspecified" else [profile.gender]
    estimates = []
    sex_qx_predictions = []
    for sex in sexes:
        latest_year = metadata["latest_years"].get(
            "{}:{}".format(profile.country_code, sex)
        )
        if latest_year is None:
            raise ValueError("The trained mortality data does not contain this sex and country.")
        row = pd.DataFrame(
            [
                {
                    "age": profile.age,
                    "age_squared": profile.age ** 2,
                    "year": latest_year,
                    "sex": sex,
                    "country_code": profile.country_code,
                }
            ]
        )
        remaining = max(0.0, float(bundle["remaining_model"].predict(row)[0]))
        estimates.append(remaining)

        available_years = [
            horizon for horizon in HORIZONS if profile.age + horizon <= 109
        ]
        max_age = max(0, 109 - profile.age)
        ages = list(range(profile.age, profile.age + max_age))
        if ages:
            age_rows = pd.DataFrame(
                [
                    {
                        "age": age,
                        "age_squared": age ** 2,
                        "year": latest_year,
                        "sex": sex,
                        "country_code": profile.country_code,
                    }
                    for age in ages
                ]
            )
            qx = np.clip(bundle["mortality_model"].predict(age_rows), 0.0, 1.0)
        else:
            qx = np.array([])
        probabilities = {}
        for horizon in available_years:
            probabilities[horizon] = float(np.prod(1.0 - qx[:horizon]))
        sex_qx_predictions.append(probabilities)

    horizons = sorted(set.intersection(*(set(values) for values in sex_qx_predictions))) if sex_qx_predictions else []
    survival = []
    for horizon in horizons:
        probability = sum(values[horizon] for values in sex_qx_predictions) / len(
            sex_qx_predictions
        )
        survival.append({"years": horizon, "probability": round(probability, 3)})
    return {
        "mode": "population",
        "remaining_years": round(sum(estimates) / len(estimates), 1),
        "survival": survival,
        "supported_features": ["Current age", "Country/area", "Recorded sex category"],
        "feature_importance": metadata.get("feature_importance", []),
        "data_note": (
            "Population estimate based on historical period life tables. Lifestyle, "
            "nutrition, sleep, occupation, BMI, and personal medical history are not "
            "features in the trained mortality model."
        ),
    }


def predict_assessment(profile):
    bundle = _model_bundle()
    if bundle is None:
        return _demo_estimate(profile)
    return _real_estimate(profile, bundle)


def model_mode():
    return "population" if MODEL_PATH.is_file() else "demo"
