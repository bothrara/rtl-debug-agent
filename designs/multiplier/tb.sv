`include "tb_common.svh"
module tb;
  `TB_BASE
  logic start, busy, done; logic [7:0] a, b, sa, sb; logic [15:0] p; int n;
  multiplier dut(.*);
  initial begin
    start = 0; a = 0; b = 0;
    `RESET
    `CHECK("p", p, 16'd0)
    for (int i = 0; i < 80; i++) begin
      a = $urandom(seed); b = $urandom(seed); sa = a; sb = b; start = 1;
      @(negedge clk);
      `CHECK("busy", busy, 1'b1)
      start = $urandom(seed); a = $urandom(seed); b = $urandom(seed); n = 0;
      while (!done && n < 20) begin @(negedge clk); start = 0; n++; end
      `CHECK("latency", n, 9)
      `CHECK("p", p, 16'(sa) * 16'(sb))
      `CHECK("busy", busy, 1'b0)
      @(negedge clk);
      `CHECK("done", done, 1'b0)
    end
    `FINISH
  end
endmodule
