`include "tb_common.svh"
module tb;
  `TB_BASE
  logic push, pop, full, empty; logic [7:0] din, dout; logic [3:0] level;
  fifo dut(.*);
  logic [7:0] q [0:63]; int head, tail, cnt;
  initial begin
    head = 0; tail = 0; push = 0; pop = 0; din = 0;
    `RESET
    for (int i = 0; i < 400; i++) begin
      @(negedge clk);
      cnt = tail - head;
      `CHECK("level", level, cnt)
      `CHECK("empty", empty, (cnt == 0))
      `CHECK("full", full, (cnt == 8))
      if (cnt > 0) `CHECK("dout", dout, q[head % 64])
      push = ($urandom(seed) % 100) < ((i / 50) % 2 ? 30 : 75);
      pop  = ($urandom(seed) % 100) < ((i / 50) % 2 ? 75 : 30);
      din  = $urandom(seed);
      if (push && cnt < 8) begin q[tail % 64] = din; tail++; end
      if (pop && cnt > 0) head++;
    end
    `FINISH
  end
endmodule
