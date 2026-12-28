// bridge.h - EMBER Revision K phone-to-flight-controller bridge, plain C++ (no Arduino, no ESP-IDF).
//
// The same file builds into the XIAO sketch, the PC unit tests (tests/bridge_test.cpp) and the
// simulator harness (sim/sitl_bridge.cpp). Every function takes the time as an argument.
//
// What it does: turns iPhone stick messages into MAVLink RC_CHANNELS_OVERRIDE for channels 1 to 4,
// sends arm, disarm and mode commands, and reads battery, attitude and status back.
// It never writes channels 5 and up, so every Pocket switch stays with the Pocket.
//
// Behaviour checked against ArduCopter 4.7.3 source and SITL (sim/report.md):
//   GCS_Common.cpp handle_rc_channels_override  only sysid MAV_GCS_SYSID is accepted; channels 1-8:
//                                               65535 = leave alone, 0 = give back to the receiver.
//   RC_Channel.cpp  RC_OVERRIDE_ENABLE (46)     switch low: ArduPilot drops and ignores overrides.
//   radio.cpp       read_radio                  overrides count as RC input, so with the Pocket off
//                                               the radio failsafe starts 1 s after overrides stop.
//   GCS.cpp         SYS_STATUS RC_RECEIVER      healthy = no radio failsafe. Overrides hide a lost
//                                               Pocket, so its health is sampled while none are sent.
//   events.cpp      failsafe_gcs_check          no heartbeat from MAV_GCS_SYSID for 5 s while armed:
//                                               Land (FS_GCS_ENABLE 5, FS_OPTIONS 0). tick() sends that
//                                               heartbeat every second, so a dead XIAO lands the drone.
#pragma once
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <MAVLink.h>

