// Mac SE video: syncs, and a 512 x 342 picture read from memory.
//
// The timing numbers are from the 2025 version, which worked on the real CRT
// (Gowin/macse-tang-20k/src/mac_se_timing_generator.v). The memory reads are new:
// the address runs one clock ahead, so every pixel lands in its own place.
//
// Against burn-in, the picture wanders: one pixel every STEP_FRAMES frames, over 9 places
// across and 5 up. Only the picture moves. The syncs never change, because hsync also drives
// the high voltage. It never goes lower than the 2025 version's place, because that one
// already ends on the frame's last line.
module mac_video #(
    parameter STEP_FRAMES = 8192    // 2 min 16 s; all 45 places take 1 h 42 min
) (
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

    localparam LEFT = 4, RIGHT = 4, UP = 4;     // how far it wanders, in pixels

    reg [9:0] left = H_START;       // where the picture starts now
    reg [8:0] top  = V_START;
    reg       going_left = 0, going_down = 0;
    reg [$clog2(STEP_FRAMES + 1)-1:0] waited = 0;
    wire at_side = going_left ? left == H_START - LEFT : left == H_START + RIGHT;
    wire at_end  = going_down ? top == V_START : top == V_START - UP;

    reg [9:0] h = 0;
    reg [8:0] v = 0;
    reg       visible = 0;

    wire last_h  = h == H_TOTAL - 1;
    wire last_v  = v == V_TOTAL - 1;
    wire showing = h >= left && h < left + WIDTH && v >= top && v < top + HEIGHT;

    always @(posedge clk) begin
        h <= last_h ? 10'd0 : h + 10'd1;
        if (last_h) v <= last_v ? 9'd0 : v + 9'd1;

        if (last_h && last_v) begin             // between frames, so a picture never tears
            waited <= waited == STEP_FRAMES - 1 ? 0 : waited + 1'd1;
            if (waited == STEP_FRAMES - 1) begin
                if (!at_side)
                    left <= going_left ? left - 10'd1 : left + 10'd1;
                else begin                      // a row done: next row, back the other way
                    going_left <= !going_left;
                    going_down <= going_down ^ at_end;
                    top <= (going_down ^ at_end) ? top + 9'd1 : top - 9'd1;
                end
            end
        end

        frame_end <= showing && addr == WIDTH * HEIGHT - 1;
        if (showing) addr <= addr == WIDTH * HEIGHT - 1 ? 18'd0 : addr + 18'd1;

        hsync   <= !(h >= H_SYNC_START && h < H_SYNC_START + H_SYNC_LEN);
        vsync   <= !(v < V_SYNC_LEN);
        visible <= showing;
        video   <= !(visible && pixel);
    end
endmodule
