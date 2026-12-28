`include "tb_common.svh"
module tb;
  `TB_BASE
  logic init, valid; logic [7:0] data, crc, count;
  crc8 dut(.*);
  logic [7:0] table_ [0:255]; logic [7:0] ec, en, v;
  initial begin
    for (int i = 0; i < 256; i++) begin v = i; for (int k = 0; k < 8; k++) v = v[7] ? ((v << 1) ^ 8'h07) : (v << 1); table_[i] = v; end
    init = 0; valid = 0; data = 0; ec = 0; en = 0;
    `RESET
    for (int i = 0; i < 400; i++) begin
      `CHECK("crc", crc, ec)
      `CHECK("count", count, en)
      init = ($urandom(seed) % 40) == 0; valid = ($urandom(seed) % 4) != 0; data = $urandom(seed);
      if (init) begin ec = 0; en = 0; end else if (valid) begin ec = table_[ec ^ data]; en = en + 1; end
      @(negedge clk);
    end
    `FINISH
  end
endmodule
