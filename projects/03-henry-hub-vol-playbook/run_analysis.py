"""Run the full Henry Hub volatility playbook.

Usage:
    python run_all.py --data data/BBG_Download_Blocco1.xlsx --sheet NatGas
Outputs: figures/*.png and results/summary.json
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "src"))

from hhvol import data, eia, skew, vrp  # noqa: E402
from hhvol import style as S  # noqa: E402


def price_overview(df, figdir):
    S.apply()
    fig, axes = S.plt.subplots(2, 1, figsize=(8, 5), sharex=True)
    axes[0].plot(df.index, df["f1"], color=S.BLUE, lw=1.2)
    axes[0].set_title("Henry Hub front-month futures, $/MMBtu")
    axes[1].plot(df.index, df["iv_atm"], color=S.ORANGE, lw=1.2)
    axes[1].set_title("30-day ATM implied volatility, %")
    S.note(axes[1], "Bloomberg generic NG1, daily settlement.")
    fig.tight_layout()
    S.save(fig, figdir / "00_overview.png")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--data", default=str(ROOT / "data" / "BBG_Download_Blocco1.xlsx"))
    p.add_argument("--sheet", default="NatGas")
    a = p.parse_args()

    figdir = ROOT / "figures"
    resdir = ROOT / "results"
    figdir.mkdir(exist_ok=True)
    resdir.mkdir(exist_ok=True)

    df = data.add_returns(data.load_sheet(a.data, a.sheet))
    out = {"data": {"start": str(df.index.min().date()), "end": str(df.index.max().date()),
                    "days": int(len(df))},
           "roll_check": data.roll_check(df)}
    price_overview(df, figdir)
    out["eia_thursday"] = eia.run(df, figdir)
    out["seasonal_vrp"] = vrp.run(df, figdir)
    out["skew"] = skew.run(df, figdir)

    (resdir / "summary.json").write_text(json.dumps(out, indent=2, default=str))
    print(json.dumps(out, indent=2, default=str))


if __name__ == "__main__":
    main()
