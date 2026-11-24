"""Convert a bounded, local Zeek TCP conn.log JSONL export into 10-second windows."""

import argparse
import ipaddress
import json
import math
from collections import Counter
from pathlib import Path

from .engine import WINDOW_SECONDS, predict

MAX_ROWS = 100_000
MAX_BYTES = 32 * 1024 * 1024
FAILED = {"S0", "REJ", "RSTOS0", "SH"}
ESTABLISHED = {"SF", "S1", "S2", "S3", "RSTO", "RSTR"}


def aggregate(stream, start, end):
    """start/end in Unix seconds mark the coverage of ONE valid, scoped sensor export."""
    if not math.isfinite(start) or not math.isfinite(end) or end <= start:
        raise ValueError("Capture coverage must be a finite increasing Unix-seconds interval.")
    bins, seen = {}, set()
    for line_num, line in enumerate(stream, 1):
        if line_num > MAX_ROWS:
            raise ValueError(f"Export exceeds {MAX_ROWS} lines. Select a smaller capture period.")
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            ts = row["ts"]
            if not isinstance(ts, (float, int)) or isinstance(ts, bool) or not math.isfinite(ts):
                raise ValueError()
            protocol = row["proto"]
            if protocol not in ("tcp", "udp", "icmp", "unknown"):
                raise ValueError()
        except (TypeError, KeyError, ValueError, OverflowError) as exc:
            raise ValueError(f"Line {line_num} lacks a valid timestamp/protocol or JSON object.") from exc
        if protocol != "tcp":
            continue
        bucket = math.floor(ts / WINDOW_SECONDS) * WINDOW_SECONDS
        if bucket < start or bucket + WINDOW_SECONDS > end:
            continue
        obs = bins.setdefault(bucket, {"flows": 0, "failed": 0, "bytes": 0,
                                       "destinations": set(), "issues": Counter()})
        uid = row.get("uid")
        if not isinstance(uid, str) or not uid:
            obs["issues"]["missing UID"] += 1
        elif uid in seen:
            raise ValueError(f"Duplicate connection UID on line {line_num}. Use a single de-duplicated export.")
        else:
            seen.add(uid)
        obs["flows"] += 1
        state = row.get("conn_state")
        if not isinstance(state, str) or state not in FAILED | ESTABLISHED:
            obs["issues"]["unknown connection outcome"] += 1
        else:
            obs["failed"] += state in FAILED
        for field in ("orig_bytes", "resp_bytes"):
            value = row.get(field)
            if type(value) is not int or not 0 <= value < 2**63:
                obs["issues"]["invalid payload bytes"] += 1
            else:
                obs["bytes"] += value
        try:
            address = row["id.resp_h"]
            if not isinstance(address, str):
                raise ValueError()
            obs["destinations"].add(ipaddress.ip_address(address))
        except (KeyError, ValueError):
            obs["issues"]["invalid destination address"] += 1
        if row.get("missed_bytes", 0) != 0:
            obs["issues"]["capture reported missing bytes"] += 1
    for timestamp, obs in sorted(bins.items()):
        n = obs["flows"]
        features = None if obs["issues"] else {
            "flows_per_sec": n / WINDOW_SECONDS, "failed_ratio": obs["failed"] / n,
            "unique_destinations": len(obs["destinations"]), "mean_bytes_per_flow": obs["bytes"] / n,
        }
        yield {"start_unix": timestamp, "seconds": WINDOW_SECONDS, "tcp_records": n,
               "features": features, "quality_issues": dict(obs["issues"])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="Zeek conn.log generated with JSON logging")
    parser.add_argument("--start", type=float, required=True, help="known capture start, Unix seconds")
    parser.add_argument("--end", type=float, required=True, help="known exclusive capture end, Unix seconds")
    parser.add_argument("--source", choices=("simulated", "replayed"), required=True)
    args = parser.parse_args()
    try:
        if args.file.stat().st_size > MAX_BYTES:
            raise ValueError("Select a file of 32 MiB or less.")
        with args.file.open(encoding="utf-8-sig") as stream:
            for window in aggregate(stream, args.start, args.end):
                pred = predict(window["features"] or {})
                print(json.dumps({"source": args.source, **window, "prediction": pred,
                                  "model_training_source": "simulated"}))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Replay error: {exc}\n")


if __name__ == "__main__":
    main()
