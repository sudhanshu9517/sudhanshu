"""Synthetic data, model training and prediction.  Run: python ml.py"""
import os, joblib, numpy as np, pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score, mean_absolute_error,
    mean_squared_error, precision_score, r2_score, recall_score, roc_auc_score)
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor

FEATURES = ["attendance", "study_hours", "previous_marks", "assignment_marks",
            "internal_marks", "completion", "participation_score"]
PASS_MARK, HIGH, MEDIUM = 50, 0.60, 0.30   # configurable thresholds

def make_data(n=1000, seed=42):
    r = np.random.default_rng(seed)
    ability = r.normal(0, 1, n)
    col = lambda mean, sd, w, hi=100: np.clip(mean + w * ability + r.normal(0, sd, n), 0, hi).round(1)
    d = pd.DataFrame({"attendance": col(75, 10, 9), "study_hours": col(3.2, 1, .9, 12),
        "previous_marks": col(60, 8, 13), "assignment_marks": col(65, 10, 11),
        "internal_marks": col(61, 9, 12), "completion": col(76, 11, 11),
        "participation_score": col(63, 14, 10)})
    d["final_marks"] = np.clip(-8 + .15*d.attendance + 2*d.study_hours + .28*d.previous_marks
        + .12*d.assignment_marks + .22*d.internal_marks + .05*d.completion
        + .03*d.participation_score + r.normal(0, 6, n), 0, 100).round(1)
    d["data_type"] = "SYNTHETIC"
    return d

def train():
    os.makedirs("dataset", exist_ok=True); os.makedirs("models", exist_ok=True)
    d = make_data(); d.to_csv("dataset/student_performance.csv", index=False)
    X, y, risk = d[FEATURES], d.final_marks, (d.final_marks < PASS_MARK).astype(int)
    Xtr, Xte, ytr, yte, rtr, rte = train_test_split(X, y, risk, test_size=.2, stratify=risk, random_state=1)
    pipe = lambda m: make_pipeline(StandardScaler(), m)

    regs = {"Linear Regression": LinearRegression(),
            "Decision Tree": DecisionTreeRegressor(max_depth=6, random_state=1),
            "Random Forest": RandomForestRegressor(150, min_samples_leaf=3, random_state=1)}
    rname = max(regs, key=lambda k: cross_val_score(pipe(regs[k]), Xtr, ytr, cv=5, scoring="r2").mean())
    reg = pipe(regs[rname]).fit(Xtr, ytr); p = reg.predict(Xte); mse = mean_squared_error(yte, p)

    clfs = {"Logistic Regression": LogisticRegression(class_weight="balanced"),
            "Decision Tree": DecisionTreeClassifier(max_depth=5, class_weight="balanced", random_state=1),
            "Random Forest": RandomForestClassifier(150, min_samples_leaf=3, class_weight="balanced", random_state=1)}
    cname = max(clfs, key=lambda k: cross_val_score(pipe(clfs[k]), Xtr, rtr, cv=5, scoring="f1").mean())
    clf = CalibratedClassifierCV(pipe(clfs[cname]), cv=5).fit(Xtr, rtr)
    prob = clf.predict_proba(Xte)[:, 1]; c = (prob >= .5).astype(int)

    metrics = {
        "Marks model": {"Algorithm": rname, "MAE": mean_absolute_error(yte, p), "MSE": mse,
                        "RMSE": mse ** .5, "R²": r2_score(yte, p)},
        "Risk model": {"Algorithm": cname, "Accuracy": accuracy_score(rte, c),
                       "Precision": precision_score(rte, c), "Recall": recall_score(rte, c),
                       "F1": f1_score(rte, c), "ROC-AUC": roc_auc_score(rte, prob),
                       "Confusion matrix": confusion_matrix(rte, c).tolist()}}
    joblib.dump(reg, "models/performance_model.pkl")
    joblib.dump(clf, "models/risk_detection_model.pkl")
    joblib.dump(metrics, "models/metrics.pkl")
    return metrics

def category(m):
    return "Excellent" if m >= 85 else "Good" if m >= 70 else "Average" if m >= 50 else "Needs Improvement"

def analyse(s, reg, clf, metrics):
    s_completion = 100 * s.completed_assignments / s.total_assignments
    X = pd.DataFrame([[s_completion if f == "completion" else getattr(s, f) for f in FEATURES]], columns=FEATURES)
    marks = float(np.clip(reg.predict(X)[0], 0, 100))
    prob = float(clf.predict_proba(X)[0, 1])
    level = "High" if prob >= HIGH else "Medium" if prob >= MEDIUM else "Low"
    rules = [(s.attendance < 75, "Low attendance", "Improve classroom attendance to at least 75%."),
             (s.study_hours < 2, "Low study hours", "Follow a fixed daily study schedule of 2+ hours."),
             (s.assignment_marks < 55, "Low assignment marks", "Practise more assignments."),
             (s.internal_marks < 55, "Low internal marks", "Revise and take additional assessments."),
             (s.previous_marks < 55, "Weak previous result", "Meet a teacher mentor and track progress."),
             (s_completion < 70, "Incomplete assignments", "Submit all pending assignments.")]
    factors = [f for bad, f, _ in rules if bad]
    actions = [a for bad, _, a in rules if bad]
    if level == "High":
        actions.append("Create an individual academic support plan.")
    return dict(predicted_marks=round(marks, 1), performance_category=category(marks),
        risk_probability=round(prob, 3), risk_category=level,
        main_risk_factors="; ".join(factors) or "No major factor flagged",
        recommended_actions=" ".join(actions) or "Keep up the current routine.",
        model_name=f"{metrics['Marks model']['Algorithm']} / {metrics['Risk model']['Algorithm']}")

if __name__ == "__main__":
    print(train())
