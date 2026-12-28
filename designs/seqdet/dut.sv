module seqdet (
  input  logic       clk, rst_n, en, bit_in,
  output logic       hit,
  output logic [7:0] hits
);
  // Detects 1011 with overlap.
  localparam logic [1:0] S0 = 2'd0, S1 = 2'd1, S10 = 2'd2, S101 = 2'd3;
  logic [1:0] state, next_state;
  logic match;

  always_comb begin
    next_state = state;
    match = 1'b0;
    case (state)
      S0:   next_state = bit_in ? S1 : S0;
      S1:   next_state = bit_in ? S1 : S10;
      S10:  next_state = bit_in ? S101 : S0;
      default: begin
        next_state = bit_in ? S1 : S10;
        match = bit_in;
      end
    endcase
  end

  always_ff @(posedge clk) begin
    if (!rst_n) begin
      state <= S0;
      hit <= 1'b0;
      hits <= 8'd0;
    end else begin
      hit <= en && match;
      if (en) begin
        state <= next_state;
        if (match) begin
          hits <= hits + 8'd1;
        end
      end
    end
  end
endmodule
