`include "tb_common.svh"
module tb;
  `TB_BASE
  logic start, tx, busy, done; logic [7:0] data;
  uart_tx dut(.*);
  logic [9:0] frame;
  initial begin
    start = 0; data = 0;
    `RESET
    for (int i = 0; i < 40; i++) begin
      `CHECK("tx", tx, 1'b1)
      `CHECK("busy", busy, 1'b0)
      data = $urandom(seed); start = 1; frame = {1'b1, data, 1'b0};
      for (int b = 0; b < 10; b++) for (int c = 0; c < 4; c++) begin
        @(negedge clk);
        start = 0; data = $urandom(seed);
        `CHECK("tx", tx, frame[b])
        `CHECK("busy", busy, 1'b1)
        `CHECK("done", done, 1'b0)
      end
      @(negedge clk);
      `CHECK("done", done, 1'b1)
      repeat ($urandom(seed) % 3) begin @(negedge clk); `CHECK("done", done, 1'b0) end
    end
    `FINISH
  end
endmodule
