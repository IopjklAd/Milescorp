#pragma once
#include <cstdint>
#include <cstddef>
#include <string>
class String : public std::string {
public:
  using std::string::string;
  using std::string::operator=;
  String() = default;
  explicit String(unsigned int value)
    : std::string(std::to_string(value)) {}
};
constexpr int LOW=0, HIGH=1, OUTPUT=1;
extern uint32_t fakeTime;
extern int resetLevel;
inline unsigned long millis() { return fakeTime; }
inline void pinMode(int,int) {}
inline void digitalWrite(int,int v) { resetLevel=v; }