#pragma once
#include "Arduino.h"
#include <functional>
#include <map>
#include <stdexcept>
enum HTTPMethod { HTTP_GET, HTTP_POST };

class WebServer {
 public:
  using Handler = std::function<void()>;
  using Route = std::pair<HTTPMethod, std::string>;
  static inline WebServer* active = nullptr;
  explicit WebServer(uint16_t port) : port(port) {}
  void begin() { active = this; }
  void on(const char* path, HTTPMethod method, Handler handler) {
    if (!routes.emplace(Route{method, path}, std::move(handler)).second)
      throw std::logic_error("duplicate route");
  }
  void onNotFound(Handler handler) { missing = std::move(handler); }
  String arg(const char* name) const { return std::string(name) == "plain" ? input : String(); }
  String uri() const { return path; }
  void sendHeader(const String& key, const String& value) { headers.emplace(key.value, value.value); }
  void send(int code, const String& mime, const String& body) {
    if (status != 0) throw std::logic_error("multiple HTTP replies");
    status = code;
    type = mime;
    response = body;
    sendHeader("Content-Type", mime);
  }
  void handleClient() {
    auto route = routes.find({method, path.value});
    (route == routes.end() ? missing : route->second)();
  }
  uint16_t port;
  std::map<Route, Handler> routes;
  Handler missing;
  HTTPMethod method;
  String path, input, response, type;
  std::multimap<std::string, std::string> headers;
  int status = 0;
};