namespace emberk {

// ArduCopter flight mode numbers (ArduCopter/mode.h).
static const uint32_t MODE_STABILIZE = 0, MODE_ALT_HOLD = 2, MODE_LAND = 9;
static const float    FORCE_DISARM_MAGIC = 21196.0f;  // MAV_CMD_COMPONENT_ARM_DISARM param2

struct Config {
  float    tilt_scale       = 0.7f;   // full roll/pitch stick = this share of ATC_ANGLE_MAX
  float    yaw_scale        = 0.7f;   // full yaw stick = this share of PILOT_Y_RATE
  float    roll_sign        = +1.0f;  // stick right -> channel 1 above 1500 -> right side down
  float    pitch_sign       = -1.0f;  // stick forward -> channel 2 below 1500 -> nose down
  float    yaw_sign         = +1.0f;  // stick right -> channel 4 above 1500 -> clockwise from above
  float    stick_deadband   = 0.05f;
  float    throttle_deadband = 0.03f; // throttle at or below this sends 1000 (ArduPilot zero throttle)
  float    arm_max_throttle = 0.03f;  // arming refused unless the throttle is at or below this
  uint32_t link_timeout_ms  = 500;    // no stick message this long: Land, give the sticks back
  uint32_t fc_timeout_ms    = 2500;   // no heartbeat this long: flight controller link is down
  uint32_t pocket_settle_ms = 2000;   // quiet time after an override before RC health means the Pocket
  uint32_t arm_wait_ms      = 3000;   // give up an arm request after this long
  uint8_t  switch_channel   = 7;      // Pocket switch carrying RC7_OPTION 46
  uint16_t switch_on_pwm    = 1700;   // at or above: phone allowed
  uint16_t match_pwm        = 60;     // phone throttle must be this close to take over in the air
  uint8_t  sysid            = 255;    // must equal MAV_GCS_SYSID on the flight controller
};

struct Sticks {
  float throttle = 0;  // 0..1, left stick vertical, stays where it is left
  float yaw = 0;       // -1..1, left stick horizontal, right = +
  float roll = 0;      // -1..1, right stick horizontal, right = +
  float pitch = 0;     // -1..1, right stick vertical, forward (up) = +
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

inline uint16_t axis_pwm(float v, float sign, float scale, float deadband) {
  float x = apply_deadband(clampf(v, -1, 1), deadband) * sign * clampf(scale, 0, 1);
  return (uint16_t)lroundf(1500.0f + 500.0f * x);
}

inline uint16_t throttle_pwm(float t, float deadband) {
  t = clampf(t, 0, 1);
  if (t <= deadband) return 1000;
  return (uint16_t)lroundf(1000.0f + 1000.0f * (t - deadband) / (1.0f - deadband));
}

// ---- WebSocket text protocol (page -> XIAO) ----------------------------------------
//   "S,<seq>,<throttle>,<yaw>,<roll>,<pitch>"   sticks, 30 Hz
//   "A,1" arm, "A,0" disarm (refused by ArduPilot in the air)
//   "K,1"                                        kill: forced disarm, motors stop at once
//   "M,<mode>"                                   0 Stabilize, 2 AltHold, 9 Land
//   "P,<number>"                                 ping; the XIAO answers {"pong":<number>}
//   "R,<framesize>"                              video size: "QVGA" | "HVGA" | "VGA"
enum class MsgType : uint8_t { BAD, STICKS, ARM, DISARM, KILL, MODE, PING, RES };

struct Msg {
  MsgType type = MsgType::BAD;
  Sticks sticks;
  double num = 0;      // ping value or mode number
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
  if (len < 3 || len >= sizeof(tmp)) return m;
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
    m.sticks.throttle = clampf((float)v[1], 0, 1);
    m.sticks.yaw      = clampf((float)v[2], -1, 1);
    m.sticks.roll     = clampf((float)v[3], -1, 1);
    m.sticks.pitch    = clampf((float)v[4], -1, 1);
    m.type = MsgType::STICKS;
  } else if (kind == 'A') {
    if (p[0] == '1' && p[1] == 0) m.type = MsgType::ARM;
    else if (p[0] == '0' && p[1] == 0) m.type = MsgType::DISARM;
  } else if (kind == 'K') {
    if (p[0] == '1' && p[1] == 0) m.type = MsgType::KILL;
  } else if (kind == 'M') {
    if (parse_num(p, m.num) && *p == 0 &&
        (m.num == MODE_STABILIZE || m.num == MODE_ALT_HOLD || m.num == MODE_LAND)) m.type = MsgType::MODE;
  } else if (kind == 'P') {
    if (parse_num(p, m.num) && *p == 0) m.type = MsgType::PING;
  } else if (kind == 'R') {
    size_t n = strlen(p);
    if (n > 0 && n < sizeof(m.res)) { memcpy(m.res, p, n + 1); m.type = MsgType::RES; }
  }
  return m;
}

// ---- Bridge -------------------------------------------------------------------------

class Bridge {
 public:
  static const size_t OUT_MAX = 512;  // tick() never writes more than this

  explicit Bridge(const Config &cfg = Config()) : cfg_(cfg) {}

  const Config &config() const { return cfg_; }
  bool engaged() const { return engaged_; }       // phone sticks are being sent
  bool armed() const { return armed_; }
  uint32_t mode() const { return mode_; }
  const char *last_reject() const { return reject_; }
  uint32_t link_loss_count() const { return link_loss_; }

