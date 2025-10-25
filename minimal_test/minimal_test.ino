/*
  极简测试程序 - ESP32-S3
  仅测试基本串口输出功能
*/

void setup() {
  Serial.begin(9600);  // 使用9600波特率
  delay(5000);         // 长延迟确保启动

  Serial.println("=== ESP32-S3 TEST ===");
  Serial.println("Device is working!");
}

void loop() {
  Serial.println("LOOP TEST");
  delay(2000);
}