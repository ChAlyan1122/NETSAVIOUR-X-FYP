"""Operator-only offline validation, promotion and rollback of paired campus security artifacts."""
import argparse
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sqlite3

from .ml import engine
from .ml.synthetic import generate_group


VALIDATION_GROUPS = tuple(range(1000, 1008))
VALIDATION_SEED = 913017
GATES = {"minimum_coverage": 0.98, "coverage_loss": 0.01, "f1_loss": 0.01,
         "fpr_increase": 0.01, "brier_increase": 0.01}
MAX_BYTES = 4 * 1024 * 1024
DEFAULT = "bundled"


def _digest(value):
    return hashlib.sha256(value).hexdigest()


def _version(model, report):
    return _digest(bytes.fromhex(_digest(model)) + bytes.fromhex(_digest(report)))


def _read_file(path):
    with path.open("rb") as handle:
        raw = handle.read(MAX_BYTES + 1)
    if not raw or len(raw) > MAX_BYTES:
        raise ValueError("Each model/report file must be between 1 byte and 4 MiB.")
    return raw


def _bundled():
    return tuple(_read_file(engine.ARTIFACTS / name) for name in ("model.json", "report.json"))


def _open(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=8)
    db.row_factory = sqlite3.Row
    db.executescript("""
        CREATE TABLE IF NOT EXISTS releases(
            id TEXT PRIMARY KEY, model BLOB NOT NULL, report BLOB NOT NULL);
        CREATE TABLE IF NOT EXISTS validations(
            id TEXT NOT NULL, baseline TEXT NOT NULL, metrics TEXT NOT NULL, passed INTEGER NOT NULL,
            PRIMARY KEY(id, baseline));
        CREATE TABLE IF NOT EXISTS selection(
            singleton INTEGER PRIMARY KEY CHECK(singleton=1), active TEXT NOT NULL, stack TEXT NOT NULL);
        INSERT OR IGNORE INTO selection VALUES(1, 'bundled', '[]');
        CREATE TABLE IF NOT EXISTS transitions(
            id INTEGER PRIMARY KEY, at TEXT NOT NULL, action TEXT NOT NULL,
            previous TEXT NOT NULL, selected TEXT NOT NULL);
    """)
    return db


def _get_pair(db, release):
    if release == DEFAULT:
        return _bundled()
    row = db.execute("SELECT model,report FROM releases WHERE id=?", (release,)).fetchone()
    if row is None or _version(*row) != release:
        raise ValueError("Selected model/report pair is unavailable or failed its integrity check.")
    return tuple(row)


def active_pair(path):
    """Read the active immutable pair atomically. A server pins this result for its lifetime."""
    path = Path(path)
    if not path.exists():
        return None
    try:
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=8)) as db:
            db.execute("BEGIN")
            row = db.execute("SELECT active FROM selection WHERE singleton=1").fetchone()
            if not row:
                raise ValueError("The security model registry is incomplete.")
            return None if row[0] == DEFAULT else _get_pair(db, row[0])
    except sqlite3.Error as error:
        raise ValueError("Cannot read the configured security model registry.") from error


def _finite(value):
    if type(value) not in (int, float):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def _strict_json(raw):
    def reject(token):
        raise ValueError(f"Invalid numeric constant {token} in the candidate artifacts.")
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate JSON fields are ambiguous.")
            result[key] = value
        return result
    return json.loads(raw, parse_constant=reject, object_pairs_hook=unique)


