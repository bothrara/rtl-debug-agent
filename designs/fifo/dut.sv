module fifo #(parameter W = 8, parameter D = 8) (
  input  logic         clk, rst_n, push, pop,
  input  logic [W-1:0] din,
  output logic [W-1:0] dout,
  output logic         full, empty,
  output logic [3:0]   level
);
  logic [W-1:0] mem [0:D-1];
  logic [3:0] wptr, rptr;
  logic do_push, do_pop;

  assign level   = wptr - rptr;
  assign empty   = (wptr == rptr);
  assign full    = (level == 4'd8);
  assign do_push = push && !full;
  assign do_pop  = pop && !empty;
  assign dout    = mem[rptr[2:0]];

  always_ff @(posedge clk) begin
    if (!rst_n) begin
      wptr <= 4'd0;
      rptr <= 4'd0;
    end else begin
      if (do_push) begin
        mem[wptr[2:0]] <= din;
        wptr <= wptr + 4'd1;
      end
      if (do_pop) begin
        rptr <= rptr + 4'd1;
      end
    end
  end
endmodule
