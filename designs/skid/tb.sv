`include "tb_common.svh"
module tb;
  `TB_BASE
  logic in_valid, in_ready, out_valid, out_ready; logic [7:0] in_data, out_data;
  skid dut(.*);
  logic [7:0] q [0:1023]; int head, tail; logic stalled; logic [7:0] held;
  always @(posedge clk) if (rst_n) begin
    if (in_valid && in_ready) begin q[tail] = in_data; tail++; end
    if (out_valid && out_ready) begin
      if (head >= tail) begin `CHECK("out_valid", out_valid, 1'b0) end
      else begin `CHECK("out_data", out_data, q[head]) end
      head++;
    end
  end
  initial begin
    head = 0; tail = 0; in_valid = 0; out_ready = 0; in_data = 0; stalled = 0; held = 0;
    `RESET
    for (int i = 0; i < 600; i++) begin
      if (stalled) begin `CHECK("out_valid", out_valid, 1'b1) `CHECK("out_data", out_data, held) end
      `CHECK("in_ready", in_ready, ((tail - head) < 2))
      `CHECK("out_valid", out_valid, ((tail - head) > 0))
      in_valid = ($urandom(seed) % 100) < 65; in_data = $urandom(seed);
      out_ready = ($urandom(seed) % 100) < 55;
      stalled = out_valid && !out_ready; held = out_data;
      @(negedge clk);
    end
    `FINISH
  end
endmodule
