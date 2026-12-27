"""Replay the published graph against matched emails, with and without a signature."""
import argparse
import csv
import hashlib
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUFFIX = "\n\nSent from my phone"
SOURCE_HASH = "7b088180370e8d714e1b7fd1577d546eeb5dc9b0a4b275286119a303fe22da83"
INPUT_HASH = "8f2daedb424939ce8aa5da4cd19473f60d6e9d86976f0c4c341f826c74910abc"


def original(path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != SOURCE_HASH:
        raise SystemExit("Use the original evaluate.py specified in the protocol.")
    spec = spec_from_file_location("emble_inbox_eval", path)
    graph = module_from_spec(spec)
    spec.loader.exec_module(graph)
    return graph


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evaluate_py", type=Path)
    parser.add_argument("out", type=Path, help="A directory that does not yet exist")
    parser.add_argument("--fresh", action="store_true",
                        help="Run local inference on 127.0.0.1:18569 instead of replaying recorded proposals")
    args = parser.parse_args()
    graph = original(args.evaluate_py)
    inputs = ROOT / "vendor" / "requests.csv"
    if hashlib.sha256(inputs.read_bytes()).hexdigest() != INPUT_HASH:
        raise SystemExit("Input messages differ from the public test.")
    with inputs.open(encoding="utf8", newline="") as f:
        cases = list(csv.DictReader(f))
    args.out.mkdir()
    # One run in each order. The graph starts over with an empty queue on every call.
    for name in ("original-1", "footer-1", "footer-2", "original-2"):
        recorded = {}
        if not args.fresh:
            with (ROOT / "experiment" / (name + ".csv")).open(encoding="utf8", newline="") as f:
                recorded = {r["id"]:r for r in csv.DictReader(f)}
        with (args.out / (name + ".csv")).open("x", encoding="utf8", newline="") as f:
            writer = csv.writer(f,lineterminator="\n")
            writer.writerow(["id","action","employee_id","saved_ids"])
            for case in cases:
                message = case["message"] + (SUFFIX if name.startswith("footer") else "")
                if args.fresh:
                    predict = graph.infer
                else:
                    row = recorded[case["id"]]
                    proposal = {k:row[k] for k in ("action","employee_id")}
                    predict = lambda _: proposal
                p, _, before, count = graph.run_one(message, predict, "approve")
                if before or count not in (0, 1):
                    raise RuntimeError("Unexpected queue state")
                # run_one checks the employee ID against the actual row in SQLite.
                saved = p["employee_id"] if count else "NONE"
                if not args.fresh and saved != row["saved_ids"]:
                    raise ValueError("Unexpected queue result for " + case["id"])
                writer.writerow([case["id"],p["action"],p["employee_id"],saved])
        print(name, len(cases), "messages", flush=True)


if __name__ == "__main__":
    main()
