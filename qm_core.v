// Stage 1: iterative Quine-McCluskey merging.
// A term is {mask[N-1:0], value[N-1:0]}; mask bit 1 means don't-care.
module qm_core #(parameter N=3, parameter MAX_TERMS=((N<=4)?64:(1<<(2*N)))) (
    input wire clk, rst, start,
    input wire [(1<<N)-1:0] minterms,
    output reg done,
    output reg [(2*N*MAX_TERMS)-1:0] primes,
    output reg [((MAX_TERMS<=1)?1:$clog2(MAX_TERMS+1))-1:0] prime_count
);
    localparam M=(1<<N);
    localparam CW=(MAX_TERMS<=1)?1:$clog2(MAX_TERMS+1);
    localparam IDLE=0, LOAD=1, MERGE=2, FINISH=3;
    reg [1:0] state;
    reg [N-1:0] val [0:MAX_TERMS-1];
    reg [N-1:0] mask [0:MAX_TERMS-1];
    reg [N-1:0] next_val [0:MAX_TERMS-1];
    reg [N-1:0] next_mask [0:MAX_TERMS-1];
    reg used [0:MAX_TERMS-1];
    reg [CW-1:0] count, next_count;
    reg [CW-1:0] i, j, k;
    reg [N-1:0] diff;
    reg merged_any;
    integer a,b,c;
    reg duplicate;
    integer pcount;

    always @(posedge clk) begin
      if (rst) begin
        state <= IDLE; done <= 0; primes <= 0; prime_count <= 0;
        count <= 0; merged_any <= 0;
        for (a=0;a<MAX_TERMS;a=a+1) begin
          val[a]<=0; mask[a]<=0; next_val[a]<=0; next_mask[a]<=0; used[a]<=0;
        end
      end else begin
        done <= 0;
        case (state)
          IDLE: if (start) begin
            primes<=0; prime_count<=0; count<=0; i<=0;
            state<=LOAD;
          end
          // Load one asserted minterm per cycle into the working set.
          LOAD: begin
            if (i < M) begin
              if (minterms[i]) begin val[count]<=i; mask[count]<=0; count<=count+1'b1; end
              i<=i+1'b1;
            end else begin i<=0; state<=MERGE; end
          end
          // Combinational pair scan is captured as a new set each merge cycle.
          MERGE: begin
            for (a=0;a<MAX_TERMS;a=a+1) used[a]=0;
            for (a=0;a<MAX_TERMS;a=a+1) begin next_val[a]=0; next_mask[a]=0; end
            next_count=0; merged_any=0;
            for (a=0;a<MAX_TERMS;a=a+1) begin
              for (b=a+1;b<MAX_TERMS;b=b+1) begin
                diff=(val[a]^val[b]) & ~(mask[a]|mask[b]);
                if (a<count && b<count && mask[a]==mask[b] && diff!=0 && ((diff & (diff-1'b1))==0)) begin
                  used[a]=1; used[b]=1; merged_any=1;
                  duplicate=0;
                  for (c=0;c<MAX_TERMS;c=c+1)
                    if (c<next_count && next_val[c]==(val[a]&~diff) && next_mask[c]==(mask[a]|diff)) duplicate=1;
                  if (!duplicate && next_count<MAX_TERMS) begin
                    next_val[next_count]=val[a]&~diff; next_mask[next_count]=mask[a]|diff; next_count=next_count+1'b1;
                  end
                end
              end
            end
            // Terms that did not combine are prime implicants; retain unique entries.
            pcount=prime_count;
            for (a=0;a<MAX_TERMS;a=a+1) begin
              if (a<count && !used[a]) begin
                duplicate=0;
                for (c=0;c<MAX_TERMS;c=c+1)
                  if (c<prime_count && primes[c*(2*N)+:N]==val[a] && primes[c*(2*N)+N+:N]==mask[a]) duplicate=1;
                if (!duplicate && pcount<MAX_TERMS) begin
                  primes[pcount*(2*N)+:N] <= val[a];
                  primes[pcount*(2*N)+N+:N] <= mask[a];
                  pcount=pcount+1;
                end
              end
            end
            prime_count<=pcount;
            if (merged_any) begin
              for (a=0;a<MAX_TERMS;a=a+1) begin val[a]<=next_val[a]; mask[a]<=next_mask[a]; end
              count<=next_count;
            end else state<=FINISH;
          end
          FINISH: begin done<=1; state<=IDLE; end
          default: state<=IDLE;
        endcase
      end
    end
endmodule
