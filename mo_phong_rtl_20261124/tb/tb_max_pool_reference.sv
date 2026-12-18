`timescale 1ns/1ps
// Educational Max Pool reference only. The deployed CNN uses average pooling.
module max_pool_reference(input wire clk,input wire valid_in,
 input wire signed [7:0] a,b,c,d,
 output reg valid_out=0,output reg signed [7:0] maximum=0);
 wire signed [7:0] ab=(a>b)?a:b,cd=(c>d)?c:d;
 always @(posedge clk)begin valid_out<=valid_in;if(valid_in)maximum<=(ab>cd)?ab:cd;end
endmodule
module tb_max_pool_reference;
 reg clk=0,valid_in=0;always #10 clk=~clk;
 reg signed [7:0] a=0,b=0,c=0,d=0;
 wire valid_out;wire signed [7:0] maximum;
 max_pool_reference reference_only(clk,valid_in,a,b,c,d,valid_out,maximum);
 integer i,expected,checked=0;reg [31:0] seed=32'h13579bdf;
 function automatic [31:0] random_step(input [31:0] x);reg[31:0] y;begin y=x^(x<<13);y=y^(y>>17);random_step=y^(y<<5);end endfunction
 initial begin
  repeat(3)@(negedge clk);
  for(i=0;i<256;i=i+1)begin
   seed=random_step(seed);a=seed[7:0];b=seed[15:8];c=seed[23:16];d=seed[31:24];valid_in=1;
   if(i==0)begin a=-128;b=-127;c=-126;d=-125;end
   if(i==1)begin a=127;b=-128;c=0;d=126;end
   if(i==2)begin a=0;b=0;c=0;d=0;end
   expected=$signed(a);if($signed(b)>expected)expected=$signed(b);if($signed(c)>expected)expected=$signed(c);if($signed(d)>expected)expected=$signed(d);
   @(posedge clk);#1;if(!valid_out || $signed(maximum)!==expected)$fatal(1,"MAX_POOL_REFERENCE_FAIL case=%0d",i);checked=checked+1;
   @(negedge clk);valid_in=0;@(posedge clk);#1;if(valid_out)$fatal(1,"INVALID_VALID_PIPELINE");@(negedge clk);
  end
  $display("MAX_POOL_REFERENCE_PASS cases=%0d integrated_in_current_cnn=0",checked);$finish;
 end
endmodule
