import copy

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from ml.predictor import predict_assessment

from .forms import AssessmentForm, WhatIfForm
from .models import Assessment


def _session_key(request):
    if request.session.session_key is None:
        request.session.create()
    return request.session.session_key


def home(request):
    return render(request, "assessments/home.html")


def about(request):
    return render(request, "assessments/about.html")


def assessment_create(request):
    if request.method == "POST":
        form = AssessmentForm(request.POST)
        if form.is_valid():
            assessment = form.save(commit=False)
            assessment.session_key = _session_key(request)
            try:
                prediction = predict_assessment(assessment)
            except ValueError as exc:
                form.add_error(None, str(exc))
            else:
                assessment.estimate_remaining_years = prediction["remaining_years"]
                assessment.estimate_mode = prediction["mode"]
                assessment.survival_probabilities = prediction["survival"]
                assessment.save()
                return redirect("results", pk=assessment.pk)
    else:
        form = AssessmentForm()
    status = 400 if request.method == "POST" and form.errors else 200
    return render(
        request,
        "assessments/assessment_form.html",
        {"form": form},
        status=status,
    )


def results(request, pk):
    assessment = get_object_or_404(
        Assessment,
        pk=pk,
        session_key=_session_key(request),
    )
    estimate = {
        "mode": assessment.estimate_mode,
        "remaining_years": float(assessment.estimate_remaining_years or 0),
        "survival": assessment.survival_probabilities,
        "supported_features": (
            ["Age", "Country/area", "Recorded sex category"]
            if assessment.estimate_mode == "population"
            else ["Age, BMI, country, and selected lifestyle and medical form inputs"]
        ),
    }
    return render(
        request,
        "assessments/results.html",
        {"assessment": assessment, "estimate": estimate},
    )


def lifestyle_analysis(request):
    session_key = _session_key(request)
    latest = Assessment.objects.filter(session_key=session_key).first()
    if latest is None:
        messages.info(request, "Complete an assessment first to explore a comparison.")
        return redirect("assessment")

    scenario = None
    delta_years = None
    if request.method == "POST":
        form = WhatIfForm(request.POST)
        if form.is_valid():
            comparison = copy.copy(latest)
            for field, value in form.cleaned_data.items():
                setattr(comparison, field, value)
            try:
                scenario = predict_assessment(comparison)
            except ValueError as exc:
                form.add_error(None, str(exc))
            else:
                delta_years = round(
                    scenario["remaining_years"]
                    - float(latest.estimate_remaining_years or 0),
                    1,
                )
    else:
        form = WhatIfForm(
            initial={
                field: getattr(latest, field)
                for field in WhatIfForm.base_fields
            }
        )

    return render(
        request,
        "assessments/analysis.html",
        {
            "assessment": latest,
            "scenario": scenario,
            "form": form,
            "delta_years": delta_years,
        },
    )


def history(request):
    assessments = Assessment.objects.filter(session_key=_session_key(request))
    return render(
        request,
        "assessments/history.html",
        {"assessments": assessments},
    )
