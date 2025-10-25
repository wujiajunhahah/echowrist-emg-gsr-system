/*
  ESP32-C3 启动修复测试
  解决设备停留在引导模式的问题
*/

void setup() {
  // 尝试不同的串口配置
  Serial.begin(115200);

  // 长时间延迟确保完全启动
  delay(5000);

  // 发送明确的启动信号
  Serial.println("=== ESP32-C3 BOOT FIX ===");
  Serial.println("Device successfully started!");
  Serial.println("GPIO Pins:");
  Serial.println("  EMG (GPIO2): READY");
  Serial.println("  GSR (GPIO3): READY");

  // 配置引脚
  pinMode(2, INPUT);
  pinMode(3, INPUT);

  Serial.println("Setup complete!");
  Serial.println("=========================");
}

void loop() {
  // 读取引脚值（即使没有传感器也应该有读数）
  int emgValue = analogRead(2);
  int gsrValue = analogRead(3);

  // 输出原始ADC值
  Serial.print("RAW:");
  Serial.print(emgValue);
  Serial.print(",");
  Serial.println(gsrValue);

  // 每秒输出一次
  delay(1000);
}