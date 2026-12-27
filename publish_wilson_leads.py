"""Use the same noindex page generator locally and in the Render build."""
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent


def build(root=ROOT):
    subprocess.run(["node", "wilson-leads.mjs"], cwd=root, check=True)
    return root / "docs/county-leads/wilson/index.html"


if __name__ == "__main__":
    print(build())
