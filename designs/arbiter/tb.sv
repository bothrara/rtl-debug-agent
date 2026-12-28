`include "tb_common.svh"
module tb;
  `TB_BASE
  logic [3:0] req, gnt; logic busy;
  arbiter dut(.*);
  int lastw, w; logic [3:0] eg;
  initial begin
    req = 0; lastw = 3;
    `RESET
    `CHECK("gnt", gnt, 4'd0)
    `CHECK("busy", busy, 1'b0)
    for (int i = 0; i < 400; i++) begin
      req = $urandom(seed); if (i % 7 == 0) req = 4'hf; if (i % 11 == 0) req = 0;
      eg = 0; w = -1;
      for (int k = 1; k <= 4; k++) if (w < 0 && req[(lastw + k) % 4]) w = (lastw + k) % 4;
      if (w >= 0) begin eg[w] = 1; lastw = w; end
      @(negedge clk);
      `CHECK("gnt", gnt, eg)
      `CHECK("busy", busy, (eg != 0))
    end
    `FINISH
  end
endmodule
