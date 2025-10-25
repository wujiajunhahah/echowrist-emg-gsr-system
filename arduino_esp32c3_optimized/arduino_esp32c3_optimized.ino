/*
  EmotionHand Arduino 代码 - ESP32-C3 SuperMini优化版本
  基于实际传感器参考代码优化

  硬件: ESP32-C3 SuperMini (HW-466AB)

  传感器连接:
  1. EMG模块: Muscle Sensor v3 (基于参考EMG.ino)
     - +Vs → 3V3
     - GND → G
     - -Vs → G
     - SIG → GPIO2 (对应A0)

  2. GSR模块: Grove GSR v1.2 (基于参考AnalogReadSerial.ino)
     - VCC → 3V3
     - GND → G
     - SIG → GPIO3 (对应A2)

  输出格式: "EMG,GSR_Conductance"
  波特率: 115200 (基于EMG参考)
  采样率: 100Hz (基于参考的10ms延迟)
*/

// 引脚定义 - 基于ESP32-C3 SuperMini引脚排列
const int EMG_PIN = 2;  // GPIO2 (对应A0)
const int GSR_PIN = 3;  // GPIO3 (对应A2)

// 采样参数 - 基于参考代码
const unsigned long BAUD_RATE = 115200;  // 基于EMG参考
const int SAMPLE_DELAY_MS = 10;          // 基于EMG参考的10ms延迟
const int GSR_SAMPLES = 10;              // 基于GSR参考的10次采样
const int GSR_SAMPLE_DELAY = 5;          // 基于GSR参考的5ms延迟

// 校准参数
int emgBaseline = 0;
float gsrBaseline = 0.0;
bool calibrated = false;
const int CALIBRATION_SAMPLES = 100;  // 校准样本数

void setup() {
  // 初始化串口
  Serial.begin(BAUD_RATE);
  delay(2000);

  Serial.println("=== EmotionHand ESP32-C3 SuperMini ===");
  Serial.println("Based on reference sensor code");
  Serial.println("EMG: Muscle Sensor v3 (GPIO2)");
  Serial.println("GSR: Grove GSR v1.2 (GPIO3)");
  Serial.println("Baud Rate: 115200");
  Serial.println("Sample Rate: 100Hz");
  Serial.println("=============================");

  // 初始化引脚
  pinMode(EMG_PIN, INPUT);
  pinMode(GSR_PIN, INPUT);

  // 校准传感器
  Serial.println("Calibrating sensors...");
  calibrateSensors();

  Serial.println("System ready!");
  Serial.println("Format: EMG_Raw,GSR_Conductance(μS)");
  Serial.println("===============================");
}

void loop() {
  // 读取EMG信号 - 基于参考EMG.ino
  int emgValue = analogRead(EMG_PIN);

  // 读取GSR信号 - 基于参考AnalogReadSerial.ino
  float gsrConductance = readGSRConductance();

  // 输出数据
  Serial.print(emgValue);
  Serial.print(",");
  Serial.println(gsrConductance, 2);  // 保留2位小数

  delay(SAMPLE_DELAY_MS);
}

void calibrateSensors() {
  long emgSum = 0;
  float gsrSum = 0.0;

  for (int i = 0; i < CALIBRATION_SAMPLES; i++) {
    // 读取EMG
    emgSum += analogRead(EMG_PIN);

    // 读取GSR
    gsrSum += readGSRConductance();

    delay(SAMPLE_DELAY_MS);

    if (i % 20 == 0) {
      Serial.print(".");
    }
  }

  emgBaseline = emgSum / CALIBRATION_SAMPLES;
  gsrBaseline = gsrSum / CALIBRATION_SAMPLES;

  Serial.println();
  Serial.print("EMG Baseline: ");
  Serial.println(emgBaseline);
  Serial.print("GSR Baseline: ");
  Serial.print(gsrBaseline, 2);
  Serial.println(" μS");

  calibrated = true;
}

float readGSRConductance() {
  // 基于参考AnalogReadSerial.ino的10次采样平均
  long sum = 0;
  for (int i = 0; i < GSR_SAMPLES; i++) {
    int sensorValue = analogRead(GSR_PIN);
    sum += sensorValue;
    delay(GSR_SAMPLE_DELAY);
  }

  int gsr_average = sum / GSR_SAMPLES;

  // 基于皮肤电阻转化公式.txt
  // R = ((1024+2*ADC)*10000)/(512-ADC)
  // 电导率 = 1/R，转换为微西门子(μS)

  float numerator = (1024.0 + 2.0 * gsr_average) * 10000.0;
  float denominator = 512.0 - gsr_average;

  if (denominator <= 0) {
    return 0.1;  // 防止除零，返回最小电导率
  }

  float resistance = numerator / denominator;  // 欧姆
  float conductance = 1.0 / resistance * 1000000.0;  // 微西门子

  // 限制在合理范围内
  if (conductance < 0.1) {
    conductance = 0.1;
  } else if (conductance > 100.0) {
    conductance = 100.0;
  }

  return conductance;
}