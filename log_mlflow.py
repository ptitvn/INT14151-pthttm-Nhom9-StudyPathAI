"""Optional: install mlflow separately and run after train.py."""

import mlflow
from train import REG, load

report, _ = load()
mlflow.set_experiment("StudyPath-Math")
for row in report["rows"]:
    with mlflow.start_run(run_name=row["name"]):
        mlflow.log_params(
            {k: report[k] for k in ["train", "test", "version", "source"]}
        )
        mlflow.set_tag("selected", str(row["name"] == report["best"]))
        mlflow.log_metrics(
            {k: row[k] for k in ["cv", "accuracy", "precision", "recall", "f1"]}
        )
        mlflow.log_artifact(str(REG / report["version"] / (row["name"] + ".pkl")))
        mlflow.log_artifact(str(REG / report["version"] / "report.json"))
