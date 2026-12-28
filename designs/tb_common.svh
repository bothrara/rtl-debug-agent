`define TB_BASE \
  logic clk, rst_n; int seed, errors; string vcd; \
  initial clk = 0; \
  always #5 clk = ~clk; \
  initial begin \
    errors = 0; \
    if (!$value$plusargs("seed=%d", seed)) seed = 1; \
    if ($value$plusargs("vcd=%s", vcd)) begin $dumpfile(vcd); $dumpvars(0, tb); end \
  end \
  initial begin #2000000; $display("ERROR t=%0t signal=timeout expected=done got=hang", $time); $display("RESULT FAIL"); $finish; end
`define RESET \
  #1; rst_n = 0; repeat (3) @(negedge clk); rst_n = 1;
`define CHECK(name, got, exp) \
  if ((got) !== (exp)) begin errors++; \
    if (errors <= 12) $display("ERROR t=%0t signal=%s expected=%0h got=%0h", $time, name, exp, got); end
`define FINISH \
  if (errors == 0) $display("RESULT PASS"); else $display("RESULT FAIL errors=%0d", errors); \
  $finish;
