"""fingerprint extract | build | blindtest | profile"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main(argv=None):
    p = argparse.ArgumentParser(prog="fingerprint")
    sub = p.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("extract", help="make small per-wallet tables from daily fill parquet files")
    e.add_argument("fills_dir")
    e.add_argument("--out", default=str(ROOT / "work" / "days"))
    b = sub.add_parser("build", help="features for both windows, eligible list, pools")
    b.add_argument("--days", default=str(ROOT / "work" / "days"))
    sub.add_parser("blindtest", help="score the locked pools")
    sub.add_parser("profile", help="archetypes, labels, same-owner pairs")
    a = p.parse_args(argv)
    if a.cmd == "extract":
        from . import extract
        for f in sorted(Path(a.fills_dir).glob("fills_2026-*.parquet")):
            print(*extract.run(f, Path(a.out)), flush=True)
    elif a.cmd == "build":
        from .pipeline import build
        s = build(Path(a.days), ROOT / "work", ROOT / "data", ROOT / "results")
        print(f"eligible wallets: {s['eligible']}")
    elif a.cmd == "blindtest":
        sys.exit(subprocess.call([sys.executable, str(ROOT / "scripts" / "blind_test.py")]))
    elif a.cmd == "profile":
        sys.exit(subprocess.call([sys.executable, str(ROOT / "scripts" / "profile_wallets.py")]))


if __name__ == "__main__":
    main()
