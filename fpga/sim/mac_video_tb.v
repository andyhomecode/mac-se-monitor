// Finds every pixel by counting clocks from vsync, as the CRT would, and compares it with
// the picture. Also checks the syncs, clock by clock, against the 2025 version.
`timescale 1ns/1ps
module mac_video_tb;
    reg clk = 0; always #31.928 clk = !clk;
    wire [17:0] addr; wire pixel, frame_end, hsync, vsync, video, old_h, old_v;
    picture_rom rom (.clk(clk), .addr(addr), .pixel(pixel));
    mac_video   dut (.clk(clk), .addr(addr), .pixel(pixel), .frame_end(frame_end),
                     .hsync(hsync), .vsync(vsync), .video(video));
    mac_se_timing_generator old (.clk(clk), .hsync(old_h), .vsync(old_v));

    reg want [0:512*342-1];
    integer t = -1, x, y, wrong = 0, sync_wrong = 0, lit = 0, frames = 0, ends = 0, n = 0;
    reg vs_was = 1;
    real t0, t1;
    initial $readmemb("src/happymac.bin", want);

    always @(negedge clk) begin
        n = n + 1;
        if (n > 1 && (hsync !== old_h || vsync !== old_v)) sync_wrong = sync_wrong + 1;
        if (vs_was && !vsync) begin
            if (frames == 1) t0 = $realtime;
            if (frames == 2) begin
                t1 = $realtime;
                $display("frame %.3f ms = %.2f Hz, %0d lit pixels", (t1 - t0) / 1e6, 1e9 / (t1 - t0), lit);
                $display("wrong pixels: %0d   sync differences: %0d   frame_end pulses: %0d", wrong, sync_wrong, ends);
                if (wrong || sync_wrong || ends != 2 || lit == 0) begin $display("FAIL"); $fatal; end
                $display("PASS"); $finish;
            end
            frames = frames + 1; t = 0;
        end else if (t >= 0) t = t + 1;
        vs_was = vsync;
        if (frame_end) ends = ends + 1;
        if (frames == 2) begin
            x = (t - 1) % 704 - 185; y = (t - 1) / 704 - 28;
            if (t >= 1 && x >= 0 && x < 512 && y >= 0 && y < 342) begin
                if (video !== !want[y * 512 + x]) wrong = wrong + 1;
                if (!video) lit = lit + 1;
            end else if (video !== 1) wrong = wrong + 1;    // black outside the picture
        end
    end
endmodule
