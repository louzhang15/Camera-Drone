// PC tests for EmberK/bridge.h with a scripted flight controller. No hardware, no simulator.
//   make test            (from software/EmberK, after sim/setup.sh)
#include "bridge.h"
#include <cstdio>
#include <string>
#include <vector>

using namespace emberk;

static int fails = 0, checks = 0;
#define CHECK(c) do { checks++; if (!(c)) { fails++; std::printf("FAIL %s:%d  %s\n", __FILE__, __LINE__, #c); } } while (0)

// A phone, the bridge and a scripted flight controller on one fake clock.
struct Rig {
  Bridge b;
  uint32_t now;
  // phone
  bool phone_on = true;
  Sticks sticks;
  int src = 7;
  // flight controller
  bool fc_on = true, fc_armed = false, rc_ok = true, prearm = true;
  uint32_t fc_mode = MODE_STABILIZE;
  uint16_t pocket_thr = 1000, sw = 2000;
  bool auto_arm = true;            // accept arm, disarm and mode commands like ArduPilot on the ground
  bool want_sys = false, want_att = false, want_rc = false;   // streams the bridge has asked for
  // what the bridge sent
  std::vector<mavlink_message_t> sent;
  std::vector<mavlink_rc_channels_override_t> ovr;
  std::vector<mavlink_command_long_t> cmds;
  int heartbeats = 0;

  explicit Rig(uint32_t start = 1000, Config c = Config()) : b(c), now(start) {}

  void feed(const mavlink_message_t &m) {
    uint8_t buf[MAVLINK_MAX_PACKET_LEN];
    size_t n = mavlink_msg_to_send_buffer(buf, &m);
    for (size_t i = 0; i < n; i++) b.on_fc_byte(buf[i], now);
  }
  void fc_heartbeat() {
    mavlink_heartbeat_t h = {};
    h.type = MAV_TYPE_QUADROTOR; h.autopilot = MAV_AUTOPILOT_ARDUPILOTMEGA;
    h.base_mode = MAV_MODE_FLAG_CUSTOM_MODE_ENABLED | (fc_armed ? MAV_MODE_FLAG_SAFETY_ARMED : 0);
    h.custom_mode = fc_mode;
    mavlink_message_t m; mavlink_msg_heartbeat_encode(1, 1, &m, &h); feed(m);
  }
  void fc_sys(uint16_t mv = 16400, int16_t ca = 1150, int8_t pct = 87) {
    mavlink_sys_status_t s = {};
    uint32_t bits = (rc_ok ? (uint32_t)MAV_SYS_STATUS_SENSOR_RC_RECEIVER : 0u) | (prearm ? (uint32_t)MAV_SYS_STATUS_PREARM_CHECK : 0u);
    s.onboard_control_sensors_present = MAV_SYS_STATUS_SENSOR_RC_RECEIVER | MAV_SYS_STATUS_PREARM_CHECK;
    s.onboard_control_sensors_enabled = s.onboard_control_sensors_present;
    s.onboard_control_sensors_health = bits;
    s.voltage_battery = mv; s.current_battery = ca; s.battery_remaining = pct;
    mavlink_message_t m; mavlink_msg_sys_status_encode(1, 1, &m, &s); feed(m);
  }
  void fc_rc() {
    mavlink_rc_channels_t r = {};
    r.chancount = 16; r.chan1_raw = 1500; r.chan2_raw = 1500; r.chan4_raw = 1500;
    // ArduPilot reports the override value while the phone flies, else the Pocket's stick.
    r.chan3_raw = (b.engaged() && sw >= 1700 && last_ovr().chan3_raw) ? last_ovr().chan3_raw : pocket_thr;
    r.chan5_raw = 1000; r.chan6_raw = 1000; r.chan7_raw = sw; r.chan8_raw = 1000; r.rssi = 255;
    mavlink_message_t m; mavlink_msg_rc_channels_encode(1, 1, &m, &r); feed(m);
  }
  void fc_attitude(float roll, float pitch, float yaw) {
    mavlink_attitude_t a = {}; a.roll = roll; a.pitch = pitch; a.yaw = yaw;
    mavlink_message_t m; mavlink_msg_attitude_encode(1, 1, &m, &a); feed(m);
  }
  void fc_ack(uint16_t cmd, uint8_t result) {
    mavlink_command_ack_t a = {}; a.command = cmd; a.result = result;
    mavlink_message_t m; mavlink_msg_command_ack_encode(1, 1, &m, &a); feed(m);
  }
  void fc_text(uint8_t sev, const char *t) {
    mavlink_statustext_t s = {}; s.severity = sev; strncpy(s.text, t, sizeof(s.text));
    mavlink_message_t m; mavlink_msg_statustext_encode(1, 1, &m, &s); feed(m);
  }
  bool say(const char *text, int from = -1) {
    return b.apply(parse_msg(text, strlen(text)), now, from < 0 ? src : from);
  }
  void clear() { sent.clear(); ovr.clear(); cmds.clear(); heartbeats = 0; }