def _verify(model_bytes, report_bytes):
    model = _strict_json(model_bytes)
    report = _strict_json(report_bytes)
    if not isinstance(model, dict) or not isinstance(report, dict):
        raise ValueError("Model and report must be JSON objects.")
    if report.get("model_sha256") != _digest(model_bytes):
        raise ValueError("The candidate report and model have different fingerprints.")
    if model.get("kind") != "logistic" or model.get("version") != engine.MODEL_VERSION:
        raise ValueError("A supported linear security model with signed explanations is required.")
    if model.get("source") != "simulated" or model.get("features") != list(engine.FEATURES):
        raise ValueError("Candidate source or feature schema differs from the campus validation contract.")
    if report.get("model_name") != model.get("name") or not isinstance(model.get("name"), str) or not model["name"].strip():
        raise ValueError("The model identity and matching report must specify the same model name.")
    if not _finite(model.get("threshold")) or not 0 < model["threshold"] < 1 or not _finite(model.get("intercept")):
        raise ValueError("Candidate classifier threshold or intercept is invalid.")
    for key in ("weights", "mean", "scale"):
        values = model.get(key)
        if not isinstance(values, list) or len(values) != len(engine.FEATURES) or not all(map(_finite, values)):
            raise ValueError(f"Candidate {key} must have four finite entries.")
    if min(model["scale"]) <= 0:
        raise ValueError("Each preprocessing scale must be positive.")
    bounds = model.get("operating_bounds")
    if not isinstance(bounds, dict) or set(bounds) != set(engine.FEATURES):
        raise ValueError("Every feature requires an operating interval.")
    for key, limits in bounds.items():
        if (not isinstance(limits, list) or len(limits) != 2 or not all(map(_finite, limits))
                or not 0 <= limits[0] < limits[1]):
            raise ValueError(f"Invalid operating interval for {key}.")
    if report.get("source") != "simulated" or report.get("window_seconds") != engine.WINDOW_SECONDS:
        raise ValueError("Unsupported report source or telemetry cadence.")
    groups = report.get("groups")
    if not isinstance(groups, dict):
        raise ValueError("The paired report must declare training, validation and test groups.")
    partitions = []
    for name in ("training", "validation", "test"):
        group = groups.get(name)
        if (not isinstance(group, list) or not group or any(type(g) is not int or g < 0 for g in group)
                or len(set(group)) != len(group) or set(group) & set(VALIDATION_GROUPS)):
            raise ValueError("Candidate groups are missing, duplicated, or overlap reserved registry validation days.")
        partitions.append(group)
    if not (max(partitions[0]) < min(partitions[1]) and max(partitions[1]) < min(partitions[2])):
        raise ValueError("Candidate report splits must be chronologically disjoint.")
    required_report_fields = ("dataset", "seed", "training_candidates", "training_feature_ranges",
                              "models", "scenarios", "paired_context_interval", "limitations")
    if any(key not in report for key in required_report_fields) or not isinstance(report["models"], list):
        raise ValueError("The report lacks the supported research evaluation fields.")
    if not {"A", "B", "C"}.issubset({m.get("name") for m in report["models"] if isinstance(m, dict)}):
        raise ValueError("The report must include the campus A, B and C comparisons.")
    for record in report["models"]:
        if not isinstance(record, dict):
            raise ValueError("Model comparison rows must be objects.")
        for field in ("accuracy", "precision", "recall", "f1", "false_positive_rate"):
            if not _finite(record.get(field)) or not 0 <= record[field] <= 1:
                raise ValueError("A model comparison has an invalid rate.")
        matrix = record.get("confusion_matrix")
        if (not isinstance(matrix, list) or len(matrix) != 2
                or any(not isinstance(row, list) or len(row) != 2
                       or any(type(n) is not int or n < 0 for n in row) for row in matrix)):
            raise ValueError("The report requires a non-negative 2 by 2 confusion matrix.")
    return model


def _score(model):
    tp = fp = tn = fn = total = unknown = 0
    squared_error = 0.0
    for group in VALIDATION_GROUPS:
        for row in generate_group(group, VALIDATION_SEED):
            total += 1
            truth = row.truth == "security_review"
            try:
                result = engine.predict_with_model(row.features, model)
            except (ValueError, ArithmeticError):
                unknown += 1
                continue
            positive = result["label"] == "suspicious"
            tp += positive and truth
            fp += positive and not truth
            tn += not positive and not truth
            fn += not positive and truth
            squared_error += (result["probability"] - int(truth)) ** 2
    return {"windows": total, "unknown": unknown, "coverage": (total - unknown) / total,
            "f1": 2 * tp / max(1, 2 * tp + fp + fn), "fpr": fp / max(1, fp + tn),
            "brier": squared_error / (total - unknown) if unknown < total else None,
            "confusion_matrix": [[tn, fp], [fn, tp]]}


