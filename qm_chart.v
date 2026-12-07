// Stage 2: select essential implicants, then greedily cover remaining minterms.
// Output slots are sorted by (value, mask), with value in low N bits and mask
// in high N bits. Unused slots are zero.
module qm_chart #(parameter N=3, parameter MAX_PI=(1<<(2*N))) (
    input wire clk, rst, start,
    input wire [(1<<N)-1:0] minterms,
    input wire [(2*N*MAX_PI)-1:0] primes,
    input wire [((MAX_PI<=1)?1:$clog2(MAX_PI+1))-1:0] prime_count,
    output reg done,
    output reg [(2*N*(1<<N))-1:0] cover
);
    localparam M=(1<<N);
    localparam IDLE=0, ESSENTIAL=1, GREEDY=2, FINISH=3;
    reg [1:0] state;
    reg [MAX_PI-1:0] selected;
    reg [M-1:0] covered;
    integer m,p,q,b,best,gain,best_gain,owners,owner,slot;
    reg [M-1:0] work_covered;
    reg [((2*N*M)-1):0] packed_work;
    reg seen;

    function hit;
      input integer pi_index;
      input integer minterm;
      reg [N-1:0] v, mask;
      begin
        v=primes[pi_index*(2*N)+:N];
        mask=primes[pi_index*(2*N)+N+:N];
        hit=(((minterm ^ v) & ~mask)==0);
      end
    endfunction

    always @(posedge clk) begin
      if (rst) begin
        state<=IDLE; done<=0; cover<=0; selected<=0; covered<=0;
      end else begin
        done<=0;
        case(state)
          IDLE: if (start) begin selected<=0; covered<=0; cover<=0; state<=ESSENTIAL; end
          ESSENTIAL: begin
            // An implicant is essential when it alone covers any on-set minterm.
            for (p=0;p<MAX_PI;p=p+1) selected[p]=0;
            for (m=0;m<M;m=m+1) if (minterms[m]) begin
              owners=0; owner=0;
              for (p=0;p<MAX_PI;p=p+1)
                if (p<prime_count && hit(p,m)) begin owners=owners+1; owner=p; end
              if (owners==1) selected[owner]=1;
            end
            work_covered=0;
            for (m=0;m<M;m=m+1) if (minterms[m])
              for (p=0;p<MAX_PI;p=p+1)
                if (p<prime_count && selected[p] && hit(p,m)) work_covered[m]=1;
            covered<=work_covered;
            state<=GREEDY;
          end
          GREEDY: begin
            if ((covered & minterms)==minterms) state<=FINISH;
            else begin
              best=-1; best_gain=0;
              for (p=0;p<MAX_PI;p=p+1) if (p<prime_count && !selected[p]) begin
                gain=0;
                for (m=0;m<M;m=m+1)
                  if (minterms[m] && !covered[m] && hit(p,m)) gain=gain+1;
                // Strict greater-than keeps the earliest PI on a tie.
                if (gain>best_gain || (gain==best_gain && gain>0 && best>=0 &&
                    ((primes[p*(2*N)+:N] < primes[best*(2*N)+:N]) ||
                     (primes[p*(2*N)+:N] == primes[best*(2*N)+:N] &&
                      primes[p*(2*N)+N+:N] < primes[best*(2*N)+N+:N])))) begin
                  best_gain=gain; best=p;
                end
              end
              if (best>=0) begin
                selected[best]<=1;
                work_covered=covered;
                for (m=0;m<M;m=m+1) if (minterms[m] && hit(best,m)) work_covered[m]=1;
                covered<=work_covered;
              end else state<=FINISH;
            end
          end
          FINISH: begin
            // Emit selected terms in a deterministic order matching Python sort.
            packed_work=0; slot=0;
            for (q=0;q<M;q=q+1) begin // q is candidate value
              for (b=0;b<M;b=b+1) begin // b is candidate mask
                seen=0;
                for (p=0;p<MAX_PI;p=p+1)
                  if (p<prime_count && selected[p] &&
                      primes[p*(2*N)+:N]==q && primes[p*(2*N)+N+:N]==b) seen=1;
                if (seen && slot<M) begin
                  packed_work[slot*(2*N)+:N]=q;
                  packed_work[slot*(2*N)+N+:N]=b;
                  slot=slot+1;
                end
              end
            end
            cover<=packed_work; done<=1; state<=IDLE;
          end
          default: state<=IDLE;
        endcase
      end
    end
endmodule
