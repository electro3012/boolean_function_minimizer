"""Run Vivado's command-line Verilog simulation tools."""
from pathlib import Path
import os
import shutil
import subprocess


def run_sim(files, *, env=None, cwd=None):
    files = [str(Path(f)) for f in files]
    commands = [["xvlog", *files], ["xelab", "tb_auto", "-s", "sim"], ["xsim", "sim", "-R"]]
    logs = []
    for command in commands:
        try:
            search_path = (env or os.environ).get("PATH")
            resolved = shutil.which(command[0], path=search_path)
            if resolved:
                command[0] = resolved
            invocation = subprocess.list2cmdline(command) if os.name == "nt" else command
            result = subprocess.run(
                invocation, capture_output=True, text=True, env=env, cwd=cwd,
                shell=(os.name == "nt"),
            )
        except FileNotFoundError as exc:
            return f"Could not run {command[0]}: {exc}. Add Vivado\'s bin directory to PATH."
        logs.append(f"$ {' '.join(command)}\n{result.stdout}{result.stderr}")
        if result.returncode:
            break
    return "\n".join(logs)


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    from qm import solve
    from gen_tb import gen_tb
    mins = [0, 1, 2, 4, 5]
    _, expected = solve(mins, 3)
    (root/"tb_auto.v").write_text(gen_tb(mins, expected, 3), encoding="utf-8")
    print(run_sim([root/"qm_core.v", root/"qm_chart.v", root/"qm_top.v", root/"tb_auto.v"]))
