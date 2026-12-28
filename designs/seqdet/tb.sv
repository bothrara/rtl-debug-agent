`include "tb_common.svh"
module tb;
  `TB_BASE
  logic en, bit_in, hit; logic [7:0] hits;
  seqdet dut(.*);
  logic [3:0] h; logic eh; logic [7:0] en_hits;
  initial begin
    en = 0; bit_in = 0; h = 0; eh = 0; en_hits = 0;
    `RESET
    for (int i = 0; i < 800; i++) begin
      `CHECK("hit", hit, eh)
      `CHECK("hits", hits, en_hits)
      en = ($urandom(seed) % 5) != 0; bit_in = $urandom(seed);
      eh = 0;
      if (en) begin h = {h[2:0], bit_in}; eh = (h == 4'b1011); if (eh) en_hits = en_hits + 1; end
      @(negedge clk);
    end
    `FINISH
  end
endmodule