  // Applies one parsed phone message. src identifies the phone (socket fd).
  // Returns false when it was refused; last_reject() says why (empty for ignored sticks).
  bool apply(const Msg &m, uint32_t now, int src) {
    switch (m.type) {
      case MsgType::STICKS:
        // While one phone flies, sticks from any other phone are dropped.
        if (engaged_ && src != pilot_src_) return false;
        // The page holds its throttle with no finger on it. Only a throttle that changes is a pilot's act.
        if (src != sticks_src_) thr_moved_ = false;   // another phone, or the same page on a new socket
        else if (m.sticks.throttle != sticks_.throttle) { thr_moved_ = true; thr_moved_ms_ = now; }
        sticks_ = m.sticks; sticks_src_ = src; last_sticks_ms_ = now; have_sticks_ = true;
        return true;
      case MsgType::ARM:    return request_arm(now, src);
      case MsgType::DISARM:  // any phone. A plain disarm never replaces a KILL that is still repeating.
        if (!(disarm_force_ && disarm_tries_)) { disarm_tries_ = 1; disarm_force_ = false; }
        return true;
      case MsgType::KILL:    // any phone. Sent on the next tick, also right after a plain disarm.
        disarm_tries_ = 6; disarm_force_ = true; dis_sent_ = false;
        return true;
      case MsgType::MODE:   return request_mode((uint32_t)m.num, now, src);
      default:              return true;  // PING and RES belong to the caller
    }
  }

  // The phone's socket closed. The next phone may get the same number, so stop trusting it now:
  // a flying phone is treated as lost on the next tick (Land, sticks back to the Pocket).
  void forget(int src) {
    if (src == sticks_src_) { have_sticks_ = false; sticks_src_ = -1; }
    if (src == pilot_src_) pilot_src_ = -2;  // matches no socket
    if (src == reclaim_src_) reclaim_src_ = -2;
  }

  // One byte from the flight controller UART.
  void on_fc_byte(uint8_t b, uint32_t now) {
    mavlink_message_t msg;
    if (!mavlink_parse_char(MAVLINK_COMM_0, b, &msg, &parse_status_)) return;
    if (msg.msgid == MAVLINK_MSG_ID_HEARTBEAT) {
      mavlink_heartbeat_t hb;
      mavlink_msg_heartbeat_decode(&msg, &hb);
      if (hb.autopilot == MAV_AUTOPILOT_INVALID || hb.type == MAV_TYPE_GCS) return;  // another ground station
      fc_sys_ = msg.sysid; fc_comp_ = msg.compid; fc_seen_ = true; last_hb_ms_ = now;
      armed_ = (hb.base_mode & MAV_MODE_FLAG_SAFETY_ARMED) != 0;
      mode_ = hb.custom_mode;
      return;
    }
    if (!fc_seen_ || msg.sysid != fc_sys_ || msg.compid != fc_comp_) return;
    switch (msg.msgid) {
      case MAVLINK_MSG_ID_SYS_STATUS: {
        mavlink_sys_status_t s;
        mavlink_msg_sys_status_decode(&msg, &s);
        volt_mv_ = s.voltage_battery; curr_ca_ = s.current_battery; pct_ = s.battery_remaining;
        prearm_ok_ = (s.onboard_control_sensors_health & MAV_SYS_STATUS_PREARM_CHECK) != 0;
        have_sys_ = true; last_sys_ms_ = now;
        // RC health describes the Pocket only when no override has been sent for a while.
        if (!have_override_ || (uint32_t)(now - last_override_ms_) >= cfg_.pocket_settle_ms) {
          const uint32_t rc = MAV_SYS_STATUS_SENSOR_RC_RECEIVER;
          pocket_ok_ = (s.onboard_control_sensors_present & rc) && (s.onboard_control_sensors_health & rc);
          have_pocket_ = true; pocket_ms_ = now;
        }
        break;
      }
      case MAVLINK_MSG_ID_ATTITUDE: {
        mavlink_attitude_t a;
        mavlink_msg_attitude_decode(&msg, &a);
        roll_ = clampf(a.roll, -4, 4); pitch_ = clampf(a.pitch, -4, 4); yaw_ = clampf(a.yaw, -4, 4);  // NaN would break the JSON
        have_att_ = true; last_att_ms_ = now;
        break;
      }
      case MAVLINK_MSG_ID_RC_CHANNELS: {
        mavlink_rc_channels_t r;
        mavlink_msg_rc_channels_decode(&msg, &r);
        const uint16_t ch[8] = {r.chan1_raw, r.chan2_raw, r.chan3_raw, r.chan4_raw,
                                r.chan5_raw, r.chan6_raw, r.chan7_raw, r.chan8_raw};
        memcpy(rc_, ch, sizeof(rc_));
        have_rc_ = true; last_rc_ms_ = now;
        break;
      }
      case MAVLINK_MSG_ID_COMMAND_ACK: {
        mavlink_command_ack_t a;
        mavlink_msg_command_ack_decode(&msg, &a);
        bool ok = a.result == MAV_RESULT_ACCEPTED;
        if (a.command == MAV_CMD_COMPONENT_ARM_DISARM) {
          if (arming_ && arm_sent_ && !ok) { arming_ = false; drop_control(); reject("flight controller refused to arm"); }
          else if (!arming_ && ok) disarm_tries_ = 0;       // disarm accepted, heartbeat confirms within 1 s
          else if (!arming_ && armed_) reject("in flight: hold KILL to stop the motors");
        } else if (a.command == MAV_CMD_DO_SET_MODE && mode_sent_ && !mode_auto_) {
          // Only an answer to this phone's latest request counts. The automatic Land ignores
          // answers (one may belong to an older request) and repeats until the heartbeat shows Land.
          mode_tries_ = 0;
          if (!ok) reject("mode change refused");
        }
        break;
      }
      case MAVLINK_MSG_ID_STATUSTEXT: {
        mavlink_statustext_t t;
        mavlink_msg_statustext_decode(&msg, &t);
        if (t.severity > MAV_SEVERITY_WARNING) break;  // keep warnings and worse for the page
        size_t n = 0;
        for (; n < sizeof(t.text) && t.text[n]; n++) {
          char c = t.text[n];
          text_[n] = (c < 0x20 || c > 0x7e || c == '"' || c == '\\') ? ' ' : c;  // JSON-safe
        }
        text_[n] = 0;
        text_n_++;
        break;
      }
      default: break;
    }
  }

