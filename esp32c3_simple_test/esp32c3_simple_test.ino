/*
  ESP32-C3 极简测试 - 9600波特率
  确保基本通信工作
*/

void setup() {
  Serial.begin(9600);  // 使用9600波特率
  delay(1000);         // 短延迟

  Serial.println("ESP32-C3 START");
}

void loop() {
  Serial.println("LOOP");
  delay(1000);
}