# sudhanshu
Student Performance Prediction System 
# 🎓 AI-Driven Student Performance Prediction System

A Flask web app that manages student records, predicts final examination marks, flags academically at-risk students and suggests how they can improve.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Flask](https://img.shields.io/badge/Flask-3.x-black)
![scikit-learn](https://img.shields.io/badge/scikit--learn-1.4%2B-orange)
![SQLite](https://img.shields.io/badge/Database-SQLite-lightgrey)

> **Note:** All training and demo data is **synthetic**. Predictions are estimates for demonstration, not real academic judgements.

## ✨ Features

- **Student management:** add, view, edit and delete records, with input validation.
- **Search and filters:** by name or ID, department, semester, academic year, performance and risk level.
- **Marks prediction:** estimated final marks and a performance category.
- **Risk detection:** calibrated risk probability with Low, Medium or High level.
- **Recommendations:** main risk factors and suggested actions for each student.
- **Dashboard:** live statistics, interactive Chart.js charts, top students and model metrics.
- **Student profile:** academic details and assessment history.
- **PDF reports:** downloadable risk report for any student.

## 📸 Screenshots

| Login | Students |
|---|---|
| ![Login](screenshots/login.png) | ![Students](screenshots/students.png) |

**Student profile**

![Student profile](screenshots/student-profile.png)

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Frontend | HTML, CSS, Bootstrap 5, Chart.js |
| Backend | Python, Flask |
| Machine Learning | scikit-learn, Pandas, NumPy, Joblib |
| Database | SQLite (built-in `sqlite3`) |
| Reports | ReportLab |

## 🚀 Getting Started

You need Python 3.10+, Git and an internet connection (Bootstrap and Chart.js load from a CDN).

```bash
git clone https://github.com/sudhanshu9517/sudhanshu.git
cd sudhanshu

python -m venv venv
venv\Scripts\activate          # Linux/macOS: source venv/bin/activate

pip install -r requirements.txt
python ml.py                   # creates the dataset, trains and saves the models
python app.py
```

Open <http://127.0.0.1:5000>. On first run, the app creates the database with 500 demo students.

**Shortcut:** double-click `run.bat` (Windows) or run `sh run.sh` (Linux/macOS).

### Demo Login

| Username | Password |
|---|---|
| `admin` | `admin123` |

These credentials are for local testing only. Change them before any real use.

## 🧠 How It Works

**Inputs:** attendance, daily study hours, previous marks, assignment marks, internal marks, assignment completion rate and participation score.

| Task | Models compared | Selected by |
|---|---|---|
| Marks prediction | Linear Regression, Decision Tree, Random Forest | 5-fold cross-validation R² |
| Risk detection | Logistic Regression, Decision Tree, Random Forest | 5-fold cross-validation F1 |

- Models are trained on 1,000 synthetic records with a stratified 80/20 split.
- "At risk" means final marks below **50**.
- Risk models use balanced class weights, and the chosen one is probability-calibrated.
- Test metrics (MAE, RMSE, R², Precision, Recall, F1, ROC-AUC and more) are calculated during training.

| Risk level | Probability | | Predicted marks | Category |
|---|---|---|---|---|
| High | 60% or more | | 85 and above | Excellent |
| Medium | 30% to below 60% | | 70 to below 85 | Good |
| Low | below 30% | | 50 to below 70 | Average |
| | | | below 50 | Needs Improvement |

## 📁 Project Structure

```text
├── app.py              # routes, login, validation, dashboard, PDF
├── models.py           # SQLite data layer
├── ml.py               # synthetic data, training, prediction, recommendations
├── test_app.py         # automated tests
├── requirements.txt
├── run.bat / run.sh    # one-step launchers
├── dataset/            # synthetic training data
├── templates/          # HTML pages
└── static/css/         # styling
```

## 🧪 Running Tests

```bash
python -m unittest -v
```

## 🔒 Security

Password hashing, session-based login, CSRF protection and parameterised SQL queries. Set the `SECRET_KEY` environment variable to keep sessions valid across restarts.

## 🔭 Future Scope

- Train on real, anonymised institutional data.
- Add teacher and student roles.
- Store semester-wise history and use performance trends as a model input.
- Add separate reports, history and settings pages.
- Deploy online.

## 👤 Author

**Sudhanshu Yadav** ([@sudhanshu9517](https://github.com/sudhanshu9517)),  (Final-Year Project)