  // Call every 20 ms. Writes the MAVLink bytes to send now into out (OUT_MAX bytes); returns the count.
  size_t tick(uint32_t now, uint8_t out[OUT_MAX]) {
    size_t n = 0;
    const bool fc = fc_alive(now);
    const bool fresh = have_sticks_ && (uint32_t)(now - last_sticks_ms_) <= cfg_.link_timeout_ms;

    // Leaving Land in the air puts the throttle stick back in charge. request_mode() checks the
    // phone's throttle first. A change this phone did not ask for came from the Pocket's mode
    // switch, so the Pocket gets the sticks. Armed and Land together means a landing in progress
    // (ArduPilot does not arm in Land); a mode picked on the ground before arming is not this case.
    if (leave_land_ && (uint32_t)(now - leave_land_ms_) > 2000) leave_land_ = false;
    if (was_landing_ && armed_ && mode_ != MODE_LAND) {
      // by_phone: the new mode is one this phone asked for in the last 2 s (two quick taps count both).
      bool by_phone = leave_land_ && mode_ < 32 && ((leave_mask_ >> mode_) & 1u);
      if (engaged_ && !by_phone) drop_control();
      leave_land_ = false; reclaim_src_ = -2;
    }
    was_landing_ = armed_ && mode_ == MODE_LAND;
    if (!armed_) reclaim_src_ = -2;

    if (engaged_) {
      if (!fc) {
        // The flight controller went silent. Its wire to the XIAO may be the only broken one, so
        // Land goes out blind for 2 s, then the sticks go back to the Pocket.
        if (armed_) auto_land();
        drop_control();
      } else if (!fresh) {
        // Phone signal lost. Land, and give the sticks to the Pocket. No Pocket: ArduPilot's own
        // radio failsafe follows 1 s later and keeps landing. An arm command already sent counts
        // as armed: the heartbeat that confirms it can be 0.25 s behind.
        if (armed_ || (arming_ && arm_sent_)) {
          auto_land();
          reclaim_src_ = pilot_src_;  // only this phone, on this socket, may steer the landing again
          link_loss_++;
        }
        drop_control();
      } else if (have_rc_ && !switch_on()) {
        arming_ = false; drop_control();           // Pocket took over; ArduPilot already ignores us
      } else if (arming_) {
        if (armed_) arming_ = false;
        else if ((uint32_t)(now - arm_start_ms_) > cfg_.arm_wait_ms) {
          arming_ = false; drop_control(); reject("no answer from the flight controller");
        }
      } else if (!armed_) {
        drop_control();                            // landed and disarmed
      }
    } else if (fc && armed_ && fresh && rc_fresh(now) && switch_on()) {
      // Armed and flown by the Pocket, switch on PHONE. Take over without a throttle jump: the
      // phone throttle must match. One exception: the phone that lost its signal may steer again
      // during the Land that followed, because Land ignores the throttle stick.
      int diff = (int)throttle_pwm(sticks_.throttle, cfg_.throttle_deadband) - (int)rc_[2];
      bool reclaim = reclaim_src_ >= 0 && sticks_src_ == reclaim_src_ && mode_ == MODE_LAND;
      // An open page rests at throttle 0. It must not take over when the Pocket's throttle is
      // also at the bottom (on the ground, or a throttle chop in Stabilize).
      bool touched = sticks_.throttle > cfg_.arm_max_throttle;
      // A matched throttle alone shows no wish to fly: a page that reconnects, or a phone the Pocket
      // just took the flight from, still holds its old value. The pilot must have moved the throttle
      // in the last 2 s, after this phone connected or last had the sticks.
      bool moved = thr_moved_ && (uint32_t)(now - thr_moved_ms_) <= 2000;
      if (reclaim || (touched && moved && rc_is_pocket() && abs(diff) <= (int)cfg_.match_pwm)) {
        engaged_ = true; pilot_src_ = sticks_src_;
      }
    }

    if (!hb_sent_ || (uint32_t)(now - last_hb_out_ms_) >= 1000) {
      mavlink_message_t m;
      mavlink_msg_heartbeat_pack(cfg_.sysid, COMP, &m, MAV_TYPE_GCS, MAV_AUTOPILOT_INVALID, 0, 0, MAV_STATE_ACTIVE);
      n += mavlink_msg_to_send_buffer(out + n, &m);
      hb_sent_ = true; last_hb_out_ms_ = now;
    }
    // KILL and DISARM go out even with no heartbeat: the wire from the flight controller may be
    // the only broken one. They end on an accepted answer or when the tries run out, so a
    // KILL never fires later.
    if (disarm_tries_ && (!dis_sent_ || (uint32_t)(now - last_dis_ms_) >= 250)) {
      arming_ = false;
      n += command(out + n, MAV_CMD_COMPONENT_ARM_DISARM, 0, disarm_force_ ? FORCE_DISARM_MAGIC : 0);
      disarm_tries_--; dis_sent_ = true; last_dis_ms_ = now;
    }
    if (fc) {
      // Ask for telemetry until it flows (also after a flight controller reboot).
      bool stale = !have_sys_ || !have_att_ || !have_rc_ || (uint32_t)(now - last_sys_ms_) > 1500 ||
                   (uint32_t)(now - last_att_ms_) > 1500 || (uint32_t)(now - last_rc_ms_) > 1500;
      if (stale && (!req_sent_ || (uint32_t)(now - last_req_ms_) >= 1000)) {
        n += command(out + n, MAV_CMD_SET_MESSAGE_INTERVAL, MAVLINK_MSG_ID_SYS_STATUS, 500000);
        n += command(out + n, MAV_CMD_SET_MESSAGE_INTERVAL, MAVLINK_MSG_ID_ATTITUDE, 100000);
        n += command(out + n, MAV_CMD_SET_MESSAGE_INTERVAL, MAVLINK_MSG_ID_RC_CHANNELS, 100000);
        // Heartbeat carries armed and mode. At the default 1 Hz the page lags a disarm by up to 1 s.
        n += command(out + n, MAV_CMD_SET_MESSAGE_INTERVAL, MAVLINK_MSG_ID_HEARTBEAT, 250000);
        req_sent_ = true; last_req_ms_ = now;
      }
    } else if (!mode_auto_) {
      mode_tries_ = 0;  // a phone's mode request never waits for the link; the blind Land still goes out
    }

    // Sticks go out before any mode command of this tick, so the new mode finds the phone's throttle.
    if (engaged_ || release_frames_) {
      const uint16_t keep = UINT16_MAX;  // channels 5-8: leave with the Pocket
      uint16_t c[4] = {0, 0, 0, 0};      // 0 = give the channel back to the receiver
      if (engaged_) {
        c[0] = axis_pwm(sticks_.roll, cfg_.roll_sign, cfg_.tilt_scale, cfg_.stick_deadband);
        c[1] = axis_pwm(sticks_.pitch, cfg_.pitch_sign, cfg_.tilt_scale, cfg_.stick_deadband);
        c[2] = throttle_pwm(sticks_.throttle, cfg_.throttle_deadband);
        c[3] = axis_pwm(sticks_.yaw, cfg_.yaw_sign, cfg_.yaw_scale, cfg_.stick_deadband);
        // Land ignores the throttle stick. With channel 3 given back, the Pocket's throttle is
        // already in charge when its mode switch leaves Land.
        if (mode_ == MODE_LAND && !leave_land_) c[2] = 0;
      } else {
        release_frames_--;
      }
      mavlink_message_t m;
      mavlink_msg_rc_channels_override_pack(cfg_.sysid, COMP, &m, fc_sys_, fc_comp_, c[0], c[1], c[2], c[3],
                                            keep, keep, keep, keep, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0);
      n += mavlink_msg_to_send_buffer(out + n, &m);
      have_override_ = true; last_override_ms_ = now;
    }

    // A mode request ends when a heartbeat that arrived after its command shows the mode. An older
    // heartbeat proves nothing: an earlier command may still have been on the wire.
    if (mode_tries_ && mode_sent_ && mode_ == mode_want_ && (int32_t)(last_hb_ms_ - last_cmd_ms_) > 0) mode_tries_ = 0;
    if (mode_tries_ && (!cmd_sent_ || (uint32_t)(now - last_cmd_ms_) >= 250)) {
      n += command(out + n, MAV_CMD_DO_SET_MODE, MAV_MODE_FLAG_CUSTOM_MODE_ENABLED, (float)mode_want_);
      mode_tries_--; cmd_sent_ = true; mode_sent_ = true; last_cmd_ms_ = now;
    }
    // The arm command goes out after 150 ms of overrides, so ArduPilot checks the phone throttle.
    if (arming_ && !arm_sent_ && (uint32_t)(now - arm_start_ms_) >= 150) {
      n += command(out + n, MAV_CMD_COMPONENT_ARM_DISARM, 1, 0);
      arm_sent_ = true;
    }
    return n;
  }

