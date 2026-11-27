from django.db import models

from .countries import COUNTRIES


class Assessment(models.Model):
    GENDER_CHOICES = [
        ("female", "Female"),
        ("male", "Male"),
        ("unspecified", "Prefer not to say / not represented in source data"),
    ]
    FREQUENCY_CHOICES = [
        ("rarely", "Rarely or never"),
        ("sometimes", "Sometimes"),
        ("often", "Often"),
        ("daily", "Daily"),
    ]
    DIET_CHOICES = [
        ("balanced", "Balanced"),
        ("plant_forward", "Mostly plant-based"),
        ("mixed", "Mixed"),
        ("other", "Other / unsure"),
    ]
    FOOD_PREFERENCE_CHOICES = [
        ("vegetarian", "Vegetarian"),
        ("non_vegetarian", "Non-vegetarian"),
        ("vegan", "Vegan"),
        ("other", "Other / unsure"),
    ]
    SLEEP_QUALITY_CHOICES = [
        ("poor", "Poor"),
        ("fair", "Fair"),
        ("good", "Good"),
        ("very_good", "Very good"),
    ]
    SCHEDULE_CHOICES = [
        ("regular", "Mostly regular"),
        ("irregular", "Often irregular"),
    ]
    ACTIVITY_CHOICES = [
        ("low", "Low"),
        ("moderate", "Moderate"),
        ("high", "High"),
    ]
    SMOKING_CHOICES = [
        ("never", "Never"),
        ("former", "Former"),
        ("current", "Current"),
    ]
    ALCOHOL_CHOICES = [
        ("none", "None"),
        ("occasional", "Occasional"),
        ("regular", "Regular"),
    ]
    MEDICAL_CONDITION_CHOICES = [
        ("diabetes", "Diabetes"),
        ("hypertension", "High blood pressure"),
        ("heart_disease", "Heart disease"),
        ("cancer", "Cancer history"),
        ("respiratory", "Respiratory disease"),
        ("kidney", "Kidney disease"),
        ("other", "Other diagnosed condition"),
    ]

    session_key = models.CharField(max_length=40, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    age = models.PositiveSmallIntegerField()
    gender = models.CharField(max_length=12, choices=GENDER_CHOICES)
    height_cm = models.DecimalField(max_digits=5, decimal_places=1)
    weight_kg = models.DecimalField(max_digits=5, decimal_places=1)
    country_code = models.CharField(max_length=8, choices=COUNTRIES)
    occupation = models.CharField(max_length=100, blank=True)

    diet_type = models.CharField(max_length=20, choices=FOOD_PREFERENCE_CHOICES)
    fruit_frequency = models.CharField(max_length=12, choices=FREQUENCY_CHOICES)
    vegetable_frequency = models.CharField(max_length=12, choices=FREQUENCY_CHOICES)
    processed_food_frequency = models.CharField(max_length=12, choices=FREQUENCY_CHOICES)
    fast_food_frequency = models.CharField(max_length=12, choices=FREQUENCY_CHOICES)
    sugary_food_frequency = models.CharField(max_length=12, choices=FREQUENCY_CHOICES)
    water_liters = models.DecimalField(max_digits=4, decimal_places=1)
    overall_diet = models.CharField(max_length=20, choices=DIET_CHOICES)

    sleep_hours = models.DecimalField(max_digits=3, decimal_places=1)
    sleep_quality = models.CharField(max_length=12, choices=SLEEP_QUALITY_CHOICES)
    sleep_schedule = models.CharField(max_length=12, choices=SCHEDULE_CHOICES)
    sleep_disturbances = models.BooleanField(default=False)

    activity_level = models.CharField(max_length=12, choices=ACTIVITY_CHOICES)
    exercise_minutes = models.PositiveSmallIntegerField()
    smoking_status = models.CharField(max_length=12, choices=SMOKING_CHOICES)
    alcohol_use = models.CharField(max_length=12, choices=ALCOHOL_CHOICES)
    sedentary = models.BooleanField(default=False)

    medical_conditions = models.JSONField(default=list, blank=True)
    family_history = models.BooleanField(default=False)
    estimate_remaining_years = models.DecimalField(
        max_digits=5, decimal_places=1, null=True, blank=True
    )
    estimate_mode = models.CharField(max_length=20, default="demo")
    survival_probabilities = models.JSONField(default=list, blank=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def bmi(self):
        height_m = float(self.height_cm) / 100
        return round(float(self.weight_kg) / (height_m * height_m), 1)

    def __str__(self):
        return "Assessment {} ({})".format(self.pk, self.created_at.date())
