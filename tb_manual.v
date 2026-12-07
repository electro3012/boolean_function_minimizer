module tb_manual;
  reg clk=0, rst=1, start=0;
  reg [7:0] minterms=8'b00110111; // bit indices 0,1,2,4,5 are ON
  wire done;
  wire [47:0] cover;
  qm_top #(.N(3)) dut(.clk(clk),.rst(rst),.start(start),
    .minterms(minterms),.done(done),.cover(cover));
  always #5 clk=~clk;
  initial begin
    @(posedge clk); rst<=0;
    @(posedge clk); start<=1;
    @(posedge clk); start<=0;
    wait(done);
    // A'C'=(value 000, mask 010) -> {010,000} = 6'h10.
    // B'=(value 000, mask 101) -> {101,000} = 6'h28, shifted 6 bits.
    // Thus 0x10 + (0x28 << 6) = 0xA10; remaining slots are zero.
    if (cover !== 48'h000000000A10)
      $fatal(1,"MISMATCH got %h expected 000000000A10",cover);
    $display("PASS manual: minterms=%b cover=%h",minterms,cover);
    $finish;
  end
  initial begin #100000; $fatal(1,"TIMEOUT waiting for done"); end
endmodule
