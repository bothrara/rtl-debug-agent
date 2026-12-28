module alu (
  input  logic        clk, rst_n,
  input  logic [2:0]  op,
  input  logic [15:0] a, b,
  output logic [15:0] y,
  output logic        zero, carry, overflow
);
  logic [16:0] sum, diff;
  logic [15:0] res;
  logic c, v;

  assign sum  = {1'b0, a} + {1'b0, b};
  assign diff = {1'b0, a} - {1'b0, b};

  always_comb begin
    c = 1'b0;
    v = 1'b0;
    case (op)
      3'd0: begin
        res = sum[15:0];
        c = sum[16];
        v = (a[15] == b[15]) && (sum[15] != a[15]);
      end
      3'd1: begin
        res = diff[15:0];
        c = diff[16];
        v = (a[15] != b[15]) && (diff[15] != a[15]);
      end
      3'd2: res = a & b;
      3'd3: res = a | b;
      3'd4: res = a ^ b;
      3'd5: res = a << b[3:0];
      3'd6: res = a >> b[3:0];
      default: res = {15'd0, ($signed(a) < $signed(b))};
    endcase
  end

  always_ff @(posedge clk) begin
    if (!rst_n) begin
      y <= 16'd0;
      zero <= 1'b1;
      carry <= 1'b0;
      overflow <= 1'b0;
    end else begin
      y <= res;
      zero <= (res == 16'd0);
      carry <= c;
      overflow <= v;
    end
  end
endmodule
