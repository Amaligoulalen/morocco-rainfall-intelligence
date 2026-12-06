"""Frozen training fits with daily updates of the historical inputs."""

import json
from .config import fingerprint
import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.inspection import permutation_importance
from xgboost import XGBRegressor
from .features import design, split
from .evaluate import evaluate
from .comparison import compare


def train(daily: pd.DataFrame, c: dict, deep: bool = False) -> pd.DataFrame:
    """Train once. Select XGBoost depth only by validation MAE."""
    frame = design(daily)
    labels = split(frame, c)
    features = frame.drop(columns=["target", "eligible"])
    train_dates = labels[labels == "train"].index
    val = labels[labels == "validation"].index
    held = labels[labels != "train"].index
    x, y = features.loc[train_dates], frame.target.loc[train_dates]
    out = pd.DataFrame(dict(actual=frame.target.loc[held], split=labels.loc[held]))
    out["Persistence"] = features.lag_1.loc[held]
    monthly = y.groupby(y.index.month).mean()
    out["Climatology"] = [monthly.get(t.month, y.mean()) for t in held]
    joblib.dump((monthly, y.mean()), c["models"] / "climatology.joblib")
    seed = c["seed"]
    models = {
        "Linear": LinearRegression(),
        "Forest": RandomForestRegressor(
            n_estimators=100,
            max_depth=8,
            min_samples_leaf=3,
            random_state=seed,
            n_jobs=1,
        ),
    }
    trial = {}
    for depth in [2, 4]:
        model = XGBRegressor(
            n_estimators=100,
            learning_rate=0.05,
            max_depth=depth,
            objective="reg:squarederror",
            tree_method="hist",
            n_jobs=1,
            random_state=seed,
        )
        model.fit(x, y)
        trial[depth] = np.abs(
            model.predict(features.loc[val]).clip(0) - frame.target.loc[val]
        ).mean()
    models["XGBoost"] = XGBRegressor(**model.get_params()).set_params(
        max_depth=min(trial, key=trial.get)
    )
    importance = {}
    for name, model in models.items():
        model.fit(x, y)
        out[name] = model.predict(features.loc[held]).clip(0)
        joblib.dump(model, c["models"] / f"{name}.joblib")

        def negative_mae(estimator, inputs, target):
            return -np.abs(estimator.predict(inputs).clip(0) - target).mean()

        result = permutation_importance(
            model,
            features.loc[val],
            frame.target.loc[val],
            scoring=negative_mae,
            n_repeats=5,
            random_state=seed,
            n_jobs=1,
        )
        importance[name] = result.importances_mean
    if deep:
        from .sequence import gru

        out["GRU"] = gru(features, frame.target, labels, c)
    summary = evaluate(out, c)
    compare(models["XGBoost"], features, y, out, c)
    settings = dict(
        run=c["key"],
        seed=seed,
        data_hash=fingerprint(daily),
        gru_enabled=deep,
        depth_validation_MAE=trial,
        features=list(features),
        models={k: v.get_params() for k, v in models.items()},
        splits={
            k: [str(g.index.min().date()), str(g.index.max().date()), len(g)]
            for k, g in labels.groupby(labels)
        },
    )
    (c["results"] / "experiment.json").write_text(
        json.dumps(settings, indent=2, default=str).replace(": NaN", ": null")
    )
    pd.DataFrame(importance, index=x.columns).rename_axis("feature").to_csv(
        c["results"] / "importance.csv"
    )
    out.to_csv(c["results"] / "predictions.csv")
    summary.to_csv(c["results"] / "metrics.csv", index=False)
    return summary