def validate(directory, path=None):
    path = Path(path or engine.registry_path())
    model_bytes, report_bytes = (_read_file(Path(directory) / f) for f in ("model.json", "report.json"))
    model = _verify(model_bytes, report_bytes)
    release = _version(model_bytes, report_bytes)
    with closing(_open(path)) as db:
        active = db.execute("SELECT active FROM selection WHERE singleton=1").fetchone()[0]
        pair = _get_pair(db, active)
        baseline_id = _version(*pair)
        reference = _score(_verify(*pair))
        measured = _score(model)
        gates = {
            "coverage": measured["coverage"] >= max(GATES["minimum_coverage"], reference["coverage"] - GATES["coverage_loss"]),
            "f1": measured["f1"] >= reference["f1"] - GATES["f1_loss"],
            "fpr": measured["fpr"] <= reference["fpr"] + GATES["fpr_increase"],
            "brier": measured["brier"] is not None and reference["brier"] is not None
                     and measured["brier"] <= reference["brier"] + GATES["brier_increase"],
        }
        result = {"release": release, "model_sha256": _digest(model_bytes), "report_sha256": _digest(report_bytes),
                  "baseline": baseline_id, "seed": VALIDATION_SEED, "groups": list(VALIDATION_GROUPS),
                  "reference": reference, "candidate": measured, "checks": gates, "criteria": GATES,
                  "passed": all(gates.values())}
        with db:
            db.execute("INSERT OR IGNORE INTO releases VALUES(?,?,?)", (release, model_bytes, report_bytes))
            db.execute("INSERT OR REPLACE INTO validations VALUES(?,?,?,?)",
                       (release, baseline_id, json.dumps(result, allow_nan=False), result["passed"]))
    return result


def change(action, release, path=None):
    path = Path(path or engine.registry_path())
    if action not in ("promote", "rollback"):
        raise ValueError("Choose promote or rollback.")
    with closing(_open(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT active,stack FROM selection WHERE singleton=1").fetchone()
        active, stack = row["active"], json.loads(row["stack"])
        if action == "promote":
            if active == release:
                return {"active": active, "changed": False}
            base = _version(*_get_pair(db, active))
            _get_pair(db, release)
            gate = db.execute("SELECT passed FROM validations WHERE id=? AND baseline=?", (release, base)).fetchone()
            if not gate or not gate["passed"]:
                raise ValueError("The candidate must pass validation against the currently selected reference pair.")
            target = release
            stack.append(active)
        else:
            if release != active or not stack:
                raise ValueError("Rollback requires the current active release ID and an available predecessor.")
            target = stack.pop()
            _get_pair(db, target)
        db.execute("UPDATE selection SET active=?,stack=? WHERE singleton=1", (target, json.dumps(stack)))
        db.execute("INSERT INTO transitions(at,action,previous,selected) VALUES(?,?,?,?)",
                   (datetime.now(timezone.utc).isoformat(), action, active, target))
        return {"active": target, "changed": True, "previous": active, "restart_required": True}


def status(path=None):
    path = Path(path or engine.registry_path())
    if not path.exists():
        return {"active": DEFAULT, "model_sha256": _digest(_bundled()[0]), "transitions": []}
    with closing(_open(path)) as db:
        active = db.execute("SELECT active FROM selection WHERE singleton=1").fetchone()[0]
        return {"active": active, "model_sha256": _digest(_get_pair(db, active)[0]),
                "transitions": [dict(r) for r in db.execute("SELECT * FROM transitions ORDER BY id DESC LIMIT 50")]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, help="Use a separate operator-local registry for a lab demonstration.")
    modes = parser.add_subparsers(dest="command", required=True)
    modes.add_parser("status")
    modes.add_parser("validate").add_argument("directory", type=Path)
    for name in ("promote", "rollback"):
        modes.add_parser(name).add_argument("release")
    args = parser.parse_args()
    try:
        if args.command == "validate":
            result = validate(args.directory, args.registry)
        elif args.command == "status":
            result = status(args.registry)
        else:
            result = change(args.command, args.release, args.registry)
    except (ValueError, KeyError, TypeError, OSError, sqlite3.Error) as err:
        parser.exit(2, f"Registry operation failed: {err}\n")
    print(json.dumps(result, indent=2, allow_nan=False))
    if result.get("passed") is False:
        parser.exit(1)


if __name__ == "__main__":
    main()
