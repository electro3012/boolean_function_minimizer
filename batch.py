"""Generate and run 200 random N=3 checks using Vivado xsim."""
from pathlib import Path
import random
import re
from qm import solve
from gen_tb import gen_tb
from run_sim import run_sim


def main(trials=200, seed=None):
    root = Path(__file__).resolve().parent
    rng = random.Random(seed)
    rtl = [root/"qm_core.v", root/"qm_chart.v", root/"qm_top.v"]
    for trial in range(trials):
        mins = [m for m in range(8) if rng.random() < .5]
        if not mins:
            mins = [rng.randrange(8)]
        _, cover = solve(mins, 3)
        (root/"tb_auto.v").write_text(gen_tb(mins, cover, 3), encoding="utf-8")
        log = run_sim(rtl + [root/"tb_auto.v"])
        if not re.search(r"PASS: minterms=.* cover=", log):
            print(f"FAIL trial {trial+1}, minterms={mins}")
            print(log)
            return 1
    print(f"All {trials} PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
