from django import forms

from .countries import COUNTRIES
from .models import Assessment


FORM_FIELDS = [
    "age",
    "gender",
    "height_cm",
    "weight_kg",
    "country_code",
    "occupation",
    "diet_type",
    "fruit_frequency",
    "vegetable_frequency",
    "processed_food_frequency",
    "fast_food_frequency",
    "sugary_food_frequency",
    "water_liters",
    "overall_diet",
    "sleep_hours",
    "sleep_quality",
    "sleep_schedule",
    "sleep_disturbances",
    "activity_level",
    "exercise_minutes",
    "smoking_status",
    "alcohol_use",
    "sedentary",
    "medical_conditions",
    "family_history",
]

WIDGET_CLASSES = {
    forms.TextInput: "field-control",
    forms.NumberInput: "field-control",
    forms.Select: "field-control",
    forms.CheckboxInput: "field-checkbox",
}


class AssessmentForm(forms.ModelForm):
    medical_conditions = forms.MultipleChoiceField(
        choices=Assessment.MEDICAL_CONDITION_CHOICES,
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label="Diagnosed conditions",
    )

    class Meta:
        model = Assessment
        fields = FORM_FIELDS
        labels = {
            "age": "Age (years)",
            "gender": "Gender / recorded sex category",
            "height_cm": "Height (cm)",
            "weight_kg": "Weight (kg)",
            "country_code": "Country / area",
            "occupation": "Current occupation (optional)",
            "diet_type": "Food preference",
            "fruit_frequency": "Fruit consumption",
            "vegetable_frequency": "Vegetable consumption",
            "processed_food_frequency": "Processed food consumption",
            "fast_food_frequency": "Fast food consumption",
            "sugary_food_frequency": "Sugary food and beverage consumption",
            "water_liters": "Daily water intake (liters)",
            "overall_diet": "Overall dietary pattern",
            "sleep_hours": "Average sleeping hours per day",
            "sleep_quality": "Sleep quality",
            "sleep_schedule": "Sleeping schedule",
            "sleep_disturbances": "Frequent sleep disturbances",
            "activity_level": "Physical activity level",
            "exercise_minutes": "Daily exercise duration (minutes)",
            "smoking_status": "Smoking status",
            "alcohol_use": "Alcohol consumption",
            "sedentary": "Sedentary lifestyle",
            "family_history": "Family history of major diseases",
        }
        widgets = {
            "age": forms.NumberInput(attrs={"min": 18, "max": 100}),
            "country_code": forms.Select(choices=COUNTRIES),
            "height_cm": forms.NumberInput(attrs={"min": 100, "max": 230, "step": "0.1"}),
            "weight_kg": forms.NumberInput(attrs={"min": 30, "max": 300, "step": "0.1"}),
            "water_liters": forms.NumberInput(attrs={"min": 0, "max": 10, "step": "0.1"}),
            "sleep_hours": forms.NumberInput(attrs={"min": 0, "max": 24, "step": "0.5"}),
            "exercise_minutes": forms.NumberInput(attrs={"min": 0, "max": 1440}),
            "sleep_disturbances": forms.CheckboxInput(),
            "sedentary": forms.CheckboxInput(),
            "family_history": forms.CheckboxInput(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            for widget_type, css_class in WIDGET_CLASSES.items():
                if isinstance(widget, widget_type):
                    widget.attrs["class"] = css_class
                    break
            if field.required:
                widget.attrs["required"] = True

    def clean_age(self):
        age = self.cleaned_data["age"]
        if not 18 <= age <= 100:
            raise forms.ValidationError("Age must be between 18 and 100.")
        return age

    def clean_height_cm(self):
        height = self.cleaned_data["height_cm"]
        if not 100 <= height <= 230:
            raise forms.ValidationError("Height must be between 100 and 230 cm.")
        return height

    def clean_weight_kg(self):
        weight = self.cleaned_data["weight_kg"]
        if not 30 <= weight <= 300:
            raise forms.ValidationError("Weight must be between 30 and 300 kg.")
        return weight

    def clean_sleep_hours(self):
        hours = self.cleaned_data["sleep_hours"]
        if not 0 <= hours <= 24:
            raise forms.ValidationError("Sleeping hours must be between 0 and 24.")
        return hours

    def clean_water_liters(self):
        water = self.cleaned_data["water_liters"]
        if not 0 <= water <= 10:
            raise forms.ValidationError("Water intake must be between 0 and 10 liters.")
        return water

    def clean_exercise_minutes(self):
        minutes = self.cleaned_data["exercise_minutes"]
        if not 0 <= minutes <= 1440:
            raise forms.ValidationError("Exercise duration must be between 0 and 1440 minutes.")
        return minutes

    def clean(self):
        cleaned_data = super().clean()
        height = cleaned_data.get("height_cm")
        weight = cleaned_data.get("weight_kg")
        if height and weight:
            bmi = float(weight) / (float(height) / 100) ** 2
            if not 10 <= bmi <= 80:
                self.add_error("weight_kg", "The height and weight combination gives an implausible BMI.")
        return cleaned_data


class WhatIfForm(forms.Form):
    sleep_hours = forms.DecimalField(
        label="Hypothetical sleep hours per night",
        min_value=0,
        max_value=24,
        max_digits=3,
        decimal_places=1,
        widget=forms.NumberInput(attrs={"class": "field-control", "step": "0.5"}),
    )
    diet_type = forms.ChoiceField(
        label="Food preference",
        choices=Assessment.FOOD_PREFERENCE_CHOICES,
        widget=forms.Select(attrs={"class": "field-control"}),
    )
    overall_diet = forms.ChoiceField(
        label="Overall dietary pattern",
        choices=Assessment.DIET_CHOICES,
        widget=forms.Select(attrs={"class": "field-control"}),
    )
    fruit_frequency = forms.ChoiceField(
        label="Fruit consumption",
        choices=Assessment.FREQUENCY_CHOICES,
        widget=forms.Select(attrs={"class": "field-control"}),
    )
    vegetable_frequency = forms.ChoiceField(
        label="Vegetable consumption",
        choices=Assessment.FREQUENCY_CHOICES,
        widget=forms.Select(attrs={"class": "field-control"}),
    )
    exercise_minutes = forms.IntegerField(
        label="Exercise duration per day (minutes)",
        min_value=0,
        max_value=1440,
        widget=forms.NumberInput(attrs={"class": "field-control"}),
    )
    activity_level = forms.ChoiceField(
        label="Physical activity level",
        choices=Assessment.ACTIVITY_CHOICES,
        widget=forms.Select(attrs={"class": "field-control"}),
    )
