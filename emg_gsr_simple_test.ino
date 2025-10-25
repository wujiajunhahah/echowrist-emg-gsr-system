/*
  EMG/GSR 传感器测试代码
  根据官方教程简化版本

  输出格式: "EMG,GSR"
  波特率: 115200
  采样率: 100Hz
*/

// 引脚定义
const int EMG_PIN = 2;  // D2 (GPIO2)
const int GSR_PIN = 3;  // D3 (GPIO3)

void setup() {
  Serial.begin(115200);
  delay(2000);

  Serial.println("EMG/GSR Sensor Test");
  Serial.println("EMG: Pin D2, GSR: Pin D3");
  Serial.println("Format: EMG_RAW,GSR_RAW");
  Serial.println("========================");

  pinMode(EMG_PIN, INPUT);
  pinMode(GSR_PIN, INPUT);
}

void loop() {
  // 读取原始ADC值
  int emg_raw = analogRead(EMG_PIN);
  int gsr_raw = analogRead(GSR_PIN);

  // 输出原始值用于调试
  Serial.print(emg_raw);
  Serial.print(",");
  Serial.println(gsr_raw);

  delay(10);  // 100Hz采样率
}