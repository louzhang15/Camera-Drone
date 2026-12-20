// control.h - EmberCam stick-to-commander logic, pure C++ (no Arduino, no ESP-IDF).
//
// The same file builds on the ESP32-CAM and on a desktop with g++ (tests/control_test.cpp).
// Every function here takes the time as an argument, so tests can run it with a fake clock.
//
// Wire format checked against ESP-Drone (ESP-FLY build) source:
//   wifi_esp32.c          UDP port 2390, payload = CRTP packet + 1 checksum byte
//                         (sum of all preceding bytes mod 256), total < 64 bytes.
//   crtp.h                header = port<<4 | channel; commander = port 3 channel 0 -> 0x30.
//   crtp_commander_rpyt.c struct { float roll; float pitch; float yaw; uint16_t thrust; } packed,
//                         little endian. Thrust is locked until a packet with thrust == 0
//                         arrives. Thrust < 1000 gives 0, thrust > 60000 is capped to 60000.
//                         Yaw is a rate in deg/s and the firmware negates it ("legacy rate
//                         input is inverted"). Roll and pitch are angles in degrees.
//   commander.c/.h        no setpoint for 500 ms: level out and set priority DISABLE, which
//                         re-locks thrust on the next packet. No setpoint for 2000 ms: motors off.
//
// Sign convention (Crazyflie legacy, as cflib sends it): stick right -> +roll,
// stick forward -> NEGATIVE pitch (cflib packs -pitch), yaw stick right -> +yaw.
// Check with props off before flying: see README "First power-up".
#pragma once
#include <stdint.h>
#include <string.h>
#include <math.h>

namespace ember {

// ---- Commander packet -------------------------------------------------------------

static const uint8_t  CRTP_HEADER_COMMANDER = 0x30;  // port 3 (setpoint), channel 0
static const size_t   COMMANDER_PACKET_LEN  = 16;    // 1 header + 14 data + 1 checksum
static const uint16_t FW_MIN_THRUST = 1000;          // crtp_commander_rpyt.c MIN_THRUST
static const uint16_t FW_MAX_THRUST = 60000;         // crtp_commander_rpyt.c MAX_THRUST

inline uint8_t checksum(const uint8_t *data, size_t len) {
  uint8_t s = 0;
  for (size_t i = 0; i < len; i++) s = (uint8_t)(s + data[i]);
  return s;
}

inline void put_f32_le(uint8_t *p, float v) {
  uint32_t u;
  memcpy(&u, &v, 4);
  p[0] = (uint8_t)(u);
  p[1] = (uint8_t)(u >> 8);
  p[2] = (uint8_t)(u >> 16);
  p[3] = (uint8_t)(u >> 24);
}

// Writes 16 bytes into out. Returns the length.
inline size_t build_commander_packet(float roll, float pitch, float yaw_rate, uint16_t thrust,
                                     uint8_t out[COMMANDER_PACKET_LEN]) {
  out[0] = CRTP_HEADER_COMMANDER;
  put_f32_le(out + 1, roll);
  put_f32_le(out + 5, pitch);
  put_f32_le(out + 9, yaw_rate);
  out[13] = (uint8_t)(thrust & 0xFF);
  out[14] = (uint8_t)(thrust >> 8);
  out[15] = checksum(out, 15);
  return COMMANDER_PACKET_LEN;
}

// ---- Configuration ----------------------------------------------------------------

struct Config {
  float    max_tilt_deg      = 15.0f;   // full roll/pitch stick = this angle
  float    max_yaw_rate_dps  = 120.0f;  // full yaw stick = this rate
  float    roll_sign         = +1.0f;
  float    pitch_sign        = -1.0f;   // forward stick -> negative wire pitch (cflib convention)
  float    yaw_sign          = +1.0f;
  float    stick_deadband    = 0.05f;   // roll/pitch/yaw centre deadband (fraction of full)
  float    throttle_deadband = 0.03f;   // throttle at or below this sends thrust 0
  float    arm_max_throttle  = 0.05f;   // arming refused unless throttle is at or below this
  uint16_t thrust_idle       = 12000;   // thrust just above the throttle deadband
  uint16_t thrust_max        = 50000;   // thrust at full throttle (firmware caps 60000)
  float    ramp_up_per_s     = 40000.0f;// max thrust increase per second; decrease is instant
  uint32_t link_timeout_ms   = 300;     // no stick message for this long -> failsafe
  uint32_t unlock_ms         = 200;     // after ARM, send thrust 0 this long before throttle
  uint32_t failsafe_zero_ms  = 1000;    // after failsafe, keep sending thrust 0 this long, then stop
};

// ---- Controller state machine -----------------------------------------------------

enum class State : uint8_t {
  IDLE,       // no pilot yet, nothing sent
  DISARMED,   // pilot connected, sends thrust 0 at 50 Hz
  UNLOCKING,  // just armed, sends thrust 0 for unlock_ms
  ARMED,      // sends stick setpoints
  FAILSAFE,   // link lost, sends thrust 0 for failsafe_zero_ms, then -> IDLE
};

inline const char *state_name(State s) {
  switch (s) {
    case State::IDLE: return "idle";
    case State::DISARMED: return "disarmed";
    case State::UNLOCKING: return "unlocking";
    case State::ARMED: return "armed";
    case State::FAILSAFE: return "failsafe";
  }
  return "?";
}

struct Sticks {
  float throttle = 0;  // 0..1, left stick vertical
  float yaw = 0;       // -1..1, left stick horizontal, right = +
  float roll = 0;      // -1..1, right stick horizontal, right = +
  float pitch = 0;     // -1..1, right stick vertical, forward (up) = +
};

struct Setpoint {
  float roll = 0, pitch = 0, yaw = 0;
  uint16_t thrust = 0;
};

inline float clampf(float v, float lo, float hi) {
  if (!(v == v)) return 0.0f;  // NaN -> 0
  return v < lo ? lo : (v > hi ? hi : v);
}

inline float apply_deadband(float v, float db) {
  float a = fabsf(v);
  if (a <= db) return 0.0f;
  float s = (a - db) / (1.0f - db);
  return v < 0 ? -s : s;
}

// Stick fraction -> setpoint without ramp. Pure, used by Controller and by tests.
inline Setpoint map_sticks(const Config &c, const Sticks &s) {
  Setpoint p;
  p.roll  = c.roll_sign  * apply_deadband(clampf(s.roll,  -1, 1), c.stick_deadband) * c.max_tilt_deg;
  p.pitch = c.pitch_sign * apply_deadband(clampf(s.pitch, -1, 1), c.stick_deadband) * c.max_tilt_deg;
  p.yaw   = c.yaw_sign   * apply_deadband(clampf(s.yaw,   -1, 1), c.stick_deadband) * c.max_yaw_rate_dps;
  float t = clampf(s.throttle, 0, 1);
  if (t <= c.throttle_deadband) {
    p.thrust = 0;
  } else {
    float f = (t - c.throttle_deadband) / (1.0f - c.throttle_deadband);
    uint32_t hi = c.thrust_max > FW_MAX_THRUST ? FW_MAX_THRUST : c.thrust_max;
    uint32_t lo = c.thrust_idle < FW_MIN_THRUST ? FW_MIN_THRUST : c.thrust_idle;
    if (lo > hi) lo = hi;
    p.thrust = (uint16_t)(lo + f * (float)(hi - lo) + 0.5f);
  }
  return p;
}

class Controller {
 public:
  explicit Controller(const Config &cfg = Config()) : cfg_(cfg) {}