  // Runs ms of time in 20 ms ticks. Phone sends sticks every tick; the flight controller sends
  // once asked: RC_CHANNELS and ATTITUDE at 10 Hz, SYS_STATUS at 2 Hz; always a heartbeat at 1 Hz.
  void run(uint32_t ms) {
    for (uint32_t t = 0; t < ms; t += 20) {
      now += 20;
      if (phone_on) { Msg m; m.type = MsgType::STICKS; m.sticks = sticks; b.apply(m, now, src); }
      if (fc_on) {
        if (want_rc && now % 100 < 20) fc_rc();
        if (want_att && now % 100 < 20) fc_attitude(0, 0, 0);
        if (want_sys && now % 500 < 20) fc_sys();
        if (now % 1000 < 20) fc_heartbeat();
      }
      uint8_t out[Bridge::OUT_MAX];
      size_t n = b.tick(now, out);
      CHECK(n <= Bridge::OUT_MAX);
      static mavlink_status_t st;
      mavlink_message_t m;
      for (size_t i = 0; i < n; i++) {
        if (!mavlink_parse_char(MAVLINK_COMM_2, out[i], &m, &st)) continue;
        sent.push_back(m);
        CHECK(m.sysid == 255);
        if (m.msgid == MAVLINK_MSG_ID_HEARTBEAT) heartbeats++;
        else if (m.msgid == MAVLINK_MSG_ID_RC_CHANNELS_OVERRIDE) {
          mavlink_rc_channels_override_t o; mavlink_msg_rc_channels_override_decode(&m, &o); ovr.push_back(o);
        } else if (m.msgid == MAVLINK_MSG_ID_COMMAND_LONG) {
          mavlink_command_long_t c; mavlink_msg_command_long_decode(&m, &c); cmds.push_back(c);
          if (!fc_on) continue;
          if (c.command == MAV_CMD_SET_MESSAGE_INTERVAL) {
            want_sys |= c.param1 == MAVLINK_MSG_ID_SYS_STATUS; want_att |= c.param1 == MAVLINK_MSG_ID_ATTITUDE;
            want_rc |= c.param1 == MAVLINK_MSG_ID_RC_CHANNELS;
          }
          if (!auto_arm) continue;
          if (c.command == MAV_CMD_COMPONENT_ARM_DISARM) { fc_armed = c.param1 == 1; fc_ack(c.command, MAV_RESULT_ACCEPTED); }
          if (c.command == MAV_CMD_DO_SET_MODE) { fc_mode = (uint32_t)c.param2; fc_ack(c.command, MAV_RESULT_ACCEPTED); }
        }
      }
    }
  }
  mavlink_rc_channels_override_t last_ovr() const { return ovr.empty() ? mavlink_rc_channels_override_t{} : ovr.back(); }
  int count(uint16_t cmd) const { int n = 0; for (auto &c : cmds) n += c.command == cmd; return n; }
  const mavlink_command_long_t *last(uint16_t cmd) const {
    for (size_t i = cmds.size(); i-- > 0;) if (cmds[i].command == cmd) return &cmds[i];
    return nullptr;
  }
  std::string json() { char buf[512]; int n = b.status_json(buf, sizeof(buf), now); CHECK(n > 0 && n < (int)sizeof(buf)); return buf; }
  bool has(const char *part) { return json().find(part) != std::string::npos; }
  // Disarmed on the ground, telemetry flowing, Pocket on, switch on PHONE, ready to arm.
  void settle() { run(1800); clear(); }
  void arm() { settle(); CHECK(say("A,1")); run(1400); CHECK(b.armed() && b.engaged()); clear(); }
};

static void test_parse() {
  auto t = [](const char *s) { return parse_msg(s, strlen(s)).type; };
  Msg m = parse_msg("S,12,0.5,-1,1,0.25", 18);
  CHECK(m.type == MsgType::STICKS && m.sticks.throttle == 0.5f && m.sticks.yaw == -1 && m.sticks.roll == 1 && m.sticks.pitch == 0.25f);
  m = parse_msg("S,1,7,-9,3,-3", 13);  // out of range clamps
  CHECK(m.type == MsgType::STICKS && m.sticks.throttle == 1 && m.sticks.yaw == -1 && m.sticks.roll == 1 && m.sticks.pitch == -1);
  CHECK(t("S,1,nan,0,0,0") == MsgType::BAD);
  CHECK(t("S,1,0,0,0,inf") == MsgType::BAD);
  CHECK(t("S,1,0,0,0") == MsgType::BAD);
  CHECK(t("S,1,0,0,0,0,0") == MsgType::BAD);
  CHECK(t("A,1") == MsgType::ARM && t("A,0") == MsgType::DISARM && t("A,2") == MsgType::BAD && t("A,11") == MsgType::BAD);
  CHECK(t("K,1") == MsgType::KILL && t("K,0") == MsgType::BAD);
  CHECK(t("M,0") == MsgType::MODE && t("M,2") == MsgType::MODE && t("M,9") == MsgType::MODE);
  CHECK(t("M,3") == MsgType::BAD && t("M,5") == MsgType::BAD && t("M,4x") == MsgType::BAD);  // no Auto, no Loiter
  CHECK(t("P,123") == MsgType::PING && t("R,VGA") == MsgType::RES && t("R,") == MsgType::BAD);
  CHECK(t("") == MsgType::BAD && t("X,1") == MsgType::BAD && t("A1") == MsgType::BAD);
  std::string big(200, '1');
  CHECK(parse_msg(big.c_str(), big.size()).type == MsgType::BAD);
}

static void test_mapping() {
  Config c;
  CHECK(axis_pwm(0, 1, 0.7f, 0.05f) == 1500);
  CHECK(axis_pwm(0.04f, 1, 0.7f, 0.05f) == 1500);        // inside deadband
  CHECK(axis_pwm(1, 1, 0.7f, 0.05f) == 1850);
  CHECK(axis_pwm(-1, 1, 0.7f, 0.05f) == 1150);
  CHECK(axis_pwm(1, -1, 0.7f, 0.05f) == 1150);           // pitch: forward stick -> lower PWM
  CHECK(axis_pwm(9, 1, 5.0f, 0.05f) == 2000);            // scale and stick clamp
  CHECK(axis_pwm(NAN, 1, 0.7f, 0.05f) == 1500);
  CHECK(throttle_pwm(0, c.throttle_deadband) == 1000);
  CHECK(throttle_pwm(0.03f, c.throttle_deadband) == 1000);
  CHECK(throttle_pwm(0.5f, c.throttle_deadband) > 1480 && throttle_pwm(0.5f, c.throttle_deadband) < 1490);
  CHECK(throttle_pwm(1, c.throttle_deadband) == 2000);
  CHECK(throttle_pwm(7, c.throttle_deadband) == 2000 && throttle_pwm(-3, c.throttle_deadband) == 1000);
}