  // Status for the page. ctl: who holds the sticks.
  int status_json(char *buf, size_t n, uint32_t now) const {
    const bool fc = fc_alive(now);
    const char *ctl = engaged_ ? "phone" : (fc && armed_ ? "pocket" : "idle");
    int pocket = have_pocket_ && (uint32_t)(now - pocket_ms_) <= 3000 ? (pocket_ok_ ? 1 : 0) : -1;
    return snprintf(buf, n,
        "{\"fc\":%d,\"arm\":%d,\"mode\":%lu,\"ctl\":\"%s\",\"sw\":%d,\"rc\":%d,\"pre\":%d,"
        "\"v\":%.2f,\"a\":%.1f,\"pct\":%d,\"roll\":%.1f,\"pitch\":%.1f,\"yaw\":%.0f,\"thr\":%u,"
        "\"rej\":\"%s\",\"rejn\":%lu,\"txt\":\"%s\",\"txtn\":%lu,\"fs\":%lu}",
        fc ? 1 : 0, fc && armed_ ? 1 : 0, (unsigned long)mode_, ctl,
        have_rc_ ? (switch_on() ? 1 : 0) : -1, pocket, have_sys_ ? (prearm_ok_ ? 1 : 0) : -1,
        have_sys_ && volt_mv_ != UINT16_MAX ? volt_mv_ / 1000.0 : -1.0,
        have_sys_ && curr_ca_ >= 0 ? curr_ca_ / 100.0 : -1.0, have_sys_ ? (int)pct_ : -1,
        roll_ * 57.29578, pitch_ * 57.29578, yaw_ * 57.29578, have_rc_ ? (unsigned)rc_[2] : 0u,
        reject_, (unsigned long)reject_n_, text_, (unsigned long)text_n_, (unsigned long)link_loss_);
  }

