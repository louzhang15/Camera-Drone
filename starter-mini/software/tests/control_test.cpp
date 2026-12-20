// Host tests for EmberCam/control.h.
//   g++ -std=c++17 -Wall -Wextra -O1 -I../EmberCam control_test.cpp -o control_test
//   ./control_test                         run unit tests
//   ./control_test --dump R P Y T          print one commander packet as hex (used by test_packets.py)
//   ./control_test --sim PORT              send a scripted 50 Hz flight to 127.0.0.1:PORT over UDP
#include "control.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>
#include <thread>
#include <chrono>
#include <arpa/inet.h>
#include <sys/socket.h>
#include <unistd.h>

using namespace ember;

static int fails = 0, checks = 0;
#define CHECK(c) do { checks++; if (!(c)) { fails++; std::printf("FAIL %s:%d  %s\n", __FILE__, __LINE__, #c); } } while (0)

static std::string hex(const uint8_t *p, size_t n) {
  std::string s; char b[3];
  for (size_t i = 0; i < n; i++) { std::snprintf(b, 3, "%02x", p[i]); s += b; }
  return s;
}

// Shared test vector, also in tests/test_packets.py.
static const char *VEC1_HEX = "300000c03f000010c00000f041341276";  // roll 1.5, pitch -2.25, yaw 30, thrust 0x1234
static const char *ZERO_HEX = "30000000000000000000000000000030";

static void test_packet() {
  uint8_t p[16];
  CHECK(build_commander_packet(1.5f, -2.25f, 30.0f, 0x1234, p) == 16);
  CHECK(hex(p, 16) == VEC1_HEX);
  build_commander_packet(0, 0, 0, 0, p);
  CHECK(hex(p, 16) == ZERO_HEX);
  CHECK(checksum(p, 15) == p[15]);
  build_commander_packet(-15.f, 15.f, -120.f, 65535, p);
  CHECK(p[0] == 0x30 && p[13] == 0xff && p[14] == 0xff && p[15] == checksum(p, 15));
}

static void test_mapping() {
  Config c;
  Sticks s;
  Setpoint p = map_sticks(c, s);
  CHECK(p.roll == 0 && p.pitch == 0 && p.yaw == 0 && p.thrust == 0);
  s.roll = 1; s.pitch = 1; s.yaw = 1; s.throttle = 1;
  p = map_sticks(c, s);
  CHECK(p.roll == 15.0f);
  CHECK(p.pitch == -15.0f);          // forward stick -> negative wire pitch
  CHECK(p.yaw == 120.0f);
  CHECK(p.thrust == 50000);
  s = Sticks(); s.roll = 0.04f; s.pitch = -0.04f;  // inside deadband
  p = map_sticks(c, s);
  CHECK(p.roll == 0 && p.pitch == 0);
  s.roll = 5; s.pitch = -7; s.yaw = NAN; s.throttle = 9;  // out of range / NaN
  p = map_sticks(c, s);
  CHECK(p.roll == 15.0f && p.pitch == 15.0f && p.yaw == 0 && p.thrust == 50000);
  s = Sticks(); s.throttle = 0.03f;
  CHECK(map_sticks(c, s).thrust == 0);
  s.throttle = 0.031f;
  CHECK(map_sticks(c, s).thrust >= c.thrust_idle);
  Config big; big.thrust_max = 65000;
  s.throttle = 1;
  CHECK(map_sticks(big, s).thrust == FW_MAX_THRUST);
}

struct Run { std::vector<Setpoint> sent; int quiet = 0; };

