// First thing to run on the Tang Nano 20K: just the Happy Mac, no ESP32.
module happymac_top (
    input  wire clk27,
    output wire mac_video, mac_hsync, mac_vsync,
    output wire led_alive,      // blinks about once a second
    output wire led_locked      // on when the clock is good
);
    wire clk, locked, pixel, frame_end;
    wire [17:0] addr;

    clock       clock_i (.clk27(clk27), .pixel_clk(clk), .locked(locked));
    picture_rom rom_i   (.clk(clk), .addr(addr), .pixel(pixel));
    mac_video   video_i (.clk(clk), .addr(addr), .pixel(pixel), .frame_end(frame_end),
                         .hsync(mac_hsync), .vsync(mac_vsync), .video(mac_video));

    reg [5:0] frames = 0;
    always @(posedge clk) if (frame_end) frames <= frames + 6'd1;
    assign led_alive  = frames[5];
    assign led_locked = !locked;        // the Nano's LEDs light when low
endmodule
