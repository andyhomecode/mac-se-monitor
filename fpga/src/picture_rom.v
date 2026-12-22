// The Happy Mac, by Susan Kare. One bit per pixel, 1 = lit.
module picture_rom (
    input  wire        clk,
    input  wire [17:0] addr,
    output reg         pixel = 0
);
    reg mem [0:512*342-1];
    initial $readmemb("src/happymac.bin", mem);
    always @(posedge clk) pixel <= mem[addr];
endmodule
