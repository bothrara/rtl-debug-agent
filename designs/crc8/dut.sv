module crc8 (
  input  logic       clk, rst_n, init, valid,
  input  logic [7:0] data,
  output logic [7:0] crc,
  output logic [7:0] count
);
  logic [7:0] next_crc;

  always_comb begin
    next_crc = crc ^ data;
    for (int i = 0; i < 8; i++) begin
      if (next_crc[7]) begin
        next_crc = (next_crc << 1) ^ 8'h07;
      end else begin
        next_crc = next_crc << 1;
      end
    end
  end

  always_ff @(posedge clk) begin
    if (!rst_n || init) begin
      crc <= 8'h00;
      count <= 8'd0;
    end else if (valid) begin
      crc <= next_crc;
      count <= count + 8'd1;
    end
  end
endmodule
