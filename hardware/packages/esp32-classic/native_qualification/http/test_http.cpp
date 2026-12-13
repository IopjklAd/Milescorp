#include "http_server.h"
#include <iostream>

static_assert(sizeof(unsigned long) == 4, "This firmware uses a 32-bit millis clock");
unsigned long clockMs;

std::string hexEncode(const std::string& value) {
  constexpr char digits[] = "0123456789abcdef";
  std::string hex;
  for (unsigned char ch : value) {
    hex += digits[ch >> 4];
    hex += digits[ch & 15];
  }
  return hex;
}

void request(HttpServer& server, const char* label, HTTPMethod method, String path, String input = {}) {
  auto& network = *WebServer::active;
  network.method = method;
  network.path = path;
  network.input = input;
  network.headers.clear();
  network.status = 0;
  server.handleClient();
  const auto contentType = network.headers.find("Content-Type");
  std::cout << label << '\t' << network.status << '\t' << network.type.value
            << '\t' << network.headers.count("Content-Type")
            << '\t' << (contentType != network.headers.end() ? contentType->second : "") << '\t'
            << hexEncode(network.response.value) << '\n';
}

int main() {
  WifiManager wifi;
  wifi.begin();
  HttpServer server(wifi);
  server.begin();
  if (WebServer::active->port != 80 || WebServer::active->routes.size() != 9) return 1;

  request(server, "root", HTTP_GET, "/");
  request(server, "ping", HTTP_GET, "/api/ping");
  request(server, "health_off", HTTP_GET, "/api/health");
  request(server, "initial", HTTP_GET, "/api/sensors");
  clockMs = 100;
  WiFi.connected = true;
  wifi.update();
  request(server, "health_on", HTTP_GET, "/api/health");
  request(server, "status", HTTP_GET, "/api/status");
  request(server, "telemetry1", HTTP_GET, "/api/telemetry");
  request(server, "telemetry2", HTTP_GET, "/api/telemetry");
  request(server, "capabilities", HTTP_GET, "/api/capabilities");
  WiFi.connected = false;
  clockMs = 10000;
  wifi.update();
  WiFi.connected = true;
  clockMs = 10050;
  wifi.update();
  request(server, "reconnected", HTTP_GET, "/api/status");

  request(server, "missing", HTTP_GET, "/missing\"\\\t");
  request(server, "wrong_method", HTTP_GET, "/api/echo");
  request(server, "wrong_health_method", HTTP_POST, "/api/health");
  request(server, "echo_valid", HTTP_POST, "/api/echo", R"({"x":"quote\"\\\t\u0001","n":-1.25e2})");
  request(server, "echo_empty", HTTP_POST, "/api/echo");
  request(server, "echo_large", HTTP_POST, "/api/echo", std::string("{\"x\":\"") + std::string(1017, 'a') + "\"}");
  request(server, "echo_limit", HTTP_POST, "/api/echo", std::string("{\"x\":\"") + std::string(1016, 'a') + "\"}");
  request(server, "echo_escape", HTTP_POST, "/api/echo", R"({"x":"\q"})");
  request(server, "echo_zero", HTTP_POST, "/api/echo", R"({"x":01})");
  request(server, "echo_negative_zeroes", HTTP_POST, "/api/echo", R"({"x":-00})");
  request(server, "echo_control", HTTP_POST, "/api/echo", "{\"x\":\"\x01\"}");
  request(server, "echo_whitespace", HTTP_POST, "/api/echo", "\v{}");
  request(server, "echo_nonfinite", HTTP_POST, "/api/echo", R"({"x":NaN})");
  request(server, "echo_trailing", HTTP_POST, "/api/echo", R"({"x":[1,]})");

  DistanceReading distance{true, true, 310, 18, UINT32_MAX - 100, 0, {}};
  ButtonReading button{true, true, 0, 7, UINT32_MAX - 100, {}};
  server.setDistanceReading(distance);
  server.setButtonReading(button);
  clockMs = 50;
  request(server, "wrap", HTTP_GET, "/api/sensors");
  clockMs = 4898;
  request(server, "before_stale", HTTP_GET, "/api/sensors");
  clockMs = 4899;
  request(server, "at_stale", HTTP_GET, "/api/sensors");
  clockMs = 4900;
  request(server, "after_stale", HTTP_GET, "/api/sensors");
  distance.sampled_at_ms = clockMs;
  distance.sequence++;
  distance.valid = false;
  distance.distance_mm = 4001;
  distance.range_status = 5;
  distance.error = "range\"\\\n";
  button.sampled_at_ms = clockMs;
  button.sequence++;
  button.reading = 1;
  server.setDistanceReading(distance);
  server.setButtonReading(button);
  request(server, "invalid", HTTP_GET, "/api/sensors");
  distance.range_status = 255;
  server.setDistanceReading(distance);
  request(server, "no_target", HTTP_GET, "/api/sensors");
  distance.available = false;
  distance.error = "I2C timeout";
  server.setDistanceReading(distance);
  button.available = false;
  server.setButtonReading(button);
  request(server, "transport_error", HTTP_GET, "/api/sensors");
  request(server, "actuators", HTTP_GET, "/api/actuators");
  request(server, "actuators_post", HTTP_POST, "/api/actuators");
  MotionReading motion;
  motion.valid = motion.available = motion.changed = true;
  motion.sequence = UINT32_MAX;
  motion.changed_at_ms = motion.sampled_at_ms = UINT32_MAX - 100;
  motion.reading = 1;
  server.setMotionReading(motion);
  clockMs = 50;
  request(server, "moving", HTTP_GET, "/api/sensors");
  clockMs = 4899;
  request(server, "expired", HTTP_GET, "/api/sensors");
}
