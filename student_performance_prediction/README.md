# AI-Driven Student Performance Prediction System
Flask, SQLite (built-in `sqlite3`), scikit-learn, Bootstrap 5 and Chart.js.

## Run
Needs Python 3.10+ and internet access (Bootstrap and Chart.js load from a CDN).

    python -m venv venv
    venv\Scripts\activate          # Linux/macOS: source venv/bin/activate
    pip install -r requirements.txt
    python ml.py                   # creates dataset, trains and saves models
    python app.py                  # open http://127.0.0.1:5000
    python -m unittest -v          # run tests

Shortcut: double-click run.bat (Windows) or run `sh run.sh` (Linux/macOS).

Local test login: **admin / admin123** (change before any real use).

## Files
- `app.py`: routes, login, CSRF, validation, CRUD, filters, dashboard, PDF
- `models.py`: database tables
- `ml.py`: synthetic data, training, prediction, recommendations
- `templates/`, `static/`: frontend

## Method
- Data is **synthetic** (1000 training rows; 500 separate DEMO students). Metrics say nothing about real students.
- At risk means final marks below 50.
- Marks: Linear Regression, Decision Tree, Random Forest; chosen by 5-fold CV R².
- Risk: Logistic Regression, Decision Tree, Random Forest with balanced class weights; chosen by CV F1, then probability-calibrated.
- Stratified 80/20 split. Final marks are never used as an input.
- Thresholds (`HIGH`, `MEDIUM`, `PASS_MARK`) are in `ml.py`.
- To retrain, run `python ml.py`, then restart the app.

## Not yet included
Separate settings/reports/history pages, semester-wise performance history table, performance-trend input, multiple user roles.