static void test_idle_sends_no_overrides() {
  Rig r;
  r.fc_on = false;
  r.run(3000);
  CHECK(r.heartbeats == 3);
  CHECK(r.ovr.empty() && r.cmds.empty());                 // no flight controller: heartbeat only
  CHECK(r.has("\"fc\":0") && r.has("\"ctl\":\"idle\""));
  r.fc_on = true; r.clear();
  r.run(3000);
  CHECK(r.ovr.empty());                                   // disarmed: sticks never reach the flight controller
  CHECK(r.count(MAV_CMD_SET_MESSAGE_INTERVAL) == 4);      // asked once, then telemetry flows
  CHECK(r.count(MAV_CMD_COMPONENT_ARM_DISARM) == 0 && r.count(MAV_CMD_DO_SET_MODE) == 0);
  CHECK(r.has("\"fc\":1") && r.has("\"arm\":0") && r.has("\"sw\":1") && r.has("\"rc\":1") && r.has("\"v\":16.40"));
  CHECK(r.has("\"a\":11.5") && r.has("\"pct\":87") && r.has("\"pre\":1"));
}

static void test_arm_refusals() {
  { Rig r; r.fc_on = false; r.run(1200); CHECK(!r.say("A,1")); CHECK(std::string(r.b.last_reject()) == "no flight controller link"); }
  { Rig r; r.phone_on = false; r.run(1200); CHECK(!r.say("A,1")); CHECK(std::string(r.b.last_reject()) == "no stick link"); }
  { Rig r; r.sticks.throttle = 0.2f; r.settle(); CHECK(!r.say("A,1")); CHECK(std::string(r.b.last_reject()) == "throttle not at bottom"); }
  { Rig r; r.settle(); CHECK(!r.say("A,1", 9)); CHECK(std::string(r.b.last_reject()) == "another phone sent the last sticks"); }
  { Rig r; r.rc_ok = false; r.settle(); CHECK(!r.say("A,1")); CHECK(std::string(r.b.last_reject()) == "Pocket radio not seen: switch it on"); }
  { Rig r; r.sw = 1000; r.settle(); CHECK(!r.say("A,1")); CHECK(std::string(r.b.last_reject()) == "Pocket switch is on POCKET"); }
  { Rig r; r.sw = 1500; r.settle(); CHECK(!r.say("A,1")); }   // middle of a 3-position switch is not PHONE
  // Every refusal leaves the bridge silent.
  { Rig r; r.sw = 1000; r.settle(); r.say("A,1"); r.run(1000); CHECK(r.ovr.empty() && r.count(MAV_CMD_COMPONENT_ARM_DISARM) == 0); CHECK(r.has("\"rejn\":1")); }
}

static void test_arm_sequence() {
  Rig r;
  r.settle();
  CHECK(r.say("A,1"));
  r.run(140);
  CHECK(r.ovr.size() == 7 && r.count(MAV_CMD_COMPONENT_ARM_DISARM) == 0);  // throttle-low overrides first
  r.run(60);
  const mavlink_command_long_t *c = r.last(MAV_CMD_COMPONENT_ARM_DISARM);
  CHECK(c && c->param1 == 1 && c->param2 == 0 && c->target_system == 1 && c->target_component == 1);
  r.run(1200);
  CHECK(r.count(MAV_CMD_COMPONENT_ARM_DISARM) == 1);                     // sent once
  CHECK(r.b.armed() && r.b.engaged() && r.has("\"ctl\":\"phone\"") && r.has("\"arm\":1"));
  const mavlink_rc_channels_override_t o = r.last_ovr();
  CHECK(o.target_system == 1 && o.chan1_raw == 1500 && o.chan2_raw == 1500 && o.chan3_raw == 1000 && o.chan4_raw == 1500);
  // Channels 5 to 8 are never written: every Pocket switch stays with the Pocket.
  for (auto &v : r.ovr) CHECK(v.chan5_raw == 65535 && v.chan6_raw == 65535 && v.chan7_raw == 65535 && v.chan8_raw == 65535 &&
                              v.chan9_raw == 0 && v.chan12_raw == 0 && v.chan18_raw == 0);
  // Sticks reach the right channels with the right signs.
  r.sticks.throttle = 1; r.sticks.roll = 1; r.sticks.pitch = 1; r.sticks.yaw = -1; r.clear();
  r.run(100);
  CHECK(r.last_ovr().chan1_raw == 1850 && r.last_ovr().chan2_raw == 1150 && r.last_ovr().chan3_raw == 2000 && r.last_ovr().chan4_raw == 1150);
  CHECK(r.ovr.size() == 5);                                              // one frame per 20 ms tick
}

static void test_arm_refused_by_fc() {
  Rig r;
  r.auto_arm = false;
  r.settle();
  CHECK(r.say("A,1"));
  r.run(200);
  r.fc_text(MAV_SEVERITY_CRITICAL, "PreArm: Battery \"low\" \\ 14.1V");
  r.fc_ack(MAV_CMD_COMPONENT_ARM_DISARM, MAV_RESULT_FAILED);
  r.clear();
  r.run(1000);
  CHECK(!r.b.engaged() && !r.b.armed());
  CHECK(r.ovr.size() == 3);                                              // three release frames, then silence
  for (auto &v : r.ovr) CHECK(v.chan1_raw == 0 && v.chan2_raw == 0 && v.chan3_raw == 0 && v.chan4_raw == 0 && v.chan7_raw == 65535);
  CHECK(std::string(r.b.last_reject()) == "flight controller refused to arm");
  CHECK(r.has("\"txt\":\"PreArm: Battery  low    14.1V\"") && r.has("\"txtn\":1"));  // quotes and backslash made JSON-safe
  r.fc_text(MAV_SEVERITY_INFO, "Barometer calibration complete");
  CHECK(r.has("\"txtn\":1"));                                            // info text is not forwarded

  Rig q;                                                                 // no answer at all
  q.auto_arm = false;
  q.settle();
  CHECK(q.say("A,1"));
  q.run(3200);
  CHECK(!q.b.engaged() && std::string(q.b.last_reject()) == "no answer from the flight controller");
  CHECK(q.count(MAV_CMD_COMPONENT_ARM_DISARM) == 1);
}

