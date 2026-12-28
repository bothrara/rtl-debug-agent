module uart_tx #(parameter DIV = 4) (
  input  logic       clk, rst_n, start,
  input  logic [7:0] data,
  output logic       tx, busy, done
);
  localparam logic [1:0] IDLE = 2'd0, START = 2'd1, DATA = 2'd2, STOP = 2'd3;
  logic [1:0] state;
  logic [7:0] shreg;
  logic [2:0] bitcnt;
  logic [3:0] baud;
  logic       tick;

  assign tick = (baud == DIV - 1);
  assign busy = (state != IDLE);

  always_ff @(posedge clk) begin
    if (!rst_n) begin
      state <= IDLE;
      tx <= 1'b1;
      done <= 1'b0;
      baud <= 4'd0;
      bitcnt <= 3'd0;
      shreg <= 8'd0;
    end else begin
      done <= 1'b0;
      if (state == IDLE || tick) begin
        baud <= 4'd0;
      end else begin
        baud <= baud + 4'd1;
      end
      case (state)
        IDLE: begin
          tx <= 1'b1;
          if (start) begin
            shreg <= data;
            state <= START;
            tx <= 1'b0;
          end
        end
        START: if (tick) begin
          state <= DATA;
          bitcnt <= 3'd0;
          tx <= shreg[0];
        end
        DATA: if (tick) begin
          shreg <= shreg >> 1;
          if (bitcnt == 3'd7) begin
            state <= STOP;
            tx <= 1'b1;
          end else begin
            bitcnt <= bitcnt + 3'd1;
            tx <= shreg[1];
          end
        end
        default: if (tick) begin
          state <= IDLE;
          done <= 1'b1;
        end
      endcase
    end
  end
endmodule
