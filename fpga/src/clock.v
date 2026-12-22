// Mac pixel clock from the Nano's 27 MHz crystal.
// 27 * 29 / 5 = 156.6 MHz, then / 10 = 15.66 MHz. A real Mac is 15.6672, 0.05% faster.
module clock (
    input  wire clk27,
    output wire pixel_clk,
    output wire locked
);
    rPLL #(
        .FCLKIN("27"), .DEVICE("GW2AR-18C"),
        .DYN_IDIV_SEL("false"),  .IDIV_SEL(4),     // divide by 5
        .DYN_FBDIV_SEL("false"), .FBDIV_SEL(28),   // multiply by 29
        .DYN_ODIV_SEL("false"),  .ODIV_SEL(4),     // VCO at 626.4 MHz
        .DYN_SDIV_SEL(10),                         // CLKOUTD = CLKOUT / 10
        .PSDA_SEL("0000"), .DUTYDA_SEL("1000"), .DYN_DA_EN("false"),
        .CLKFB_SEL("internal"), .CLKOUTD_SRC("CLKOUT")
    ) pll (
        .CLKIN(clk27), .CLKFB(1'b0), .RESET(1'b0), .RESET_P(1'b0),
        .FBDSEL(6'b0), .IDSEL(6'b0), .ODSEL(6'b0),
        .PSDA(4'b0), .DUTYDA(4'b0), .FDLY(4'b0),
        .CLKOUT(), .CLKOUTP(), .CLKOUTD(pixel_clk), .CLKOUTD3(), .LOCK(locked)
    );
endmodule
