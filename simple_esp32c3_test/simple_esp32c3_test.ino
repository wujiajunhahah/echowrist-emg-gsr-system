/*
  极简ESP32-C3测试代码
  用于确认设备基本功能
*/

void setup() {
  Serial.begin(115200);  // 使用115200波特率
  delay(1000);           // 短延迟

  Serial.println("ESP32-C3 OK");
}

void loop() {
  Serial.println("LOOP");
  delay(1000);
}