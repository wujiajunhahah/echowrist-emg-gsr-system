/*
  ESP32-C3 SuperMini 参考测试代码
  基于您的参考代码和硬件配置
*/

void setup() {
  Serial.begin(9600);  // 使用9600波特率确保兼容性
  delay(3000);         // 等待ESP32-C3完全启动

  Serial.println("ESP32-C3 START");
  Serial.println("Hardware: ESP32-C3 SuperMini (HW-466AB)");
  Serial.println("Testing GPIO2 (EMG) and GPIO3 (GSR)");

  // 初始化引脚
  pinMode(2, INPUT);  // EMG
  pinMode(3, INPUT);  // GSR

  Serial.println("Pins initialized");
  Serial.println("Starting sensor readings...");
}

void loop() {
  // 读取传感器
  int emgValue = analogRead(2);  // GPIO2 - EMG
  int gsrValue = analogRead(3);  // GPIO3 - GSR

  // 输出格式: EMG,GSR
  Serial.print(emgValue);
  Serial.print(",");
  Serial.println(gsrValue);

  delay(10);  // 100Hz采样率
}