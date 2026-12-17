"""Triển khai, huấn luyện và backtest điểm hành vi trên Oracle."""

import argparse
import json
from datetime import date
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np
import oracledb
import yaml
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.preprocessing import StandardScaler

from credit_sql.db import ROOT, connect, run_script


SQL_DIR = ROOT / "sql" / "70_plsql"
REPORT_FILE = ROOT / "reports" / "metrics" / "collections_backtest.json"
FEATURES = (
    "delinquency", "prior_delinquency", "recent_peak", "credit_risk",
    "leverage", "age_years", "modified", "missing_prior",
)


def install(connection: oracledb.Connection) -> None:
    for path in sorted(SQL_DIR.glob("pkg_collections*.sql")):
        run_script(connection, path)
    with connection.cursor() as cursor:
        errors = cursor.execute(
            """SELECT name, type, line, position, text FROM user_errors
               WHERE name IN ('PKG_COLLECTIONS', 'TRG_COLLECTION_QUEUE_STATUS', 'V_COLLECTION_OBSERVATION')
                 AND attribute = 'ERROR' ORDER BY name, type, sequence"""
        ).fetchall()
    if errors:
        raise ValueError("\n".join(f"{name} {kind} {line}:{col} {msg}" for name, kind, line, col, msg in errors))


def fit_coefficients(features: np.ndarray, outcomes: np.ndarray) -> tuple[float, np.ndarray]:
    """Trả về hệ số chặn và hệ số biến trên thang đo dùng trong Oracle."""
    if set(outcomes) != {0, 1}:
        raise ValueError("Mẫu huấn luyện cần có cả khoản có và không có sự kiện.")
    scaler = StandardScaler()
    model = LogisticRegression(max_iter=500).fit(scaler.fit_transform(features), outcomes)
    weights = model.coef_[0] / scaler.scale_
    intercept = float(model.intercept_[0] - scaler.mean_ @ weights)
    return intercept, weights


def train(cursor: oracledb.Cursor, period: date) -> dict:
    cursor.arraysize = 5000
    cursor.execute(
        f"""SELECT {', '.join(FEATURES)}, outcome_d90_6m FROM v_collection_observation
            WHERE period = :period
              AND EXISTS (SELECT 1 FROM loan_month WHERE period >= ADD_MONTHS(:period, 6))""",
        period=period,
    )
    rows = np.asarray(cursor.fetchall(), dtype=float).reshape(-1, len(FEATURES) + 1)
    outcomes = rows[:, -1]
    intercept, weights = fit_coefficients(rows[:, :-1], outcomes)
    coefficients = dict(zip(("intercept", *FEATURES), (intercept, *map(float, weights))))
    columns = ", ".join(coefficients)
    values = ", ".join(f":{name}" for name in coefficients)
    setters = ", ".join(f"m.{name} = :{name}" for name in coefficients)
    cursor.execute(
        f"""MERGE INTO collection_model m
            USING (SELECT :period AS training_period FROM dual) s
            ON (m.training_period = s.training_period)
            WHEN MATCHED THEN UPDATE SET {setters}
            WHEN NOT MATCHED THEN INSERT (training_period, {columns}) VALUES (s.training_period, {values})""",
        period=period, **coefficients,
    )
    return {
        "period": period.isoformat(),
        "loans": len(outcomes),
        "events": int(outcomes.sum()),
        "coefficients": coefficients,
    }


def summarize(cursor: oracledb.Cursor, period: date) -> dict:
    rows = cursor.execute(
        """SELECT training_period, pd_6m, outcome_d90_6m FROM collection_score WHERE period = :period""",
        period=period,
    ).fetchall()
    if not rows or {row[2] for row in rows} != {0, 1}:
        raise ValueError(f"Kỳ {period} cần có đủ nhãn và cả hai lớp.")
    model_periods, probabilities, outcomes = zip(*rows)
    queue = [
        {"strategy": code, "loans": count, "capacity": capacity}
        for code, count, capacity in cursor.execute(
            """SELECT k.strategy_code, COUNT(q.loan_id), k.capacity
               FROM collection_capacity k
               LEFT JOIN collection_queue q ON q.strategy_code = k.strategy_code AND q.period = :period
               GROUP BY k.strategy_code, k.capacity ORDER BY k.strategy_code""",
            period=period,
        )
    ]
    top, bottom = cursor.execute(
        """SELECT AVG(CASE WHEN priority_rank <= n * 0.1 THEN expected_loss END),
                  AVG(CASE WHEN priority_rank > n * 0.9 THEN expected_loss END)
           FROM (
               SELECT priority_rank, expected_loss, COUNT(*) OVER () AS n
               FROM collection_queue WHERE period = :period
           )""",
        period=period,
    ).fetchone()
    return {
        "period": period.isoformat(),
        "training_period": model_periods[0].date().isoformat(),
        "scored_loans": len(rows),
        "events": sum(outcomes),
        "auc": float(roc_auc_score(outcomes, probabilities)),
        "brier_score": float(brier_score_loss(outcomes, probabilities)),
        "queue_loans": sum(item["loans"] for item in queue),
        "queue_by_strategy": queue,
        "top_decile_avg_expected_loss": top,
        "bottom_decile_avg_expected_loss": bottom,
    }


def backtest(connection: oracledb.Connection) -> None:
    params = yaml.safe_load((ROOT / "config" / "params.yaml").read_text(encoding="utf-8"))
    periods = sorted({date.fromisoformat(value) for value in params["backtest_periods"]})
    report = {"training": [], "backtest": []}
    with connection.cursor() as cursor:
        for period in periods:
            training_period = period.replace(year=period.year - 1)
            print(f"Huấn luyện {training_period} và chấm điểm kỳ {period}...", flush=True)
            report["training"].append(train(cursor, training_period))
            cursor.callproc("pkg_collections.refresh_period", [period])
            summary = summarize(cursor, period)
            report["backtest"].append(summary)
            print(f"{period}  AUC {summary['auc']:.4f}  hàng đợi {summary['queue_loans']}", flush=True)
        report["schema_segment_bytes"] = cursor.execute("SELECT SUM(bytes) FROM user_segments").fetchone()[0]

    with NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=REPORT_FILE.parent, suffix=".tmp", delete=False
    ) as file:
        temporary = Path(file.name)
        try:
            json.dump(report, file, ensure_ascii=False, indent=2)
            file.write("\n")
            file.close()
            connection.commit()
            temporary.replace(REPORT_FILE)
        finally:
            file.close()
            temporary.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("install", "backtest"))
    args = parser.parse_args()
    try:
        with connect() as connection:
            if connection.username.upper() != "CREDIT_APP":
                raise ValueError("Dùng schema CREDIT_APP để triển khai và chấm điểm.")
            if args.command == "install":
                install(connection)
                print("Đã triển khai PKG_COLLECTIONS và các đối tượng thu nợ.")
            else:
                backtest(connection)
                print(REPORT_FILE.relative_to(ROOT))
    except (OSError, ValueError, oracledb.Error) as exc:
        parser.exit(1, f"{exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