  const Config &config() const { return cfg_; }
  State state() const { return state_; }
  uint16_t last_thrust() const { return last_thrust_; }
  const char *last_reject() const { return reject_; }

  // A stick message arrived from a phone's WebSocket. src identifies the phone (socket fd);
  // single-phone callers can leave it at 0.
  void on_sticks(const Sticks &s, uint32_t now_ms, int src = 0) {
    sticks_ = s;
    sticks_src_ = src;
    last_msg_ms_ = now_ms;
    have_msg_ = true;
    if (state_ == State::IDLE || state_ == State::FAILSAFE) state_ = State::DISARMED;
  }

  // ARM request. Returns true if armed. Refused when the link is stale, the throttle is up,
  // or the latest sticks came from a different phone than the one asking to arm (src).
  bool request_arm(uint32_t now_ms, int src = 0) {
    if (!have_msg_ || (uint32_t)(now_ms - last_msg_ms_) > cfg_.link_timeout_ms) {
      reject_ = "no stick link";
      return false;
    }
    if (src != sticks_src_) {
      reject_ = "another phone sent the last sticks";
      return false;
    }
    if (clampf(sticks_.throttle, 0, 1) > cfg_.arm_max_throttle) {
      reject_ = "throttle not at bottom";
      return false;
    }
    if (state_ == State::ARMED || state_ == State::UNLOCKING) return true;
    state_ = State::UNLOCKING;
    unlock_start_ms_ = now_ms;
    last_thrust_ = 0;
    reject_ = "";
    return true;
  }

  void disarm() {
    if (state_ == State::ARMED || state_ == State::UNLOCKING) state_ = State::DISARMED;
    last_thrust_ = 0;
  }