static void test_controller() {
  Config c;
  Controller k(c);
  Setpoint sp;
  uint32_t t = 1000;
  // Nothing before the first stick message.
  CHECK(!k.tick(t, sp));
  CHECK(k.state() == State::IDLE);
  // Arm refused without a link.
  CHECK(!k.request_arm(t));
  // Sticks arrive: disarmed, zeros sent.
  Sticks s; s.throttle = 0.5f; s.roll = 1;
  k.on_sticks(s, t);
  CHECK(k.state() == State::DISARMED);
  CHECK(k.tick(t += 20, sp) && sp.thrust == 0 && sp.roll == 0);
  // Arm refused with throttle up.
  CHECK(!k.request_arm(t));
  CHECK(std::strcmp(k.last_reject(), "throttle not at bottom") == 0);
  s.throttle = 0; k.on_sticks(s, t);
  CHECK(k.request_arm(t));
  CHECK(k.state() == State::UNLOCKING);
  // Unlock phase: at least 200 ms of thrust 0 even with throttle up.
  s.throttle = 1;
  int zero_ticks = 0;
  for (int i = 0; i < 30; i++) {
    t += 20; k.on_sticks(s, t);
    CHECK(k.tick(t, sp));
    if (k.state() != State::ARMED || sp.thrust == 0) { if (sp.thrust == 0) zero_ticks++; }
    if (k.state() == State::ARMED && sp.thrust > 0) break;
  }
  CHECK(zero_ticks >= 10);
  // Ramp: no tick may raise thrust by more than 40000/s * 20 ms = 800.
  uint16_t prev = sp.thrust;
  CHECK(prev <= 800);
  for (int i = 0; i < 100; i++) {
    t += 20; k.on_sticks(s, t);
    k.tick(t, sp);
    CHECK(sp.thrust <= prev + 800);
    prev = sp.thrust;
  }
  CHECK(prev == 50000);
  CHECK(sp.roll == 15.0f);
  // Throttle cut is instant.
  s.throttle = 0; t += 20; k.on_sticks(s, t); k.tick(t, sp);
  CHECK(sp.thrust == 0);
  // Back up, then lose the link.
  s.throttle = 0.5f;
  for (int i = 0; i < 100; i++) { t += 20; k.on_sticks(s, t); k.tick(t, sp); }
  CHECK(sp.thrust > 0);
  uint32_t lost = t;
  bool stopped = false; uint32_t stop_at = 0; int fs_zero = 0;
  for (int i = 0; i < 150; i++) {
    t += 20;
    bool send = k.tick(t, sp);
    if (t - lost > c.link_timeout_ms) {
      if (send) { CHECK(sp.thrust == 0); fs_zero++; }
      else if (!stopped) { stopped = true; stop_at = t; }
      if (stopped) CHECK(!send);
    } else if (send) {
      CHECK(sp.thrust > 0);  // still within 300 ms: keeps the last sticks
    }
  }
  CHECK(stopped);
  CHECK(fs_zero >= 45);                             // about 1 s of zeros
  CHECK(stop_at - lost <= c.link_timeout_ms + c.failsafe_zero_ms + 40);
  CHECK(k.failsafe_count() == 1);
  // Link back: disarmed, must re-arm.
  k.on_sticks(s, t);
  CHECK(k.state() == State::DISARMED);
  CHECK(k.tick(t += 20, sp) && sp.thrust == 0);
  // DISARM while flying gives zeros on the very next tick.
  s.throttle = 0; k.on_sticks(s, t); CHECK(k.request_arm(t));
  s.throttle = 0.6f;
  for (int i = 0; i < 60; i++) { t += 20; k.on_sticks(s, t); k.tick(t, sp); }
  CHECK(sp.thrust > 0);
  k.disarm();
  t += 20; k.on_sticks(s, t);
  CHECK(k.tick(t, sp) && sp.thrust == 0);
  CHECK(k.state() == State::DISARMED);
  // millis() wraparound does not trip the watchdog.
  Controller w(c);
  uint32_t tw = 0xFFFFFF00u;
  Sticks z; w.on_sticks(z, tw); CHECK(w.request_arm(tw));
  for (int i = 0; i < 40; i++) { tw += 20; w.on_sticks(z, tw); w.tick(tw, sp); }
  CHECK(w.state() == State::ARMED);
}

// Two phones: ARM is judged on the arming phone's own last sticks (src = socket fd).
static void test_two_phones() {
  Controller k;
  Setpoint sp;
  uint32_t t = 5000;
  Sticks low, high; high.throttle = 0.8f;
  const int A = 11, B = 12;
  k.on_sticks(high, t, A);       // phone A: throttle up
  k.on_sticks(low, t, B);        // phone B: throttle down, arrives last
  CHECK(!k.request_arm(t, A));   // A must not arm on B's low throttle
  CHECK(std::strcmp(k.last_reject(), "another phone sent the last sticks") == 0);
  CHECK(k.state() == State::DISARMED);
  k.tick(t += 20, sp);
  CHECK(sp.thrust == 0);
  CHECK(k.request_arm(t, B));    // B's own throttle is down
  CHECK(k.state() == State::UNLOCKING);
  k.disarm();
  k.on_sticks(low, t += 20, A);
  CHECK(k.request_arm(t, A));    // A with its own low throttle
  // Default src 0 keeps the single-phone API unchanged.
  Controller k2;
  k2.on_sticks(low, t);
  CHECK(k2.request_arm(t));
}