static void test_phone_signal_loss_lands() {
  Rig r;
  r.arm();
  r.sticks.throttle = 0.5f; r.run(400); r.clear();
  r.phone_on = false;
  r.run(480);
  CHECK(r.b.engaged() && r.ovr.size() == 24);                            // still flying inside 500 ms
  r.run(60);
  CHECK(!r.b.engaged());
  const mavlink_command_long_t *c = r.last(MAV_CMD_DO_SET_MODE);
  CHECK(c && c->param1 == MAV_MODE_FLAG_CUSTOM_MODE_ENABLED && c->param2 == MODE_LAND);
  r.clear();
  r.run(1000);
  CHECK(r.ovr.size() <= 3);
  for (auto &v : r.ovr) CHECK(v.chan3_raw == 0);                          // release, never a stale throttle
  CHECK(r.fc_mode == MODE_LAND && r.b.link_loss_count() == 1 && r.has("\"fs\":1") && r.has("\"ctl\":\"pocket\""));
  // Phone comes back during the landing: it steers again at once (Land ignores the throttle stick).
  r.phone_on = true; r.clear();
  r.run(200);
  CHECK(r.b.engaged() && !r.ovr.empty() && r.fc_mode == MODE_LAND);       // still landing until the pilot picks a mode
  CHECK(r.say("M,0"));
  r.run(300);
  CHECK(r.fc_mode == MODE_STABILIZE);

  Rig g;                                                                  // signal lost while the flight controller never answers
  g.arm();
  g.auto_arm = false; g.phone_on = false; g.clear();
  g.run(4000);
  CHECK(g.count(MAV_CMD_DO_SET_MODE) == 8);                               // retried, then stops

  Rig d;                                                                  // signal lost while disarmed: nothing to land
  d.settle(); d.phone_on = false; d.run(2000);
  CHECK(d.cmds.empty() && d.ovr.empty() && d.b.link_loss_count() == 0);
}

static void test_pocket_takeover() {
  Rig r;
  r.arm();
  r.sticks.throttle = 0.6f; r.run(300); r.clear();
  r.pocket_thr = 1400;
  r.sw = 1000;                                                            // Pocket pilot flips the switch
  r.run(200);
  CHECK(!r.b.engaged() && r.has("\"ctl\":\"pocket\"") && r.has("\"sw\":0"));
  r.clear(); r.run(1000);
  CHECK(r.ovr.size() <= 3 && r.count(MAV_CMD_DO_SET_MODE) == 0);          // no mode change: the Pocket just flies
  CHECK(!r.say("M,2") && std::string(r.b.last_reject()) == "Pocket has control");
  CHECK(!r.say("A,1") && std::string(r.b.last_reject()) == "already armed by the Pocket");
  // Switch back to PHONE with the phone throttle 190 PWM away from the Pocket's: no takeover.
  r.sw = 2000; r.clear(); r.run(1000);
  CHECK(!r.b.engaged() && r.ovr.empty() && r.has("\"thr\":1400"));
  // Phone pilot moves the throttle to match: control comes back with no jump.
  r.sticks.throttle = 0.42f; r.run(200);
  CHECK(r.b.engaged() && abs((int)r.last_ovr().chan3_raw - 1400) <= 60);
  // Pocket disarms (its own switch): overrides stop.
  r.fc_armed = false; r.clear(); r.run(1500);
  CHECK(!r.b.engaged() && r.has("\"ctl\":\"idle\""));
}

static void test_disarm_and_kill() {
  Rig r;
  r.arm();
  CHECK(r.say("A,0"));
  r.run(1200);
  const mavlink_command_long_t *c = r.last(MAV_CMD_COMPONENT_ARM_DISARM);
  CHECK(c && c->param1 == 0 && c->param2 == 0 && r.count(MAV_CMD_COMPONENT_ARM_DISARM) == 1);
  CHECK(!r.b.armed() && !r.b.engaged());

  Rig f;                                                                  // in the air ArduPilot refuses a plain disarm
  f.arm();
  f.auto_arm = false;
  CHECK(f.say("A,0"));
  f.run(100);
  f.fc_ack(MAV_CMD_COMPONENT_ARM_DISARM, MAV_RESULT_FAILED);
  CHECK(std::string(f.b.last_reject()) == "in flight: hold KILL to stop the motors" && f.b.engaged());
  f.clear();
  CHECK(f.say("K,1", 99));                                                // any phone may kill
  f.run(2000);
  c = f.last(MAV_CMD_COMPONENT_ARM_DISARM);
  CHECK(c && c->param1 == 0 && c->param2 == FORCE_DISARM_MAGIC);
  CHECK(f.count(MAV_CMD_COMPONENT_ARM_DISARM) == 6);                      // repeated while still armed
  f.auto_arm = true; f.clear();
  CHECK(f.say("K,1"));
  f.run(1500);
  CHECK(!f.b.armed() && !f.b.engaged() && f.count(MAV_CMD_COMPONENT_ARM_DISARM) == 1);  // stops once disarmed

  Rig k;                                                                  // kill while disarmed: one command, accepted, no repeats
  k.settle(); CHECK(k.say("K,1")); k.run(2000); CHECK(k.count(MAV_CMD_COMPONENT_ARM_DISARM) == 1 && k.cmds.size() == 1);
}

// Review finding: a KILL pressed with no heartbeat stayed queued and fired when the heartbeat returned.
static void test_kill_without_fc_link() {
  Rig r;
  r.arm();
  r.fc_on = false; r.run(3000);                                           // the wire from the flight controller breaks
  CHECK(!r.b.engaged() && r.has("\"fc\":0"));
  r.clear();
  CHECK(r.say("K,1"));
  r.run(2000);
  const mavlink_command_long_t *c = r.last(MAV_CMD_COMPONENT_ARM_DISARM);
  CHECK(c && c->param2 == FORCE_DISARM_MAGIC && r.count(MAV_CMD_COMPONENT_ARM_DISARM) == 6);  // sent blind, at once
  CHECK(!r.say("M,9") && std::string(r.b.last_reject()) == "no flight controller link");
  r.clear();
  r.auto_arm = false; r.fc_on = true; r.run(5000);                        // heartbeat back, still armed: the Pocket is flying
  CHECK(r.count(MAV_CMD_COMPONENT_ARM_DISARM) == 0 && r.count(MAV_CMD_DO_SET_MODE) == 0);     // nothing was left queued
}

