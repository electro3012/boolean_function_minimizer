"""Generate a self-checking Vivado testbench for one minterm vector."""


def pack_cover(cover, nvars):
    """Pack slots little-slot-first: each slot is {mask[N-1:0], value[N-1:0]}."""
    packed = 0
    for index, (value, mask) in enumerate(cover):
        packed |= (value | (mask << nvars)) << (index * 2 * nvars)
    return packed


def gen_tb(minterms, expected_cover, nvars):
    width = 1 << nvars
    vector = sum(1 << m for m in minterms)
    cover_width = 2 * nvars * width
    digits = (cover_width + 3) // 4
    return f'''module tb_auto;
  reg clk=0, rst=1, start=0;
  reg [{width-1}:0] minterms = {width}'b{vector:0{width}b};
  wire done; wire [{cover_width-1}:0] cover;
  qm_top #(.N({nvars})) dut(.clk(clk),.rst(rst),.start(start),
             .minterms(minterms),.done(done),.cover(cover));
  always #5 clk = ~clk;
  initial begin
    @(posedge clk); rst <= 0;
    @(posedge clk); start <= 1;
    @(posedge clk); start <= 0;
    wait(done);
    if (cover !== {cover_width}'h{pack_cover(expected_cover,nvars):0{digits}X})
      $fatal(1, "MISMATCH got %h expected %h", cover, {cover_width}'h{pack_cover(expected_cover,nvars):0{digits}X});
    $display("PASS: minterms=%b cover=%h", minterms, cover);
    $finish;
  end
  initial begin #100000; $fatal(1, "TIMEOUT waiting for done"); end
endmodule
'''


if __name__ == "__main__":
    from qm import solve
    m = [0, 1, 2, 4, 5]
    _, c = solve(m, 3)
    print(gen_tb(m, c, 3))
