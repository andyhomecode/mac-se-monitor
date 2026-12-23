// The picture wanders against burn-in. Checks, in every place it goes, that all of it is
// there and nothing else is lit, that it moves one pixel at a time, and that the syncs
// never change. Finds the picture from the video pin; doesn't ask the design where it is.
`timescale 1ns/1ps
module wander_tb;
    localparam FRAMES = 100;
    reg clk = 0; always #31.928 clk = !clk;
    wire [17:0] addr; wire frame_end, hsync, vsync, video, old_h, old_v;
    // A picture with all four edges lit, and a pattern inside that no shift matches.
    function lit_at(input integer x, input integer y);
        lit_at = x == 0 || y == 0 || x == 511 || y == 341 || ((x * 7 + y * 13 + x * y) % 11 == 0);
    endfunction
    reg pixel = 0;
    reg want [0:512*342-1];
    integer i;
    initial for (i = 0; i < 512 * 342; i = i + 1) want[i] = lit_at(i % 512, i / 512);
    always @(posedge clk) pixel <= want[addr];
    mac_video #(.STEP_FRAMES(1)) dut (.clk(clk), .addr(addr), .pixel(pixel), .frame_end(frame_end),
                                      .hsync(hsync), .vsync(vsync), .video(video));
    mac_se_timing_generator old (.clk(clk), .hsync(old_h), .vsync(old_v));

    integer at = 0, n = 0, frames = 0, places = 0, wrong = 0, sync_wrong = 0, ends = 0, jumps = 0, outside = 0;
    integer x0 = 0, y0 = 0, was_x = 0, was_y = 0, x, y, found = 0, minx = 999, maxx = 0, miny = 999, maxy = 0;
    reg been [0:1023];
    reg vs_was = 1;
    initial for (i = 0; i < 1024; i = i + 1) been[i] = 0;

    always @(negedge clk) begin
        n = n + 1;
        if (n > 1 && (hsync !== old_h || vsync !== old_v)) sync_wrong = sync_wrong + 1;
        if (vs_was && !vsync) begin
            if (frames > 0) begin
                if (!found) wrong = wrong + 1;
                if (x0 < 181 || x0 > 189 || y0 < 24 || y0 > 28) outside = outside + 1;
                else if (!been[(y0 - 24) * 16 + x0 - 181]) begin
                    been[(y0 - 24) * 16 + x0 - 181] = 1; places = places + 1;
                end
                if (frames > 1 && (x0 - was_x) * (x0 - was_x) + (y0 - was_y) * (y0 - was_y) != 1) jumps = jumps + 1;
                was_x = x0; was_y = y0;
                if (x0 < minx) minx = x0; if (x0 > maxx) maxx = x0;
                if (y0 < miny) miny = y0; if (y0 > maxy) maxy = y0;
            end
            if (frames == FRAMES) begin
                $display("%0d frames, %0d places: x %0d to %0d, y %0d to %0d", FRAMES, places, minx, maxx, miny, maxy);
                $display("wrong pixels: %0d   sync differences: %0d   bad steps: %0d   out of bounds: %0d   frame_end pulses: %0d",
                         wrong, sync_wrong, jumps, outside, ends);
                if (wrong || sync_wrong || jumps || outside || places != 45 || ends != FRAMES) begin $display("FAIL"); $fatal; end
                $display("PASS"); $finish;
            end
            frames = frames + 1; found = 0; x = -1; y = 0;      // video is one clock behind vsync
        end else if (x == 703) begin x = 0; y = y + 1; end
        else x = x + 1;
        vs_was = vsync;
        if (frame_end && frames > 0) ends = ends + 1;
        if (frames > 0 && x >= 0) begin
            if (!found && !video) begin found = 1; x0 = x; y0 = y; at = 0; end     // its top left corner
            if (found && x >= x0 && x < x0 + 512 && y < y0 + 342) begin
                if (video !== !want[at]) wrong = wrong + 1;
                at = at + 1;
            end else if (video !== 1) wrong = wrong + 1;
        end
    end
endmodule
