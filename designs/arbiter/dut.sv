module arbiter (
  input  logic       clk, rst_n,
  input  logic [3:0] req,
  output logic [3:0] gnt,
  output logic       busy
);
  logic [1:0] last;
  logic [3:0] next_gnt;
  logic [1:0] next_idx;
  logic       found;
  logic [1:0] idx;

  always_comb begin
    next_gnt = 4'b0000;
    next_idx = last;
    found = 1'b0;
    idx = 2'd0;
    for (int i = 1; i <= 4; i++) begin
      idx = last + i[1:0];
      if (!found && req[idx]) begin
        next_gnt[idx] = 1'b1;
        next_idx = idx;
        found = 1'b1;
      end
    end
  end

  always_ff @(posedge clk) begin
    if (!rst_n) begin
      gnt <= 4'b0000;
      last <= 2'd3;
      busy <= 1'b0;
    end else begin
      gnt <= next_gnt;
      busy <= found;
      if (found) begin
        last <= next_idx;
      end
    end
  end
endmodule
