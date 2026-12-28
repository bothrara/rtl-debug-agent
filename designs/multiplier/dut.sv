module multiplier (
  input  logic        clk, rst_n, start,
  input  logic [7:0]  a, b,
  output logic [15:0] p,
  output logic        busy, done
);
  logic [15:0] acc, mcand;
  logic [7:0]  mplier;
  logic [3:0]  cnt;

  always_ff @(posedge clk) begin
    if (!rst_n) begin
      acc <= 16'd0;
      mcand <= 16'd0;
      mplier <= 8'd0;
      cnt <= 4'd0;
      busy <= 1'b0;
      done <= 1'b0;
      p <= 16'd0;
    end else begin
      done <= 1'b0;
      if (start && !busy) begin
        acc <= 16'd0;
        mcand <= {8'd0, a};
        mplier <= b;
        cnt <= 4'd0;
        busy <= 1'b1;
      end else if (busy) begin
        if (cnt == 4'd8) begin
          p <= acc;
          done <= 1'b1;
          busy <= 1'b0;
        end else begin
          if (mplier[0]) begin
            acc <= acc + mcand;
          end
          mcand <= mcand << 1;
          mplier <= mplier >> 1;
          cnt <= cnt + 4'd1;
        end
      end
    end
  end
endmodule