static void test_parse() {
  const char *a = "S,12,0.500,-0.250,1.000,-1.000";
  Msg m = parse_msg(a, std::strlen(a));
  CHECK(m.type == MsgType::STICKS && m.seq == 12);
  CHECK(m.sticks.throttle == 0.5f && m.sticks.yaw == -0.25f && m.sticks.roll == 1.0f && m.sticks.pitch == -1.0f);
  const char *b = "S,1,2,-3,4,-5";
  m = parse_msg(b, std::strlen(b));
  CHECK(m.type == MsgType::STICKS && m.sticks.throttle == 1 && m.sticks.yaw == -1 && m.sticks.roll == 1 && m.sticks.pitch == -1);
  const char *bad[] = {"S,1,0.5,0,0", "S,1,0.5,0,0,0,9", "S,1,nan,0,0,0", "S,1,x,0,0,0", "Q,1", "A,2", "A,", "", "S"};
  for (const char *x : bad) CHECK(parse_msg(x, std::strlen(x)).type == MsgType::BAD);
  CHECK(parse_msg("A,1", 3).type == MsgType::ARM);
  CHECK(parse_msg("A,0", 3).type == MsgType::DISARM);
  m = parse_msg("P,12345", 7);
  CHECK(m.type == MsgType::PING && m.ping == 12345);
  m = parse_msg("R,VGA", 5);
  CHECK(m.type == MsgType::RES && std::strcmp(m.res, "VGA") == 0);
  char longmsg[200]; std::memset(longmsg, '1', sizeof(longmsg));
  CHECK(parse_msg(longmsg, sizeof(longmsg)).type == MsgType::BAD);
}

// Scripted flight over real UDP for tests/test_packets.py (mock drone).
// Timeline (ms): 0 sticks start, throttle 0 | 300 ARM | 600-1600 throttle 0 -> 0.6, roll 0.5
// | 2500 sticks stop (phone gone) | run until 4200.
static int sim(int port) {
  int fd = socket(AF_INET, SOCK_DGRAM, 0);
  sockaddr_in to{}; to.sin_family = AF_INET; to.sin_port = htons(port);
  inet_pton(AF_INET, "127.0.0.1", &to.sin_addr);
  Controller k;
  auto t0 = std::chrono::steady_clock::now();
  for (uint32_t ms = 0; ms <= 4200; ms += 20) {
    std::this_thread::sleep_until(t0 + std::chrono::milliseconds(ms));
    if (ms < 2500) {
      Sticks s;
      if (ms >= 600) { float f = ms >= 1600 ? 1.f : (ms - 600) / 1000.f; s.throttle = 0.6f * f; s.roll = 0.5f; }
      k.on_sticks(s, ms);
    }
    if (ms == 300) k.request_arm(ms);
    Setpoint sp;
    if (k.tick(ms, sp)) {
      uint8_t p[16];
      build_commander_packet(sp.roll, sp.pitch, sp.yaw, sp.thrust, p);
      sendto(fd, p, 16, 0, (sockaddr *)&to, sizeof(to));
    }
  }
  close(fd);
  return 0;
}

int main(int argc, char **argv) {
  if (argc == 6 && !std::strcmp(argv[1], "--dump")) {
    uint8_t p[16];
    build_commander_packet((float)std::atof(argv[2]), (float)std::atof(argv[3]), (float)std::atof(argv[4]),
                           (uint16_t)std::atoi(argv[5]), p);
    std::printf("%s\n", hex(p, 16).c_str());
    return 0;
  }
  if (argc == 3 && !std::strcmp(argv[1], "--sim")) return sim(std::atoi(argv[2]));
  test_packet();
  test_mapping();
  test_controller();
  test_two_phones();
  test_parse();
  std::printf("%d checks, %d failed\n", checks, fails);
  return fails ? 1 : 0;
}
