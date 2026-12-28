# PC tests and simulator flight for the Revision K bridge. Run in WSL Ubuntu or Linux,
# from software/EmberK, after one "bash sim/setup.sh".
#   make test    unit tests of bridge.h with a scripted flight controller
#   make sim     flies bridge.h against ArduCopter SITL (about 4 minutes)
SITL    ?= $(HOME)/ember-sitl
BUILD   ?= $(SITL)/build
CXXFLAGS = -std=c++17 -O1 -Wall -Wextra -I. -isystem $(SITL)/MAVLink

test:
	@mkdir -p $(BUILD)
	g++ $(CXXFLAGS) tests/bridge_test.cpp -o $(BUILD)/bridge_test
	$(BUILD)/bridge_test

sim:
	@mkdir -p $(BUILD)
	g++ $(CXXFLAGS) sim/sitl_bridge.cpp -o $(BUILD)/sitl_bridge
	EMBER_SITL_DIR=$(SITL) $(SITL)/venv/bin/python sim/fly.py

.PHONY: test sim
