// Top-level two-stage K-map solver. For N=3, cover has 8 six-bit slots = 48 bits.
module qm_top #(parameter N=3) (
    input wire clk, rst, start,
    input wire [(1<<N)-1:0] minterms,
    output wire done,
    output wire [(2*N*(1<<N))-1:0] cover
);
    // 64 working slots cover N=3 and N=4 comfortably without huge merge scans.
    localparam MAX_PI=(N<=4)?64:(1<<(2*N));
    wire [(2*N*MAX_PI)-1:0] primes;
    wire [((MAX_PI<=1)?1:$clog2(MAX_PI+1))-1:0] prime_count;
    wire core_done, chart_done;
    reg chart_start;
    reg [1:0] state;
    localparam IDLE=0, WAIT_CORE=1, WAIT_CHART=2;

    qm_core #(.N(N),.MAX_TERMS(MAX_PI)) core (
      .clk(clk),.rst(rst),.start(start && state==IDLE),.minterms(minterms),
      .done(core_done),.primes(primes),.prime_count(prime_count));
    qm_chart #(.N(N),.MAX_PI(MAX_PI)) chart (
      .clk(clk),.rst(rst),.start(chart_start),.minterms(minterms),
      .primes(primes),.prime_count(prime_count),.done(chart_done),.cover(cover));
    assign done=chart_done;

    always @(posedge clk) begin
      if (rst) begin state<=IDLE; chart_start<=0; end
      else begin
        chart_start<=0;
        case(state)
          IDLE: if (start) state<=WAIT_CORE;
          WAIT_CORE: if (core_done) begin chart_start<=1; state<=WAIT_CHART; end
          WAIT_CHART: if (chart_done) state<=IDLE;
          default: state<=IDLE;
        endcase
      end
    end
endmodule