// Review finding: a phone lost between the arm command and the first armed heartbeat got no Land.
static void test_phone_lost_while_arming() {
  Rig r;
  r.settle();
  CHECK(r.say("A,1"));
  r.run(160);                                                             // arm command sent, heartbeat not yet seen
  CHECK(r.count(MAV_CMD_COMPONENT_ARM_DISARM) == 1 && r.fc_armed && !r.b.armed());
  r.b.forget(r.src); r.phone_on = false;
  r.run(20);
  const mavlink_command_long_t *c = r.last(MAV_CMD_DO_SET_MODE);
  CHECK(c && c->param2 == MODE_LAND && !r.b.engaged());
  r.run(1500);
  CHECK(r.fc_mode == MODE_LAND);
}

// Review finding: in Land the phone could take the sticks with any throttle, and leaving Land applied it.
static void test_leaving_land() {
  Rig r;                                                                  // a landing flown by the Pocket
  r.arm();
  r.sticks.throttle = 0.5f; r.run(300);
  r.pocket_thr = 1500; r.sw = 1000; r.run(300);                           // Pocket takes over
  r.sticks.throttle = 0.0f; r.sw = 2000;                                  // back on PHONE, phone throttle at the bottom
  r.fc_mode = MODE_LAND; r.run(1500);                                     // Pocket mode switch or battery failsafe: Land
  CHECK(!r.b.engaged() && r.b.mode() == MODE_LAND);                       // no takeover without a throttle match
  r.sticks.throttle = 0.5f; r.run(300);
  CHECK(r.b.engaged());                                                   // matched: the phone steers the landing
  r.sticks.throttle = 0.0f; r.run(200);                                   // Land ignores the throttle stick
  r.fc_mode = MODE_ALT_HOLD; r.clear(); r.run(1200);                      // the Pocket's mode switch leaves Land
  CHECK(!r.b.engaged() && r.has("\"ctl\":\"pocket\"") && r.count(MAV_CMD_DO_SET_MODE) == 0);
  CHECK(r.last_ovr().chan3_raw == 0);                                     // sticks given back to the Pocket

  Rig p;                                                                  // the phone's own way out of Land
  p.arm();
  p.sticks.throttle = 0.5f; p.run(300);
  p.fc_mode = MODE_LAND; p.run(1200);                                     // battery failsafe while the phone flies
  CHECK(p.b.engaged());
  CHECK(p.last_ovr().chan3_raw == 0 && p.last_ovr().chan1_raw == 1500);   // steers; throttle stays with the Pocket
  p.sticks.throttle = 0.0f; p.run(100); p.clear();
  CHECK(!p.say("M,2") && std::string(p.b.last_reject()) == "set the throttle to the middle first");
  p.run(300);
  CHECK(p.count(MAV_CMD_DO_SET_MODE) == 0 && p.fc_mode == MODE_LAND);
  CHECK(p.say("M,9"));                                                    // asking for Land is always allowed
  p.sticks.throttle = 0.5f; p.run(400); p.clear();
  CHECK(p.say("M,2"));
  p.run(20);
  size_t thr_at = 99, cmd_at = 99;                                        // same tick: phone throttle first, then the mode command
  for (size_t i = 0; i < p.sent.size(); i++) {
    if (p.sent[i].msgid == MAVLINK_MSG_ID_RC_CHANNELS_OVERRIDE && mavlink_msg_rc_channels_override_get_chan3_raw(&p.sent[i]) > 1400) thr_at = i;
    if (p.sent[i].msgid == MAVLINK_MSG_ID_COMMAND_LONG && mavlink_msg_command_long_get_command(&p.sent[i]) == MAV_CMD_DO_SET_MODE) cmd_at = i;
  }
  CHECK(thr_at < cmd_at && cmd_at != 99);
  p.run(1500);
  CHECK(p.fc_mode == MODE_ALT_HOLD && p.b.engaged() && abs((int)p.last_ovr().chan3_raw - 1500) < 40);  // the phone asked: it keeps the sticks
}

// Found in the simulator: after an automatic landing the pilot picked a mode and armed at once.
// The heartbeat that reported the new mode then took the sticks away and left the arm request stuck.
static void test_arm_right_after_landing() {
  Rig r;
  r.fc_mode = MODE_LAND;                                                  // disarmed, mode still Land
  r.settle();
  CHECK(r.b.mode() == MODE_LAND);
  CHECK(r.say("M,2"));
  r.run(40);                                                              // accepted; the next heartbeat is 160 ms away
  CHECK(r.fc_mode == MODE_ALT_HOLD && r.b.mode() == MODE_LAND);
  CHECK(r.say("A,1"));
  r.run(1400);
  CHECK(r.b.armed() && r.b.engaged() && r.b.mode() == MODE_ALT_HOLD);
  r.sticks.throttle = 0.5f; r.clear(); r.run(200);
  CHECK(r.ovr.size() == 10 && r.last_ovr().chan3_raw > 1400);             // the phone flies
  r.sw = 1000; r.run(300);                                                // any loss of the sticks ends a pending arm too
  r.fc_armed = false; r.sw = 2000; r.run(3500);
  r.sticks.throttle = 0.0f; r.run(100); r.clear();
  CHECK(r.say("A,1"));
  r.run(1400);
  CHECK(r.count(MAV_CMD_COMPONENT_ARM_DISARM) == 1 && r.b.armed() && r.b.engaged());
}

// Second review: a landing in the air with the phone steering, 300 ms before the next heartbeat.
static void landing(Rig &r) {
  r.arm();
  r.sticks.throttle = 0.5f; r.run(300);
  r.fc_mode = MODE_LAND; r.run(1200);
  CHECK(r.b.engaged() && r.b.mode() == MODE_LAND && r.now % 1000 == 700);
}

