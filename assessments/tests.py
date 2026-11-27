import csv
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse

from ml.predictor import predict_assessment
from ml.training import train_model

from .forms import AssessmentForm, WhatIfForm
from .models import Assessment


VALID_FORM_DATA = {
    "age": 34,
    "gender": "female",
    "height_cm": "165",
    "weight_kg": "62",
    "country_code": "USA",
    "occupation": "",
    "diet_type": "vegetarian",
    "fruit_frequency": "daily",
    "vegetable_frequency": "daily",
    "processed_food_frequency": "sometimes",
    "fast_food_frequency": "rarely",
    "sugary_food_frequency": "sometimes",
    "water_liters": "2",
    "overall_diet": "balanced",
    "sleep_hours": "7.5",
    "sleep_quality": "good",
    "sleep_schedule": "regular",
    "sleep_disturbances": "",
    "activity_level": "moderate",
    "exercise_minutes": "30",
    "smoking_status": "never",
    "alcohol_use": "occasional",
    "sedentary": "",
    "medical_conditions": [],
    "family_history": "",
}


class AssessmentFormTests(TestCase):
    def test_form_accepts_valid_assessment_and_calculates_bmi(self):
        form = AssessmentForm(data=VALID_FORM_DATA)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.save(commit=False).bmi, 22.8)

    def test_form_rejects_out_of_range_age_and_implausible_bmi(self):
        invalid_age = dict(VALID_FORM_DATA, age=17)
        self.assertFalse(AssessmentForm(data=invalid_age).is_valid())

        invalid_bmi = dict(VALID_FORM_DATA, height_cm="100", weight_kg="300")
        self.assertFalse(AssessmentForm(data=invalid_bmi).is_valid())

    def test_what_if_form_validates_sleep_food_and_exercise_inputs(self):
        form = WhatIfForm(
            data={
                "sleep_hours": "8.5",
                "diet_type": "vegan",
                "overall_diet": "plant_forward",
                "fruit_frequency": "daily",
                "vegetable_frequency": "often",
                "exercise_minutes": "45",
                "activity_level": "high",
            }
        )
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["sleep_hours"], 8.5)

        invalid_form = WhatIfForm(
            data={
                "sleep_hours": "25",
                "diet_type": "invalid",
                "overall_diet": "balanced",
                "fruit_frequency": "daily",
                "vegetable_frequency": "often",
                "exercise_minutes": "45",
                "activity_level": "high",
            }
        )
        self.assertFalse(invalid_form.is_valid())


class AssessmentFlowTests(TestCase):
    def test_primary_pages_render(self):
        for route in ("home", "about", "assessment", "history"):
            with self.subTest(route=route):
                self.assertEqual(self.client.get(reverse(route)).status_code, 200)

    def test_assessment_is_saved_and_results_are_private_to_session(self):
        response = self.client.post(reverse("assessment"), VALID_FORM_DATA)
        self.assertEqual(response.status_code, 302)
        assessment = Assessment.objects.get()
        self.assertEqual(assessment.estimate_mode, "demo")
        self.assertTrue(assessment.survival_probabilities)
        self.assertEqual(
            self.client.get(reverse("results", args=[assessment.pk])).status_code,
            200,
        )

        other_client = self.client_class()
        self.assertEqual(
            other_client.get(reverse("results", args=[assessment.pk])).status_code,
            404,
        )

    def test_history_shows_only_current_session_assessments(self):
        self.client.post(reverse("assessment"), VALID_FORM_DATA)
        self.assertContains(self.client.get(reverse("history")), "Assessment")
        other_client = self.client_class()
        self.assertContains(other_client.get(reverse("history")), "No assessments yet")

    def test_analysis_comparison_renders_for_a_valid_scenario(self):
        self.client.post(reverse("assessment"), VALID_FORM_DATA)
        response = self.client.post(
            reverse("analysis"),
            {
                "sleep_hours": "8.5",
                "diet_type": "vegan",
                "overall_diet": "plant_forward",
                "fruit_frequency": "daily",
                "vegetable_frequency": "often",
                "exercise_minutes": "45",
                "activity_level": "high",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Compare What If?")
        self.assertContains(response, "Difference between model outputs")
        self.assertEqual(response.context["form"].cleaned_data["sleep_hours"], 8.5)


class PredictorTests(TestCase):
    def test_demo_estimate_is_labeled_and_has_survival_horizons(self):
        assessment = Assessment(**VALID_FORM_DATA, session_key="test")
        estimate = predict_assessment(assessment)
        self.assertEqual(estimate["mode"], "demo")
        self.assertGreater(estimate["remaining_years"], 0)
        self.assertTrue(estimate["survival"])
        self.assertIn("synthetic", estimate["data_note"])

    def test_hmd_training_pipeline_saves_models_and_integrates(self):
        with tempfile.TemporaryDirectory() as directory:
            csv_path = Path(directory) / "life_tables.csv"
            model_path = Path(directory) / "hmd_lifetables.joblib"
            with csv_path.open("w", newline="", encoding="utf-8") as file:
                writer = csv.DictWriter(
                    file,
                    fieldnames=["country_code", "sex", "year", "age", "qx", "ex"],
                )
                writer.writeheader()
                for country in ("USA", "CAN"):
                    for sex in ("female", "male"):
                        for age in range(18, 24):
                            writer.writerow(
                                {
                                    "country_code": country,
                                    "sex": sex,
                                    "year": 2019,
                                    "age": age,
                                    "qx": (age + (sex == "male")) / 100000,
                                    "ex": 85 - age - (sex == "male"),
                                }
                            )

            metadata = train_model(csv_path, model_path)
            self.assertTrue(model_path.is_file())
            self.assertTrue((model_path.parent / "model_evaluation.png").is_file())
            self.assertEqual(set(metadata["metrics"]), {"qx", "ex"})
            with patch("ml.predictor.MODEL_PATH", model_path):
                profile_data = dict(VALID_FORM_DATA, age=20)
                profile = Assessment(**profile_data, session_key="test")
                estimate = predict_assessment(profile)
                changed_profile_data = dict(
                    profile_data,
                    sleep_hours="12",
                    diet_type="vegan",
                    overall_diet="plant_forward",
                    fruit_frequency="rarely",
                    vegetable_frequency="rarely",
                    exercise_minutes=120,
                )
                changed_profile = Assessment(
                    **changed_profile_data,
                    session_key="test",
                )
                changed_estimate = predict_assessment(changed_profile)
            self.assertEqual(estimate["mode"], "population")
            self.assertTrue(estimate["survival"])
            self.assertEqual(
                estimate["remaining_years"],
                changed_estimate["remaining_years"],
            )
