"""Rebuild the self-contained reviewer packet from a checkout. No network access."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
FILES = (
    "score.py", "compare_runs.py", "test_score.py", "test_compare_runs.py",
    "reference/decisions.csv", "vendor/POLICY.md", "vendor/requests.csv",
    "vendor/submission.csv", "examples/approved.csv", "examples/checked.csv",
    "examples/declined.csv", "regression/README.md",
)


def build():
    with ZipFile(HERE / "inbox-ci.zip", "w") as archive:
        for filename in FILES:
            name = "README.md" if filename == "regression/README.md" else filename
            info = ZipInfo("inbox-ci/" + name, (2026, 12, 28, 0, 0, 0))
            info.external_attr = 0o100644 << 16
            archive.writestr(info, (HERE.parent / filename).read_bytes(), compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    build()
