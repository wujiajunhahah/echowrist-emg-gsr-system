/*
  ESP32-C3 SuperMini 完整测试文件
  硬件: ESP32-C3 SuperMini (HW-466AB)

  传感器连接:
  - EMG模块: +Vs→3V3, GND→G, -Vs→G, SIG→GPIO2
  - GSR模块: VCC→3V3, GND→G, SIG→GPIO3

  输出格式: RAW_EMG,RAW_GSR
  波特率: 115200
*/

void setup() {
  // 初始化串口
  Serial.begin(115200);
  delay(5000);  // 长延迟确保ESP32-C3完全启动

  Serial.println("=== ESP32-C3 SuperMini Test ===");
  Serial.println("Hardware: ESP32-C3 SuperMini (HW-466AB)");
  Serial.println("Firmware Version: 1.0");
  Serial.println();

  Serial.println("🔌 Pin Configuration:");
  Serial.println("  EMG Sensor  -> GPIO2");
  Serial.println("  GSR Sensor  -> GPIO3");
  Serial.println();

  // 初始化引脚
  pinMode(2, INPUT);  // EMG
  pinMode(3, INPUT);  // GSR

  Serial.println("✅ Pin initialization complete");
  Serial.println("🔍 Starting sensor readings...");
  Serial.println("==============================");
}

void loop() {
  // 读取传感器原始ADC值
  int emgRaw = analogRead(2);   // GPIO2 - EMG
  int gsrRaw = analogRead(3);   // GPIO3 - GSR

  // 输出格式: EMG,GSR
  Serial.print("RAW:");
  Serial.print(emgRaw);
  Serial.print(",");
  Serial.println(gsrRaw);

  // 添加状态指示
  static int counter = 0;
  counter++;
  if (counter % 100 == 0) {  // 每100次循环输出一次状态 (约1秒)
    Serial.println("📡 ESP32-C3 is running normally");
  }

  delay(10);  // 100Hz采样率
}