 private:
  static const uint8_t COMP = MAV_COMP_ID_ONBOARD_COMPUTER;

  bool fc_alive(uint32_t now) const { return fc_seen_ && (uint32_t)(now - last_hb_ms_) <= cfg_.fc_timeout_ms; }
  bool rc_fresh(uint32_t now) const { return have_rc_ && (uint32_t)(now - last_rc_ms_) <= 1500; }
  bool switch_on() const {
    uint8_t i = cfg_.switch_channel;
    return i >= 5 && i <= 8 && rc_[i - 1] >= cfg_.switch_on_pwm;
  }
  void reject(const char *why) { reject_ = why; reject_n_++; }
  // RC_CHANNELS echoes our own override until 0.1 s after the last one. Only a later sample is the Pocket's.
  bool rc_is_pocket() const { return !have_override_ || (int32_t)(last_rc_ms_ - last_override_ms_) >= 100; }
  void drop_control() {
    if (engaged_) release_frames_ = 3;
    engaged_ = false; pilot_src_ = -1;
    thr_moved_ = false;                 // taking the sticks again needs a new throttle move
    arming_ = false;                    // an arm request never outlives the phone's hold on the sticks
    if (!mode_auto_) mode_tries_ = 0;   // nor does a mode request still waiting to be sent
  }
  void auto_land() {
    mode_want_ = MODE_LAND; mode_tries_ = 8; mode_auto_ = true; mode_sent_ = false;
    cmd_sent_ = false;  // send now, not 250 ms after an earlier mode command
  }