// Second review: an idle second phone took the sticks during the Land after the pilot's signal loss.
static void test_reclaim_is_for_the_pilot() {
  Rig r;
  r.arm();
  r.sticks.throttle = 0.5f; r.run(300);
  r.phone_on = false; r.run(600);                                         // pilot lost: Land
  for (int i = 0; i < 80; i++) { r.say("S,1,0,0,0,0", 99); r.run(20); }   // another phone's idle page, Pocket throttle
  CHECK(r.b.mode() == MODE_LAND && !r.b.engaged());                       // also at the bottom: no takeover
  r.phone_on = true; r.run(100);                                          // the pilot's phone is back
  CHECK(r.b.engaged() && !r.say("M,9", 99) && std::string(r.b.last_reject()) == "another phone is flying");

  Rig e;                                                                  // back before the next RC sample: its own
  e.arm();                                                                // echoed throttle is not a match
  e.sticks.throttle = 0.5f; e.run(400);
  e.phone_on = false; e.run(520);
  CHECK(!e.b.engaged() && e.b.mode() != MODE_LAND);
  e.phone_on = true; e.run(40);
  CHECK(!e.b.engaged());
  e.run(1000);
  CHECK(e.b.engaged() && e.fc_mode == MODE_LAND);                         // heartbeat shows Land: it steers again
}

// Second review: a heartbeat up to 250 ms old said Land and cancelled a new Land.
static void test_stale_heartbeat() {
  Rig r;
  landing(r);
  CHECK(r.say("M,2")); r.run(40);                                         // AltHold accepted; the heartbeat still says Land
  CHECK(r.fc_mode == MODE_ALT_HOLD && r.b.mode() == MODE_LAND);
  r.b.forget(r.src); r.phone_on = false; r.clear(); r.run(40);            // the pilot's socket closes
  const mavlink_command_long_t *c = r.last(MAV_CMD_DO_SET_MODE);
  CHECK(c && c->param2 == MODE_LAND);
  r.run(1500);
  CHECK(r.fc_mode == MODE_LAND && !r.b.engaged());

  Rig q;                                                                  // ALT HOLD, then LAND 100 ms later
  landing(q);
  CHECK(q.say("M,2")); q.run(100);
  CHECK(q.say("M,9")); q.run(1500);
  CHECK(q.fc_mode == MODE_LAND && q.b.engaged());

  Rig t;                                                                  // ALT HOLD, then STAB 100 ms later
  landing(t);
  CHECK(t.say("M,2")); t.run(100);
  CHECK(t.say("M,0")); t.run(100);
  t.fc_heartbeat();                                                       // shows AltHold while Stabilize still waits
  t.run(1500);
  CHECK(t.fc_mode == MODE_STABILIZE && t.b.engaged() && abs((int)t.last_ovr().chan3_raw - 1500) < 40);

  Rig w;                                                                  // a mode tap still waiting when the Pocket takes over
  w.arm();
  w.sticks.throttle = 0.5f; w.run(300);
  CHECK(w.say("M,2")); w.run(40);
  CHECK(w.say("M,0"));                                                    // held back 250 ms behind the first command
  w.sw = 1000; w.clear(); w.run(1500);
  CHECK(!w.b.engaged() && w.count(MAV_CMD_DO_SET_MODE) == 0 && w.fc_mode == MODE_ALT_HOLD);
}

// An open page with the throttle untouched never takes over, whatever the Pocket's throttle is.
static void test_idle_page_does_not_take_over() {
  Rig r;
  r.settle();
  r.fc_armed = true; r.run(1500);                                         // the Pocket armed it, switch on PHONE
  CHECK(r.b.armed() && !r.b.engaged() && r.ovr.empty());                  // both throttles at the bottom
  r.sticks.throttle = 0.2f; r.run(100); r.sticks.throttle = 0.0f; r.run(300);
  CHECK(!r.b.engaged());                                                  // moved, and back at the bottom: still nothing
  r.pocket_thr = 1100; r.sticks.throttle = 0.1f; r.run(300);
  CHECK(r.b.engaged());                                                   // a moved, matched throttle does
}

// Page review: the page holds its throttle with no finger on it. A match that the pilot did not
// make by moving the throttle must not take the sticks from the Pocket.
static void test_held_throttle_does_not_take_over() {
  Rig r;                                                                  // the Pocket takes a landing with its mode switch
  r.arm();
  r.sticks.throttle = 0.5f; r.run(300);
  r.pocket_thr = 1485;                                                    // Pocket throttle at the middle, as the guide says
  r.phone_on = false; r.run(600); r.phone_on = true; r.run(1200);         // signal lost, Land, back: the phone steers
  CHECK(r.b.engaged() && r.b.mode() == MODE_LAND);
  r.fc_mode = MODE_ALT_HOLD; r.run(3000);                                 // Pocket SB leaves Land
  CHECK(!r.b.engaged() && r.has("\"ctl\":\"pocket\""));                   // matched and untouched: the Pocket keeps it
  r.sticks.throttle = 0.52f; r.run(300);
  CHECK(r.b.engaged());                                                   // the pilot moved the throttle: taken

  Rig s;                                                                  // the page reconnects on a new socket
  s.arm();
  s.sticks.throttle = 0.5f; s.run(300);
  s.pocket_thr = 1485;
  s.b.forget(s.src); s.src = 8; s.run(3000);                              // same held throttle, new socket number
  CHECK(!s.b.engaged() && s.fc_mode == MODE_LAND);
  s.sticks.throttle = 0.48f; s.run(300);
  CHECK(s.b.engaged());

  Rig t;                                                                  // a move made long ago does not count
  t.settle();
  t.sticks.throttle = 0.5f; t.run(200);                                   // moved while disarmed, then left there
  t.fc_armed = true; t.pocket_thr = 1000; t.run(3000);                    // the Pocket arms and flies
  t.pocket_thr = 1485; t.run(1000);                                       // its throttle passes the phone's
  CHECK(t.b.armed() && !t.b.engaged());

  Rig u;                                                                  // a move made before the Pocket took over
  u.arm();                                                                // does not count afterwards
  u.pocket_thr = 1485; u.sticks.throttle = 0.5f; u.run(300);
  u.sw = 1000; u.run(400);
  CHECK(!u.b.engaged());
  u.sw = 2000; u.run(600);
  CHECK(!u.b.engaged());

  Rig v;                                                                  // another page appears, holding a matched throttle
  v.settle();
  v.fc_armed = true; v.pocket_thr = 1485; v.run(1500);
  v.phone_on = false;
  for (int i = 0; i < 20; i++) { v.say("S,1,0.500,0,0,0", 99); v.run(20); }
  CHECK(!v.b.engaged());                                                  // a different value on its first message is no move
  for (int i = 0; i < 5; i++) { v.say("S,1,0.510,0,0,0", 99); v.run(20); }
  CHECK(v.b.engaged());
}

