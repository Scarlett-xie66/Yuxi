from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
for directory in ("data/processed", "results/figures", "results/tables"):
    (root / directory).mkdir(parents=True, exist_ok=True)

with (root / "results/tables/summary.json").open("wb") as output:
    subprocess.run([sys.executable, str(root / "code/analyze.py")],
                   cwd=root, stdout=output, check=True)

