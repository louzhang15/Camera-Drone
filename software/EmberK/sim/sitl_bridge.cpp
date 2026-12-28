// sitl_bridge.cpp - runs EmberK/bridge.h on a PC against ArduCopter SITL, in place of the XIAO.
//   stdin   the page's WebSocket text messages, one per line (sim/fly.py plays the phone)
//   stdout  status JSON at 5 Hz, the same text the XIAO sends to the page
//   TCP     the flight controller's SERIAL1 (SITL default 127.0.0.1:5762), in place of the UART
// Build and run with "make sim" from software/EmberK.
#include "bridge.h"
#include <arpa/inet.h>
#include <chrono>
#include <cstdio>
#include <fcntl.h>
#include <poll.h>
#include <string>
#include <sys/socket.h>
#include <unistd.h>

static uint32_t now_ms() {
  using namespace std::chrono;
  return (uint32_t)duration_cast<milliseconds>(steady_clock::now().time_since_epoch()).count();
}

int main(int argc, char **argv) {
  const char *host = argc > 1 ? argv[1] : "127.0.0.1";
  int port = argc > 2 ? atoi(argv[2]) : 5762;
  int sock = -1;
  sockaddr_in a = {};
  a.sin_family = AF_INET;
  a.sin_port = htons((uint16_t)port);
  inet_pton(AF_INET, host, &a.sin_addr);
  for (int i = 0; i < 100; i++) {  // SITL opens SERIAL1 a moment after it starts
    sock = socket(AF_INET, SOCK_STREAM, 0);
    if (connect(sock, (sockaddr *)&a, sizeof(a)) == 0) break;
    close(sock); sock = -1; usleep(100000);
  }
  if (sock < 0) { std::fprintf(stderr, "sitl_bridge: cannot connect to %s:%d\n", host, port); return 2; }
  fcntl(sock, F_SETFL, O_NONBLOCK);
  fcntl(0, F_SETFL, O_NONBLOCK);
  setvbuf(stdout, nullptr, _IOLBF, 0);

  emberk::Bridge bridge;
  std::string line;
  int src = 1;  // which phone socket the stdin lines come from
  uint32_t next_tick = now_ms(), next_status = now_ms();
  for (;;) {
    pollfd fds[2] = {{sock, POLLIN, 0}, {0, POLLIN, 0}};
    poll(fds, 2, 5);
    uint32_t now = now_ms();
    uint8_t buf[512];
    ssize_t n;
    while ((n = read(sock, buf, sizeof(buf))) > 0)
      for (ssize_t i = 0; i < n; i++) bridge.on_fc_byte(buf[i], now);
    if (n == 0) return 0;  // simulator closed
    while ((n = read(0, buf, sizeof(buf))) > 0) {
      for (ssize_t i = 0; i < n; i++) {
        if (buf[i] != '\n') { line += (char)buf[i]; continue; }
        // "#close": the phone's WebSocket closed. The next lines come from a new socket.
        if (line == "#close") { bridge.forget(src); src++; line.clear(); continue; }
        emberk::Msg m = emberk::parse_msg(line.c_str(), line.size());
        bridge.apply(m, now, src);
        if (m.type == emberk::MsgType::PING) std::printf("{\"pong\":%.0f}\n", m.num);
        line.clear();
      }
    }
    if (n == 0) return 0;  // phone script closed stdin
    if ((int32_t)(now - next_tick) >= 0) {
      next_tick += 20;
      if ((int32_t)(now - next_tick) > 100) next_tick = now;  // do not burst after a stall
      uint8_t out[emberk::Bridge::OUT_MAX];
      size_t len = bridge.tick(now, out);
      if (len && write(sock, out, len) < 0) return 0;
    }
    if ((int32_t)(now - next_status) >= 0) {
      next_status = now + 200;
      char js[512];
      bridge.status_json(js, sizeof(js), now);
      std::puts(js);
    }
  }
}
