# make sim     check the video in simulation
# make         build build/happymac.fs for the Tang Nano 20K
# make load    put it on the board until power-off
# make flash   put it on the board for good
OSS ?= $(HOME)/tools/oss-cad-suite/bin
OLD  = ../Gowin/macse-tang-20k/src/mac_se_timing_generator.v
SRC  = src/happymac_top.v src/clock.v src/mac_video.v src/picture_rom.v

build/happymac.fs: $(SRC) src/nano20k.cst src/happymac.bin
	mkdir -p build
	$(OSS)/yosys -q -l build/synth.log -p "read_verilog $(SRC); synth_gowin -family gw2a -top happymac_top -json build/happymac.json; stat"
	$(OSS)/nextpnr-himbaechel -q -l build/pnr.log --json build/happymac.json --write build/pnr.json \
	  --device GW2AR-LV18QN88C8/I7 --vopt family=GW2A-18C --vopt cst=src/nano20k.cst --freq 16
	$(OSS)/gowin_pack -d GW2A-18C -o $@ build/pnr.json

# The second one is 26 million clocks, so it's compiled with Verilator instead (needs g++).
sim: sim-video sim-wander

sim-video:
	mkdir -p build
	$(OSS)/iverilog -g2012 -o build/mac_video_tb sim/mac_video_tb.v src/mac_video.v src/picture_rom.v $(OLD)
	$(OSS)/vvp build/mac_video_tb

sim-wander:
	mkdir -p build
	$(OSS)/verilator --binary --timing -O3 -Wno-fatal -Wno-lint -Wno-style --top-module wander_tb \
	  --Mdir build/wander -o wander_tb sim/wander_tb.v src/mac_video.v $(OLD) > build/wander.log 2>&1 || (cat build/wander.log; false)
	build/wander/wander_tb

load: build/happymac.fs
	$(OSS)/openFPGALoader -b tangnano20k $<

flash: build/happymac.fs
	$(OSS)/openFPGALoader -b tangnano20k -f $<

clean:
	rm -rf build
.PHONY: sim sim-video sim-wander load flash clean
