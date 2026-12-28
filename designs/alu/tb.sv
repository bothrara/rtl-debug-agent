`include "tb_common.svh"
module tb;
  `TB_BASE
  logic [2:0] op; logic [15:0] a, b, y; logic zero, carry, overflow;
  alu dut(.*);
  logic [15:0] ey; logic ec, ev; int s; int r;
  initial begin
    op = 0; a = 0; b = 0;
    `RESET
    `CHECK("y", y, 16'd0)
    `CHECK("zero", zero, 1'b1)
    for (int i = 0; i < 600; i++) begin
      op = $urandom(seed); a = $urandom(seed); b = $urandom(seed); r = $urandom(seed) % 8;
      if (r == 0) b = a;
      if (r == 1) begin a = 16'h7fff; end
      if (r == 2) begin a = 16'h8000; end
      ec = 0; ev = 0;
      case (op)
        0: begin s = int'(a) + int'(b); ey = s; ec = s > 65535; s = $signed(a) + $signed(b); ev = (s > 32767) || (s < -32768); end
        1: begin ey = a - b; ec = a < b; s = $signed(a) - $signed(b); ev = (s > 32767) || (s < -32768); end
        2: ey = a & b;
        3: ey = a | b;
        4: ey = a ^ b;
        5: ey = a << (b % 16);
        6: ey = a >> (b % 16);
        7: ey = ($signed(a) < $signed(b)) ? 1 : 0;
      endcase
      @(negedge clk);
      `CHECK("y", y, ey)
      `CHECK("zero", zero, (ey == 0))
      `CHECK("carry", carry, ec)
      `CHECK("overflow", overflow, ev)
    end
    `FINISH
  end
endmodule
