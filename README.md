# Boolean Function Minimizer

This project accepts a Boolean function as the minterms where its output is 1, minimizes it with the project's Quine-McCluskey implementation, and displays a readable sum-of-products expression. A small desktop app runs each input through the Verilog design in Vivado and checks that the RTL produces the same cover.

## Use the interactive app

Requirements: Windows, Python 3 with Tkinter, and Vivado Simulator.

1. Double-click `run_app.bat` (or run `py -3 app.py` in a terminal).
2. Choose the number of variables (2-4).
3. Enter the ON-set minterms separated by commas or spaces. For example, `0, 1, 2, 4, 5`.
4. Check the Vivado `bin` folder shown in the app. The default is `C:\Xilinx\Vivado\2023.2\bin`; use **Browse** if yours is elsewhere.
5. Click **Run RTL simulation and minimize**. The app compiles and runs the Verilog in a temporary directory, then displays the SOP expression and the minterms covered by each product term. It also shows `PASS` only when the Verilog cover matches the reference solver.

Minterm numbers are the binary input rows, with A as the most significant variable. For three variables, minterm 5 is `ABC = 101`. An empty list represents the constant-zero function.

## Example

For three variables and minterms `0, 1, 2, 4, 5`, the app shows:

```text
F = A'C' + B'
```

The result panel also lists which entered minterms each product term covers, so the packed hexadecimal cover does not need to be decoded by hand.

## Vivado project

The generated Vivado project files are machine-specific and are excluded from Git. To recreate the project after cloning, open a Vivado Tcl Shell in this folder and run:

```tcl
source create_vivado_project.tcl
```

Then open `vivado_project/boolean_verilog/boolean_verilog.xpr` in Vivado. The app is the convenient way to try different inputs without editing the fixed manual testbench.

The project currently uses the placeholder part `xc7a35tcpg236-1`. It is suitable for simulation; set the actual FPGA part before a hardware synthesis flow. The interactive app supports up to four variables, matching the RTL's intended range.

## Command-line reference

`python qm.py` runs the software reference example. `python batch.py` runs randomized RTL comparison cases when Vivado's `bin` directory is on `PATH`.
