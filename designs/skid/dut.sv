module skid #(parameter W = 8) (
  input  logic         clk, rst_n,
  input  logic         in_valid,
  output logic         in_ready,
  input  logic [W-1:0] in_data,
  output logic         out_valid,
  input  logic         out_ready,
  output logic [W-1:0] out_data
);
  logic         skid_valid;
  logic [W-1:0] skid_data;

  assign in_ready = !skid_valid;

  always_ff @(posedge clk) begin
    if (!rst_n) begin
      out_valid <= 1'b0;
      skid_valid <= 1'b0;
      out_data <= '0;
      skid_data <= '0;
    end else begin
      if (out_ready || !out_valid) begin
        if (skid_valid) begin
          out_data <= skid_data;
          out_valid <= 1'b1;
          skid_valid <= 1'b0;
        end else begin
          out_data <= in_data;
          out_valid <= in_valid;
        end
      end else if (in_valid && in_ready) begin
        skid_data <= in_data;
        skid_valid <= 1'b1;
      end
    end
  end
endmodule
