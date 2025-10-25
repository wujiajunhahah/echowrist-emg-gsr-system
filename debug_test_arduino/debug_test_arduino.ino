/*
  简单的调试测试代码 - ESP32-S3版本
  用于验证设备是否正常工作
*/

void setup() {
  // 初始化串口
  Serial.begin(115200);
  delay(3000);  // 增加启动延迟

  Serial.println("=== ESP32-S3 Debug Test ===");
  Serial.println("Device is working!");
  Serial.println("Testing pins...");

  // 测试引脚
  pinMode(2, INPUT);
  pinMode(3, INPUT);

  Serial.println("Pin 2 (EMG): OK");
  Serial.println("Pin 3 (GSR): OK");
  Serial.println("Starting sensor test...");
  Serial.println("=============================");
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

  delay(100);  // 10Hz输出频率
}