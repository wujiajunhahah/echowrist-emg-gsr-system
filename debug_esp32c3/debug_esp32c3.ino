/*
  ESP32-C3 SuperMini 调试测试代码
  用于验证设备和传感器连接
*/

void setup() {
  // 初始化串口
  Serial.begin(115200);
  delay(4000);  // ESP32-C3需要更长启动时间

  Serial.println("=== ESP32-C3 SuperMini Debug Test ===");
  Serial.println("Hardware: ESP32-C3 SuperMini (HW-466AB)");
  Serial.println("Testing device functionality...");
  Serial.println();

  // 测试引脚连接
  Serial.println("📌 Pin Configuration:");
  Serial.println("  EMG Sensor -> GPIO2");
  Serial.println("  GSR Sensor -> GPIO3");
  Serial.println();

  // 初始化引脚
  pinMode(2, INPUT);
  pinMode(3, INPUT);

  Serial.println("✅ Pin initialization complete");
  Serial.println("Starting sensor readings...");
  Serial.println("===============================");
}

void loop() {
  // 读取引脚值
  int emg_raw = analogRead(2);
  int gsr_raw = analogRead(3);

  // 输出原始ADC值
  Serial.print("EMG_RAW:");
  Serial.print(emg_raw);
  Serial.print(",GSR_RAW:");
  Serial.println(gsr_raw);

  // 添加一些诊断信息
  static int counter = 0;
  counter++;
  if (counter % 50 == 0) {  // 每5秒输出一次状态
    Serial.println("=== STATUS: ESP32-C3 Running ===");
  }

  delay(100);  // 10Hz输出频率
}