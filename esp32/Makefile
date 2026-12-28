# On a PC, with no ESP32:
#   make -j4 test     everything, with a pretend server. Under a minute
#   make real         a minute of the real server, dot for dot.   SERVER=thinkcentre  FOR=60
SERVER ?= thinkcentre
FOR ?= 60
CXXFLAGS = -std=gnu++17 -Wall -Wextra -g -O1
SRC = $(wildcard src/*.cpp)
ALL = $(SRC) $(wildcard src/*.h) Makefile

test: parts-asan viewer-asan viewer-tsan

# asan finds memory that's misused, and tsan two threads getting in each other's way
build/%-asan: test/%.cpp $(ALL)
	@mkdir -p build
	$(CXX) $(CXXFLAGS) -fsanitize=address,undefined -fno-sanitize-recover=all $< $(SRC) -lz -pthread -o $@
build/%-tsan: test/%.cpp $(ALL)
	@mkdir -p build
	$(CXX) $(CXXFLAGS) -fsanitize=thread $< $(SRC) -lz -pthread -o $@
build/pretend: test/pretend.cpp $(ALL)
	@mkdir -p build
	$(CXX) $(CXXFLAGS) $< $(SRC) -lz -pthread -o $@

parts-asan: build/parts-asan
	build/parts-asan
viewer-asan viewer-tsan: viewer-%: build/pretend-%
	python3 test/test_viewer.py build/pretend-$*
real: build/pretend
	python3 test/test_real.py build/pretend $(SERVER) $(FOR)
clean:
	rm -rf build
.PHONY: test parts-asan viewer-asan viewer-tsan real clean