  // Called every 20 ms (50 Hz). Returns true and fills sp if a packet must be sent now.
  bool tick(uint32_t now_ms, Setpoint &sp) {
    sp = Setpoint();
    uint32_t dt = have_tick_ ? (uint32_t)(now_ms - last_tick_ms_) : 0;
    last_tick_ms_ = now_ms;
    have_tick_ = true;

    // Link watchdog: any live state with a stale stick message drops to FAILSAFE.
    if (state_ == State::DISARMED || state_ == State::UNLOCKING || state_ == State::ARMED) {
      if ((uint32_t)(now_ms - last_msg_ms_) > cfg_.link_timeout_ms) {
        state_ = State::FAILSAFE;
        failsafe_start_ms_ = now_ms;
        last_thrust_ = 0;
        failsafe_count_++;
      }
    }

    switch (state_) {
      case State::IDLE:
        return false;
      case State::FAILSAFE:
        if ((uint32_t)(now_ms - failsafe_start_ms_) >= cfg_.failsafe_zero_ms) {
          state_ = State::IDLE;
          return false;
        }
        return true;  // zero setpoint
      case State::DISARMED:
        last_thrust_ = 0;
        return true;
      case State::UNLOCKING:
        if ((uint32_t)(now_ms - unlock_start_ms_) >= cfg_.unlock_ms) {
          state_ = State::ARMED;
          // fall through to ARMED on the next tick; this tick still sends 0
        }
        last_thrust_ = 0;
        return true;
      case State::ARMED: {
        Setpoint want = map_sticks(cfg_, sticks_);
        uint32_t step = (uint32_t)(cfg_.ramp_up_per_s * (float)dt / 1000.0f + 0.5f);
        uint32_t thr = want.thrust;
        if (thr > (uint32_t)last_thrust_ + step) thr = (uint32_t)last_thrust_ + step;
        last_thrust_ = (uint16_t)thr;
        sp = want;
        sp.thrust = last_thrust_;
        return true;
      }
    }
    return false;
  }

  uint32_t failsafe_count() const { return failsafe_count_; }

 private:
  Config cfg_;
  State state_ = State::IDLE;
  Sticks sticks_;
  int sticks_src_ = 0;
  bool have_msg_ = false;
  bool have_tick_ = false;
  uint32_t last_msg_ms_ = 0;
  uint32_t last_tick_ms_ = 0;
  uint32_t unlock_start_ms_ = 0;
  uint32_t failsafe_start_ms_ = 0;
  uint32_t failsafe_count_ = 0;
  uint16_t last_thrust_ = 0;
  const char *reject_ = "";
};

// ---- WebSocket text protocol (page -> camera) -------------------------------------
//   "S,<seq>,<throttle>,<yaw>,<roll>,<pitch>"   sticks, 30 Hz
//   "A,1" arm request, "A,0" disarm
//   "P,<number>"                                 ping; camera answers "{"pong":<number>}"
//   "R,<framesize>"                              video size: "QVGA" | "VGA" | "HVGA"
enum class MsgType : uint8_t { BAD, STICKS, ARM, DISARM, PING, RES };

struct Msg {
  MsgType type = MsgType::BAD;
  uint32_t seq = 0;
  Sticks sticks;
  double ping = 0;
  char res[8] = {0};
};

inline bool parse_num(const char *&p, double &out) {
  char *end = nullptr;
  out = strtod(p, &end);
  if (end == p) return false;
  p = end;
  return true;
}

inline Msg parse_msg(const char *buf, size_t len) {
  Msg m;
  char tmp[96];
  if (len == 0 || len >= sizeof(tmp)) return m;
  memcpy(tmp, buf, len);
  tmp[len] = 0;
  const char *p = tmp;
  char kind = *p++;
  if (*p != ',') return m;
  p++;
  if (kind == 'S') {
    double v[5];
    for (int i = 0; i < 5; i++) {
      if (!parse_num(p, v[i])) return m;
      if (i < 4) { if (*p != ',') return m; p++; }
    }
    if (*p != 0) return m;
    for (int i = 1; i < 5; i++) if (!(v[i] == v[i]) || isinf(v[i])) return m;
    m.seq = (uint32_t)v[0];
    m.sticks.throttle = clampf((float)v[1], 0, 1);
    m.sticks.yaw      = clampf((float)v[2], -1, 1);
    m.sticks.roll     = clampf((float)v[3], -1, 1);
    m.sticks.pitch    = clampf((float)v[4], -1, 1);
    m.type = MsgType::STICKS;
  } else if (kind == 'A') {
    if (p[0] == '1' && p[1] == 0) m.type = MsgType::ARM;
    else if (p[0] == '0' && p[1] == 0) m.type = MsgType::DISARM;
  } else if (kind == 'P') {
    if (parse_num(p, m.ping) && *p == 0) m.type = MsgType::PING;
  } else if (kind == 'R') {
    size_t n = strlen(p);
    if (n > 0 && n < sizeof(m.res)) { memcpy(m.res, p, n + 1); m.type = MsgType::RES; }
  }
  return m;
}

}  // namespace ember