  size_t command(uint8_t *out, uint16_t cmd, float p1, float p2) {
    mavlink_message_t m;
    mavlink_msg_command_long_pack(cfg_.sysid, COMP, &m, fc_sys_, fc_comp_, cmd, 0, p1, p2, 0, 0, 0, 0, 0);
    return mavlink_msg_to_send_buffer(out, &m);
  }

  // Arming checks the flight controller cannot do. ArduPilot adds its own pre-arm checks
  // (battery, sensors, throttle) and its refusal text reaches the page as "txt".
  bool request_arm(uint32_t now, int src) {
    if (!fc_alive(now)) { reject("no flight controller link"); return false; }
    if (armed_) {
      if (engaged_ && src == pilot_src_) return true;
      reject(engaged_ ? "another phone is flying" : "already armed by the Pocket");
      return false;
    }
    if (arming_) return true;
    if (!have_sticks_ || (uint32_t)(now - last_sticks_ms_) > cfg_.link_timeout_ms) { reject("no stick link"); return false; }
    if (src != sticks_src_) { reject("another phone sent the last sticks"); return false; }
    if (sticks_.throttle > cfg_.arm_max_throttle) { reject("throttle not at bottom"); return false; }
    if (!have_pocket_ || (uint32_t)(now - pocket_ms_) > 3000) { reject("checking the Pocket radio, try again in 2 s"); return false; }
    if (!pocket_ok_) { reject("Pocket radio not seen: switch it on"); return false; }
    if (!rc_fresh(now)) { reject("no RC data from the flight controller"); return false; }
    if (!switch_on()) { reject("Pocket switch is on POCKET"); return false; }
    // The Pocket's sticks apply the moment it takes over or the XIAO stops.
    if (!rc_is_pocket()) { reject("checking the Pocket throttle, try again"); return false; }  // clears in 0.2 s
    if (rc_[2] > 1100) { reject("Pocket throttle not at bottom"); return false; }
    arming_ = true; arm_sent_ = false; arm_start_ms_ = now;
    engaged_ = true; pilot_src_ = src;
    disarm_tries_ = 0;
    return true;
  }