// Second review: arming with the Pocket's throttle up, a second phone during arming, a disarm during a KILL.
static void test_second_review_small() {
  Rig r;
  r.pocket_thr = 1600; r.settle();
  CHECK(!r.say("A,1") && std::string(r.b.last_reject()) == "Pocket throttle not at bottom");
  r.run(300);
  CHECK(r.ovr.empty() && r.cmds.empty());
  r.pocket_thr = 1000; r.run(200);
  CHECK(r.say("A,1"));
  r.run(160);                                                             // arm sent, heartbeat not yet seen
  CHECK(!r.b.armed() && !r.say("M,0", 99) && std::string(r.b.last_reject()) == "another phone is flying");
  CHECK(r.say("M,2"));                                                    // the arming phone may

  Rig g;                                                                  // ARM again 0.04 s after the last override:
  g.settle();                                                             // the throttle reading may still be the phone's own
  CHECK(g.say("A,1")); g.run(400);
  g.fc_armed = false; g.run(840);                                         // the Pocket's switch disarmed it
  CHECK(!g.b.engaged() && !g.say("A,1") && std::string(g.b.last_reject()) == "checking the Pocket throttle, try again");
  g.run(240);
  CHECK(g.say("A,1"));

  Rig k;
  k.arm();
  k.auto_arm = false; k.clear();
  CHECK(k.say("K,1")); k.run(40);
  CHECK(k.say("A,0", 99)); k.run(2000);                                   // a plain disarm from any phone
  int forced = 0;
  for (auto &c : k.cmds) forced += c.command == MAV_CMD_COMPONENT_ARM_DISARM && c.param2 == FORCE_DISARM_MAGIC;
  CHECK(forced == 6 && k.count(MAV_CMD_COMPONENT_ARM_DISARM) == 6);       // every one still forced
  k.clear();
  CHECK(k.say("A,0")); k.run(20);
  CHECK(k.say("K,1")); k.run(20);                                         // KILL right after a plain disarm: no 250 ms wait
  CHECK(k.count(MAV_CMD_COMPONENT_ARM_DISARM) == 2 && k.cmds.back().param2 == FORCE_DISARM_MAGIC);
}

// Review finding: the answer to an older mode request cancelled the automatic Land.
static void test_stale_mode_answer() {
  Rig r;
  r.arm();
  r.sticks.throttle = 0.5f; r.run(300);
  r.auto_arm = false; r.clear();
  CHECK(r.say("M,2")); r.run(20);                                         // AltHold command leaves
  r.b.forget(r.src); r.phone_on = false; r.run(20);                       // phone lost on the next tick
  const mavlink_command_long_t *c = r.last(MAV_CMD_DO_SET_MODE);
  CHECK(c && c->param2 == MODE_LAND && r.count(MAV_CMD_DO_SET_MODE) == 2);   // Land went out at once
  r.fc_ack(MAV_CMD_DO_SET_MODE, MAV_RESULT_ACCEPTED);                     // the late answer to AltHold
  r.run(600);
  c = r.last(MAV_CMD_DO_SET_MODE);
  CHECK(c && c->param2 == MODE_LAND && r.count(MAV_CMD_DO_SET_MODE) >= 4);   // Land repeats until the heartbeat shows it
}

static void test_second_phone() {
  Rig r;
  r.arm();
  r.sticks.throttle = 0.4f; r.run(100);
  uint16_t thr = r.last_ovr().chan3_raw;
  CHECK(!r.say("S,1,1.0,1,1,1", 99));                                      // other phone's sticks are dropped
  r.phone_on = false; r.run(20); r.phone_on = true;
  CHECK(r.last_ovr().chan3_raw == thr && r.last_ovr().chan1_raw == 1500);
  CHECK(!r.say("M,9", 99) && std::string(r.b.last_reject()) == "another phone is flying");
  CHECK(!r.say("A,1", 99));
  CHECK(r.say("A,0", 99));                                                 // but it may disarm
  r.run(1200);
  CHECK(!r.b.armed());
}

static void test_socket_closed() {
  Rig r;
  r.arm();
  r.sticks.throttle = 0.5f; r.run(100);
  r.clear();
  r.b.forget(r.src);                                                       // the pilot's WebSocket closed
  CHECK(!r.say("S,1,1.0,1,1,1"));                                          // same socket number, new phone: not the pilot
  r.phone_on = false; r.run(40);
  CHECK(!r.b.engaged() && r.b.link_loss_count() == 1 && r.count(MAV_CMD_DO_SET_MODE) >= 1);
  r.run(400);
  CHECK(r.fc_mode == MODE_LAND && r.last_ovr().chan3_raw == 0);            // landing, sticks given back
  Rig g;                                                                   // closing a socket that never flew changes nothing
  g.arm();
  g.clear();
  g.b.forget(99);
  g.run(200);
  CHECK(g.b.engaged() && g.cmds.empty() && g.b.link_loss_count() == 0);
}

