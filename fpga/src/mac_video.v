// Mac SE video: syncs, and a 512 x 342 picture read from memory.
//
// The timing numbers are from the 2025 version, which worked on the real CRT
// (Gowin/macse-tang-20k/src/mac_se_timing_generator.v). The memory reads are new:
// the address runs one clock ahead, so every pixel lands in its own place.
module mac_video (
    input  wire        clk,         // 15.66 MHz
    output reg  [17:0] addr = 0,    // pixel to read, 0 = top left
    input  wire        pixel,       // that pixel, one clock later. 1 = lit
    output reg         frame_end = 0,  // one clock, after the last visible pixel is read
    output reg         hsync = 1,   // low during the pulse
    output reg         vsync = 1,   // low during the pulse
    output reg         video = 1    // low = lit
);
    localparam H_TOTAL = 704, H_SYNC_START = 14, H_SYNC_LEN = 228, H_START = 185, WIDTH  = 512;
    localparam V_TOTAL = 370, V_SYNC_LEN   = 4,                    V_START = 28,  HEIGHT = 342;

    reg [9:0] h = 0;
    reg [8:0] v = 0;
    reg       visible = 0;

    wire last_h  = h == H_TOTAL - 1;
    wire last_v  = v == V_TOTAL - 1;
    wire showing = h >= H_START && h < H_START + WIDTH && v >= V_START && v < V_START + HEIGHT;

    always @(posedge clk) begin
        h <= last_h ? 10'd0 : h + 10'd1;
        if (last_h) v <= last_v ? 9'd0 : v + 9'd1;

        frame_end <= showing && addr == WIDTH * HEIGHT - 1;
        if (showing) addr <= addr == WIDTH * HEIGHT - 1 ? 18'd0 : addr + 18'd1;

        hsync   <= !(h >= H_SYNC_START && h < H_SYNC_START + H_SYNC_LEN);
        vsync   <= !(v < V_SYNC_LEN);
        visible <= showing;
        video   <= !(visible && pixel);
    end
endmodule