  bool request_mode(uint32_t mode, uint32_t now, int src) {
    if (!fc_alive(now)) { reject("no flight controller link"); return false; }
    if (armed_ && !engaged_) { reject("Pocket has control"); return false; }
    if (engaged_ && src != pilot_src_) { reject("another phone is flying"); return false; }  // also while arming
    // Leaving Land in the air applies the throttle stick at once. Mid stick holds height in
    // AltHold and is near hover in Stabilize; a stick left at the bottom would drop the drone.
    if (armed_ && mode_ == MODE_LAND && mode != MODE_LAND) {
      if (sticks_.throttle < 0.4f || sticks_.throttle > 0.6f) { reject("set the throttle to the middle first"); return false; }
      if (!leave_land_) leave_mask_ = 0;
      if (mode < 32) leave_mask_ |= 1u << mode;
      leave_land_ = true; leave_land_ms_ = now;
    }
    mode_want_ = mode; mode_tries_ = 4; mode_auto_ = false; mode_sent_ = false;
    return true;
  }

  Config cfg_;
  mavlink_status_t parse_status_ = {};

  // phone
  Sticks sticks_;
  int sticks_src_ = -1, pilot_src_ = -1;
  bool have_sticks_ = false, thr_moved_ = false;
  uint32_t last_sticks_ms_ = 0, thr_moved_ms_ = 0;

  // flight controller
  uint8_t fc_sys_ = 1, fc_comp_ = 1;
  bool fc_seen_ = false, armed_ = false;
  uint32_t mode_ = 0, last_hb_ms_ = 0;
  bool have_sys_ = false, have_att_ = false, have_rc_ = false, prearm_ok_ = false;
  uint32_t last_sys_ms_ = 0, last_att_ms_ = 0, last_rc_ms_ = 0;
  uint16_t volt_mv_ = UINT16_MAX;
  int16_t curr_ca_ = -1;
  int8_t pct_ = -1;
  float roll_ = 0, pitch_ = 0, yaw_ = 0;
  uint16_t rc_[8] = {0};
  bool have_pocket_ = false, pocket_ok_ = false;
  uint32_t pocket_ms_ = 0;
  char text_[51] = {0};
  uint32_t text_n_ = 0;

  // control
  bool engaged_ = false, arming_ = false, arm_sent_ = false;
  uint32_t arm_start_ms_ = 0;
  uint8_t release_frames_ = 0;
  bool have_override_ = false, hb_sent_ = false, req_sent_ = false, cmd_sent_ = false, dis_sent_ = false;
  uint32_t last_override_ms_ = 0, last_hb_out_ms_ = 0, last_req_ms_ = 0, last_cmd_ms_ = 0, last_dis_ms_ = 0;
  uint32_t mode_want_ = 0;
  uint8_t mode_tries_ = 0, disarm_tries_ = 0;
  bool mode_auto_ = false, disarm_force_ = false, mode_sent_ = false;
  bool was_landing_ = false, leave_land_ = false;
  uint32_t leave_land_ms_ = 0, leave_mask_ = 0;  // modes this phone asked for on its way out of Land
  int reclaim_src_ = -2;                          // phone that may steer the Land its own signal loss caused
  uint32_t link_loss_ = 0, reject_n_ = 0;
  const char *reject_ = "";
};

}  // namespace emberk
