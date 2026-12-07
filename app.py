"""Desktop front end for the Boolean Quine-McCluskey solver."""

import os
import queue
import shutil
import tempfile
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from gen_tb import gen_tb
from qm import solve
from run_sim import run_sim
from sop import sop_string


VARIABLE_OPTIONS = ("2", "3", "4")
VARIABLE_NAMES = "ABCD"


class BooleanMinimizerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Boolean Function Minimizer")
        self.geometry("760x650")
        self.minsize(640, 540)
        self.configure(bg="#f4f6fa")

        style = ttk.Style(self)
        style.configure("Title.TLabel", font=("Segoe UI", 20, "bold"), foreground="#18243a")
        style.configure("Hint.TLabel", font=("Segoe UI", 10), foreground="#52617a")
        style.configure("Result.TLabel", font=("Consolas", 18, "bold"), foreground="#125b46")
        style.configure("Go.TButton", font=("Segoe UI", 11, "bold"), padding=(16, 9))

        outer = ttk.Frame(self, padding=24)
        outer.pack(fill="both", expand=True)

        ttk.Label(outer, text="Boolean Function Minimizer", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            outer,
            text="Enter the minterms where F = 1. The app returns a readable sum-of-products expression.",
            style="Hint.TLabel",
            wraplength=690,
        ).pack(anchor="w", pady=(5, 20))

        form = ttk.LabelFrame(outer, text="Function input", padding=16)
        form.pack(fill="x")

        row = ttk.Frame(form)
        row.pack(fill="x")
        ttk.Label(row, text="Number of variables:").pack(side="left")
        self.variable_count = tk.StringVar(value="3")
        ttk.Combobox(
            row, textvariable=self.variable_count, values=VARIABLE_OPTIONS,
            state="readonly", width=5,
        ).pack(side="left", padx=(10, 0))

        ttk.Label(form, text="ON-set minterms (comma or space separated):").pack(anchor="w", pady=(15, 5))
        self.minterms_entry = ttk.Entry(form, font=("Consolas", 12))
        self.minterms_entry.pack(fill="x")
        self.minterms_entry.insert(0, "0, 1, 2, 4, 5")
        ttk.Label(
            form,
            text="Example: 0, 1, 2, 4, 5. For 3 variables, valid minterms are 0 through 7.",
            style="Hint.TLabel",
        ).pack(anchor="w", pady=(6, 0))
        ttk.Label(
            form,
            text="Minterm numbers use binary input order: A is the most significant variable.",
            style="Hint.TLabel",
        ).pack(anchor="w", pady=(3, 0))

        vivado_row = ttk.Frame(form)
        vivado_row.pack(fill="x", pady=(15, 0))
        ttk.Label(vivado_row, text="Vivado bin folder:").pack(side="left")
        self.vivado_bin = tk.StringVar(value=os.environ.get("VIVADO_BIN", r"C:\Xilinx\Vivado\2023.2\bin"))
        ttk.Entry(vivado_row, textvariable=self.vivado_bin).pack(side="left", fill="x", expand=True, padx=8)
        ttk.Button(vivado_row, text="Browse", command=self.browse_vivado).pack(side="left")

        self.run_button = ttk.Button(form, text="Run RTL simulation and minimize", style="Go.TButton", command=self.minimize)
        self.run_button.pack(anchor="w", pady=(15, 0))
        self.status = ttk.Label(form, text="The result is checked against the Vivado Verilog implementation.", style="Hint.TLabel")
        self.status.pack(anchor="w", pady=(8, 0))

        result_frame = ttk.LabelFrame(outer, text="Minimized result", padding=16)
        result_frame.pack(fill="both", expand=True, pady=(18, 0))
        self.expression = ttk.Label(result_frame, text="Enter minterms and choose Minimize function.", style="Result.TLabel", wraplength=660)
        self.expression.pack(anchor="w", pady=(0, 10))
        self.details = tk.Text(
            result_frame, height=12, wrap="word", font=("Consolas", 10),
            bg="#fbfcfe", relief="flat", padx=10, pady=8,
        )
        self.details.pack(fill="both", expand=True)
        self.details.configure(state="disabled")

        self.minterms_entry.bind("<Return>", lambda _event: self.minimize())
        self.result_queue = queue.Queue()

    def browse_vivado(self):
        selected = filedialog.askdirectory(title="Select the Vivado bin folder", parent=self)
        if selected:
            self.vivado_bin.set(selected)

    def minimize(self):
        try:
            nvars = int(self.variable_count.get())
            limit = 1 << nvars
            raw = self.minterms_entry.get().replace(",", " ").split()
            minterms = sorted({int(item, 10) for item in raw})
            invalid = [m for m in minterms if m < 0 or m >= limit]
            if invalid:
                raise ValueError(f"Minterms must be between 0 and {limit - 1}; invalid: {invalid}.")
        except ValueError as exc:
            messagebox.showerror("Check the input", str(exc), parent=self)
            return

        vivado_dir = Path(self.vivado_bin.get().strip())
        executable = vivado_dir / "xvlog.bat"
        if not executable.is_file():
            messagebox.showerror(
                "Vivado not found",
                "Choose the Vivado bin folder containing xvlog.bat, xelab.bat, and xsim.bat.",
                parent=self,
            )
            return

        self.run_button.configure(state="disabled")
        self.status.configure(text="Compiling and running the RTL in Vivado...")
        self.expression.configure(text="Simulation running...")
        worker = threading.Thread(
            target=self._simulate_worker,
            args=(nvars, minterms, vivado_dir),
            daemon=True,
        )
        worker.start()
        self.after(100, self._check_simulation)

    def _simulate_worker(self, nvars, minterms, vivado_dir):
        try:
            _primes, cover = solve(minterms, nvars)
            with tempfile.TemporaryDirectory(prefix="qm_user_input_") as temp_name:
                temp_dir = Path(temp_name)
                tb_file = temp_dir / "tb_auto.v"
                tb_file.write_text(gen_tb(minterms, cover, nvars), encoding="utf-8")
                environment = os.environ.copy()
                environment["PATH"] = str(vivado_dir) + os.pathsep + environment.get("PATH", "")
                rtl_files = [
                    Path(__file__).resolve().parent / "qm_core.v",
                    Path(__file__).resolve().parent / "qm_chart.v",
                    Path(__file__).resolve().parent / "qm_top.v",
                    tb_file,
                ]
                log = run_sim(rtl_files, env=environment, cwd=temp_dir)
                self.result_queue.put((nvars, minterms, cover, log))
        except Exception as exc:  # Keep unexpected simulator/setup errors visible in the UI.
            self.result_queue.put((None, None, None, f"Could not run the minimizer: {exc}"))

    def _check_simulation(self):
        try:
            nvars, minterms, cover, log = self.result_queue.get_nowait()
        except queue.Empty:
            self.after(100, self._check_simulation)
            return

        self.run_button.configure(state="normal")
        self.details.configure(state="normal")
        self.details.delete("1.0", "end")
        if nvars is None or "PASS: minterms=" not in log:
            self.expression.configure(text="Simulation did not pass")
            self.status.configure(text="Review the Vivado output below and check the Vivado bin folder.")
            self.details.insert("1.0", log[-12000:])
        else:
            names = VARIABLE_NAMES[:nvars]
            expression = sop_string(cover, names)
            self.expression.configure(text=f"F = {expression}")
            self.status.configure(text="PASS - Vivado RTL output matches the minimizer result.")
            limit = 1 << nvars
            vector = sum(1 << m for m in minterms)
            lines = [
                f"Variables: {', '.join(names)} (A is the most significant bit)",
                f"ON-set minterms: {minterms if minterms else 'none'}",
                f"Truth-table input vector: {limit}'b{vector:0{limit}b}",
                "",
                "Product-term breakdown:",
            ]
            if not cover:
                lines.append("  No product terms: the function is constant 0.")
            else:
                for index, implicant in enumerate(cover, start=1):
                    covered = [m for m in minterms if self._covers(implicant, m)]
                    term = sop_string([implicant], names)
                    lines.append(f"  {index}. {term} covers minterms {covered}")
            lines.extend(["", "Vivado simulation output:", log[-5000:]])
            self.details.insert("1.0", "\n".join(lines))
        self.details.configure(state="disabled")

    @staticmethod
    def _covers(implicant, minterm):
        value, mask = implicant
        return ((minterm ^ value) & ~mask) == 0


if __name__ == "__main__":
    BooleanMinimizerApp().mainloop()