static void test_mode_requests() {
  Rig r;
  r.settle();
  CHECK(r.say("M,2"));                                                     // pick the mode before arming
  r.run(300);
  const mavlink_command_long_t *c = r.last(MAV_CMD_DO_SET_MODE);
  CHECK(c && c->param2 == MODE_ALT_HOLD && r.count(MAV_CMD_DO_SET_MODE) == 1 && r.fc_mode == MODE_ALT_HOLD);
  r.auto_arm = false; r.clear();
  CHECK(r.say("M,0"));
  r.run(2000);
  CHECK(r.count(MAV_CMD_DO_SET_MODE) == 4);                                // no answer: bounded retries
  r.clear();
  CHECK(r.say("M,0"));
  r.run(100);
  r.fc_ack(MAV_CMD_DO_SET_MODE, MAV_RESULT_FAILED);
  CHECK(std::string(r.b.last_reject()) == "mode change refused");
  r.run(2000);
  CHECK(r.count(MAV_CMD_DO_SET_MODE) == 1);                                // refused: no retry
}

static void test_fc_link_loss() {
  Rig r;
  r.arm();
  r.fc_on = false; r.clear();
  r.run(2200);
  CHECK(r.b.engaged());
  r.run(300);
  CHECK(!r.b.engaged() && r.has("\"fc\":0") && r.has("\"ctl\":\"idle\""));
  // Its wire to the XIAO may be the only broken one: Land goes out blind, the sticks go back.
  const mavlink_command_long_t *c = r.last(MAV_CMD_DO_SET_MODE);
  CHECK(c && c->param2 == MODE_LAND && r.last_ovr().chan3_raw == 0 && r.last_ovr().chan1_raw == 0);
  CHECK(!r.say("M,0") && std::string(r.b.last_reject()) == "no flight controller link");
  r.run(2500);
  CHECK(r.count(MAV_CMD_DO_SET_MODE) == 8 && r.last(MAV_CMD_DO_SET_MODE)->param2 == MODE_LAND);
  r.clear(); r.run(1000);
  CHECK(r.ovr.empty() && r.cmds.empty() && r.heartbeats == 1);                 // then silence
  // Flight controller back after a reboot: telemetry is requested again, no auto re-arm.
  r.fc_armed = false; r.want_sys = r.want_att = r.want_rc = false; r.fc_on = true; r.clear(); r.run(3000);
  CHECK(r.count(MAV_CMD_SET_MESSAGE_INTERVAL) == 4 && r.count(MAV_CMD_COMPONENT_ARM_DISARM) == 0 && !r.b.engaged());
  CHECK(r.has("\"v\":16.40") && r.has("\"sw\":1"));
}

static void test_pocket_health_sampling() {
  Rig r;
  r.arm();
  r.rc_ok = false;                       // ArduPilot reports RC healthy while overrides flow; a scripted
  r.run(3000);                           // "unhealthy" here must not be sampled during overrides
  CHECK(r.has("\"rc\":-1"));             // sample too old to trust, not a false "lost"
  CHECK(r.say("A,0")); r.run(1200);
  CHECK(!r.say("A,1") && std::string(r.b.last_reject()) == "checking the Pocket radio, try again in 2 s");
  r.run(2600);                           // quiet for 2 s: the next SYS_STATUS describes the Pocket
  CHECK(r.has("\"rc\":0"));
  CHECK(!r.say("A,1") && std::string(r.b.last_reject()) == "Pocket radio not seen: switch it on");
  r.rc_ok = true; r.run(600);
  CHECK(r.say("A,1"));
}

static void test_ignores_other_systems() {
  Rig r;
  r.fc_on = false;
  mavlink_heartbeat_t h = {};
  h.type = MAV_TYPE_GCS; h.autopilot = MAV_AUTOPILOT_INVALID; h.base_mode = MAV_MODE_FLAG_SAFETY_ARMED;
  mavlink_message_t m; mavlink_msg_heartbeat_encode(254, 190, &m, &h); r.feed(m);   // a laptop ground station
  r.run(200);
  CHECK(r.has("\"fc\":0") && !r.b.armed());
  r.fc_on = true; r.settle();
  mavlink_attitude_t a = {}; a.roll = 1.0f;
  mavlink_msg_attitude_encode(9, 1, &m, &a); r.feed(m);                             // wrong system id
  CHECK(r.has("\"roll\":0.0"));
  r.fc_attitude(0.1f, -0.2f, 3.0f);
  CHECK(r.has("\"roll\":5.7") && r.has("\"pitch\":-11.5") && r.has("\"yaw\":172"));
  for (int i = 0; i < 4000; i++) r.b.on_fc_byte((uint8_t)(i * 37 + 11), r.now);    // line noise
  r.run(1200);
  CHECK(r.has("\"fc\":1") && !r.b.armed() && r.ovr.empty());
}

static void test_clock_wrap() {
  Rig r(0xFFFFFFFFu - 1500);              // millis() wraps during the flight
  r.arm();
  r.sticks.throttle = 0.5f; r.clear();
  r.run(3000);
  CHECK(r.now < 5000 && r.b.engaged() && r.ovr.size() == 150 && r.cmds.empty());
  r.phone_on = false; r.run(600);
  CHECK(!r.b.engaged() && r.fc_mode == MODE_LAND);
}

int main() {
  setvbuf(stdout, nullptr, _IONBF, 0);
  test_parse();
  test_mapping();
  test_idle_sends_no_overrides();
  test_arm_refusals();
  test_arm_sequence();
  test_arm_refused_by_fc();
  test_phone_signal_loss_lands();
  test_pocket_takeover();
  test_disarm_and_kill();
  test_second_phone();
  test_mode_requests();
  test_fc_link_loss();
  test_pocket_health_sampling();
  test_ignores_other_systems();
  test_socket_closed();
  test_kill_without_fc_link();
  test_phone_lost_while_arming();
  test_leaving_land();
  test_arm_right_after_landing();
  test_reclaim_is_for_the_pilot();
  test_stale_heartbeat();
  test_second_review_small();
  test_idle_page_does_not_take_over();
  test_held_throttle_does_not_take_over();
  test_stale_mode_answer();
  test_clock_wrap();
  std::printf("%d checks, %d failed\n", checks, fails);
  return fails ? 1 : 0;
}
