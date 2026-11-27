# LIFESPAN — AI-Powered Human Life Expectancy Estimator

LIFESPAN is an educational Django application for exploring population mortality patterns. It does **not** predict an individual's exact death date or time and is not medical advice.

## What the model does (and does not do)

The public Human Mortality Database (HMD) period life tables contain population-level age-specific mortality data, not each person's diet, sleep, occupation, BMI, or medical history. A trained model in this project therefore uses only:

- Age
- HMD country/area
- Recorded female/male table category
- Calendar year in the training data

Lifestyle and medical form responses are stored with an assessment but are **not features** in an HMD-trained model. In particular, scenario comparisons do not claim that changing a personal behavior causes a change in lifespan.

Until a real HMD model artifact has been trained and saved, the site runs in **synthetic demonstration mode**. Its illustrative machine-learning model is fit on generated data with arbitrary patterns. Demo numbers and factor relationships are invented and are not scientifically validated.

The **What If?** page compares a saved assessment with a hypothetical change to sleep hours, food preference/diet pattern, fruit or vegetable frequency, and exercise/activity. In synthetic demo mode these fields are model inputs, but any displayed difference is generated from arbitrary synthetic patterns. With a real HMD model the comparison will not change because those lifestyle fields are not in its training data.

When a real model is available, it estimates remaining life expectancy and annual death probability from historical HMD period life tables. Future survival illustrations hold the latest available period's age-specific mortality pattern constant. This is a period-life-table assumption, not a forecast of future conditions. The app only plots supported horizons within the life-table age range.

## Project layout

```text
lifespan_project/       Django settings, root URLs, WSGI/ASGI
assessments/            Assessment ORM model, form, views, routes, and tests
ml/                     Synthetic demo predictor and isolated HMD training pipeline
templates/              Django templates for all six pages
static/css/             Responsive botanical sage and warm ivory theme
static/js/              BMI calculation and SVG chart drawing
data/hmd/               Local source data directory (ignored by Git)
```

## Set up on Windows

Python 3.9 or newer is required. From PowerShell in this project directory:

```powershell
py -3.9 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python manage.py makemigrations assessments
python manage.py migrate
python manage.py check
python manage.py test
python manage.py runserver
```

Open <http://127.0.0.1:8000/>. The database is the local `db.sqlite3` file. No separate frontend build is required.

The Render runtime is pinned to Python 3.12 in `.python-version` to match the pinned NumPy and SciPy versions. Windows-only packages in `requirements.txt` are installed only on Windows.

For a Render web service, set the Build Command to `pip install -r requirements.txt && python manage.py migrate --noinput && python manage.py collectstatic --no-input`, and the Start Command to `gunicorn lifespan_project.wsgi:application`. The migrations create Django's session table and the assessment tables before the service starts. This project uses the `lifespan_project` Django package; `config.wsgi:application` will fail because no `config` module exists.

For production, set a private `DJANGO_SECRET_KEY`, set `DJANGO_DEBUG=0`, configure `DJANGO_ALLOWED_HOSTS`, and use HTTPS. On Render, the service's `RENDER_EXTERNAL_HOSTNAME` is automatically allowed; add any custom domains to `DJANGO_ALLOWED_HOSTS`. Add authentication and access controls before collecting any sensitive data. This sample app has no user accounts; browser-session separation is not a production security boundary.

The current database configuration uses SQLite. Render's local filesystem is ephemeral, so use a persistent disk or a managed database such as PostgreSQL if assessment data must survive restarts and deployments.

## Train with HMD data

1. Review the [HMD User Agreement](https://www.mortality.org/Data/UserAgreement) and [data documentation](https://www.mortality.org/Data/ExplanatoryNotes). HMD's constructed life-table estimates are licensed CC BY 4.0 and require attribution. HMD recommends users download their own current copy rather than redistribute copies. HMD registration may be required to access the data files.
2. Obtain **period** life-table data for male and female categories from the [HMD downloads page](https://www.mortality.org/Data/ZippedDataFiles). Do not use HMD input data unless its separate source license permits your use.
3. Prepare one CSV, for example `data/hmd_life_tables.csv`, with these columns:

   ```text
   country_code,sex,year,age,qx,ex
   USA,female,2019,40,0.00123,43.21
   USA,male,2019,40,0.00187,39.14
   ```

   Use HMD's 1x1 period tables. `qx` is the probability of death in the age interval and `ex` is life expectancy at the exact age. Combine countries and the two sex-specific tables, identify each row's country code and sex, and leave missing values blank. The trainer handles missing rows, numeric conversion, the `110+` age label, and out-of-range values. Do not mix cohort tables with period tables.
4. Install dependencies, then run:

   ```powershell
   python -m ml.train --input data/hmd_life_tables.csv
   ```

The command compares Random Forest and Gradient Boosting models for both `qx` and `ex`, using a grouped held-out split by country/sex/year to avoid splitting rows from the same life table between training and test. It reports MAE, RMSE and R², selects the lowest-MAE model for each target, saves the artifact to `ml/models/hmd_lifetables.joblib`, and creates `ml/models/model_evaluation.png`. Those metrics describe only the supplied HMD data and this split; they are not clinical validation. Feature importance covers only age, country, sex, and year.

The model artifact and downloaded HMD files are excluded from Git. Cite the HMD as described in its User Agreement and retain the data download date for reproducibility. Once the model file exists, the Django app uses it automatically; remove the artifact to return to the synthetic demo.

## Validation and tests

`python manage.py test` exercises form validation, BMI calculation, session-scoped history, result access, and demo-model integration. `python manage.py check` validates the Django configuration. A trained-model integration requires an HMD CSV prepared as described above; no real-world performance scores are fabricated in this repository.
