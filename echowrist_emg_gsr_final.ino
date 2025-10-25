/*
  ==========================================
  EchoWrist 最终版 EMG/GSR 传感器系统
  支持外部供电的EMG传感器
  Seeed Studio XIAO ESP32C3

  ⚠️ 重要：EMG传感器需要外部供电！
  ==========================================

  硬件连接：
  --------
  EMG传感器 (Muscle Sensor v3) - 需要外部供电：
  - +Vs  → 外部电源正极 (9V-18V，或电池组)
  - GND  → 外部电源负极 + ESP32-C3 GND (共地！)
  - -Vs  → 外部电源负极 (如果使用双电源)
  - SIG  → XIAO D2 (GPIO2) - 信号线

  GSR传感器 (Grove GSR v1.2) - 使用ESP32供电：
  - VCC  → XIAO 3V3
  - GND  → XIAO GND
  - SIG  → XIAO D3 (GPIO3)

  ⚡ 电源要求：
  - EMG传感器：9V-18V外部电源（必需！）
  - GSR传感器：3.3V（来自ESP32）
  - 共地连接：必须将所有GND连接在一起！

  输出格式：EMG_ADC,GSR_ADC,EMG_VOLTAGE,GSR_CONDUCTANCE
  波特率：115200
  采样率：100Hz
*/

// ==================== 引脚定义 ====================
const int EMG_PIN = 2;      // D2 (GPIO2) - EMG传感器信号
const int GSR_PIN = 3;      // D3 (GPIO3) - GSR传感器信号

// ==================== 系统参数 ====================
const unsigned long BAUD_RATE = 115200;
const int SAMPLE_RATE_MS = 10;           // 10ms = 100Hz
const int ADC_RESOLUTION = 4095;         // 12位ADC最大值
const float VOLTAGE_REFERENCE = 3.3;     // ESP32 ADC参考电压3.3V

// ==================== 滤波参数 ====================
const int EMG_FILTER_SIZE = 5;           // EMG移动平均滤波
const int GSR_FILTER_SIZE = 10;          // GSR移动平均滤波
const float EMG_NOISE_THRESHOLD = 100.0; // EMG噪声阈值（适应外部供电）

// ==================== 校准参数 ====================
const int CALIBRATION_SAMPLES = 500;     // 5秒校准
const float EMG_CALIBRATION_TOLERANCE = 0.2; // EMG校准容差

// ==================== 数据结构 ====================
struct SensorData {
  int emg_raw;
  int gsr_raw;
  float emg_voltage;
  float gsr_conductance;
  unsigned long timestamp;
  bool emg_valid;
  bool gsr_valid;
};

// ==================== 全局变量 ====================
// 数据缓冲区
float emgBuffer[EMG_FILTER_SIZE];
float gsrBuffer[GSR_FILTER_SIZE];
int emgIndex = 0;
int gsrIndex = 0;

// 校准参数
float emgBaseline = 0.0;
float gsrBaseline = 0.0;
bool isCalibrated = false;
int calibrationCount = 0;

// 统计和诊断
unsigned long sampleCount = 0;
unsigned long lastOutputTime = 0;
float emgMax = 0.0;
float emgMin = ADC_RESOLUTION;
unsigned long emgValidCount = 0;
unsigned long emgInvalidCount = 0;

// 传感器状态
bool emgSensorOK = true;
bool gsrSensorOK = true;
unsigned long lastDiagnosticTime = 0;

// EMG信号特征
float emgSignalRange = 0.0;
float emgSignalMean = 0.0;
bool emgSignalDetected = false;

// ==================== 初始化设置 ====================
void setup() {
  // 初始化串口
  Serial.begin(BAUD_RATE);
  delay(2000);

  // 输出系统信息
  Serial.println();
  Serial.println("==============================================");
  Serial.println("🦾 EchoWrist 最终版 EMG/GSR 传感器系统");
  Serial.println("硬件: Seeed Studio XIAO ESP32C3");
  Serial.println("版本: v3.0 External Power Edition");
  Serial.println("==============================================");
  Serial.println("⚡ 重要提醒：");
  Serial.println("   🚨 EMG传感器需要外部9V-18V供电！");
  Serial.println("   🔌 确保所有GND共地连接！");
  Serial.println("==============================================");
  Serial.println("📋 传感器配置:");
  Serial.println("   EMG: Muscle Sensor v3 (Pin D2) - 外部供电");
  Serial.println("   GSR: Grove GSR v1.2 (Pin D3) - 3.3V供电");
  Serial.println("📊 数据规格:");
  Serial.println("   采样率: 100Hz");
  Serial.println("   ADC分辨率: 12位 (0-4095)");
  Serial.println("   输出格式: EMG_ADC,GSR_ADC,EMG_V,GSR_μS");
  Serial.println("==============================================");

  // 初始化引脚
  pinMode(EMG_PIN, INPUT);
  pinMode(GSR_PIN, INPUT);

  // 初始化缓冲区
  initializeBuffers();

  // 等待外部电源稳定
  Serial.println("⏳ 等待外部电源稳定...");
  delay(3000);

  // 执行传感器自检
  performSelfTest();

  // 开始校准
  startCalibration();

  // 设置初始时间戳
  lastOutputTime = millis();
  lastDiagnosticTime = millis();

  Serial.println("✅ 系统初始化完成！");
  Serial.println("🔄 开始数据采集...");
  Serial.println("==============================================");
}

// ==================== 主循环 ====================
void loop() {
  unsigned long currentTime = millis();

  // 定时采样
  if (currentTime - lastOutputTime >= SAMPLE_RATE_MS) {
    // 读取和处理传感器数据
    SensorData data = readSensors();

    // 处理数据
    processSensorData(data);

    // 输出数据
    outputData(data);

    // 更新统计
    updateStatistics(data);

    // 定期诊断
    if (currentTime - lastDiagnosticTime >= 5000) {  // 每5秒
      performDiagnostics();
      lastDiagnosticTime = currentTime;
    }

    lastOutputTime = currentTime;
  }
}

// ==================== 缓冲区初始化 ====================
void initializeBuffers() {
  for (int i = 0; i < EMG_FILTER_SIZE; i++) {
    emgBuffer[i] = VOLTAGE_REFERENCE / 2.0;  // 初始化为中间值
  }
  for (int i = 0; i < GSR_FILTER_SIZE; i++) {
    gsrBuffer[i] = 0.0;
  }

  emgIndex = 0;
  gsrIndex = 0;

  Serial.println("📦 数据缓冲区已初始化");
}

// ==================== 传感器自检 ====================
void performSelfTest() {
  Serial.println("🔍 执行传感器自检...");

  // 测试EMG传感器
  int emgTest = analogRead(EMG_PIN);
  Serial.print("   EMG初始读数: ");
  Serial.println(emgTest);

  if (emgTest >= ADC_RESOLUTION - 10) {
    emgSensorOK = false;
    Serial.println("❌ EMG传感器异常: 读取满值");
    Serial.println("💡 可能原因:");
    Serial.println("   1. 外部电源未连接或电压不足");
    Serial.println("   2. 信号线连接错误");
    Serial.println("   3. 传感器损坏");
    Serial.println("   4. 信号线短路到VCC");
  } else if (emgTest <= 10) {
    emgSensorOK = false;
    Serial.println("❌ EMG传感器异常: 读取零值");
    Serial.println("💡 可能原因:");
    Serial.println("   1. 信号线断路");
    Serial.println("   2. 信号线短路到GND");
    Serial.println("   3. 传感器未供电");
  } else {
    emgSensorOK = true;
    Serial.println("✅ EMG传感器自检通过");
  }

  // 测试GSR传感器
  int gsrTest = analogRead(GSR_PIN);
  Serial.print("   GSR初始读数: ");
  Serial.println(gsrTest);

  if (gsrTest >= ADC_RESOLUTION - 10 || gsrTest <= 10) {
    gsrSensorOK = false;
    Serial.println("❌ GSR传感器异常");
  } else {
    gsrSensorOK = true;
    Serial.println("✅ GSR传感器自检通过");
  }

  // 延迟稳定
  delay(100);
}

// ==================== 开始校准 ====================
void startCalibration() {
  Serial.println();
  Serial.println("🎯 开始传感器校准...");
  Serial.println("⚠️  请保持肌肉放松，不要移动手臂");
  Serial.println("⚠️  确保EMG传感器外部供电正常");
  Serial.print("⏳ 校准进度: ");

  calibrationCount = 0;
  emgBaseline = 0.0;
  gsrBaseline = 0.0;
  isCalibrated = false;
}

// ==================== 读取传感器数据 ====================
SensorData readSensors() {
  SensorData data;
  data.timestamp = millis();

  // 读取EMG传感器
  data.emg_raw = analogRead(EMG_PIN);
  data.emg_voltage = data.emg_raw * (VOLTAGE_REFERENCE / ADC_RESOLUTION);

  // 读取GSR传感器
  data.gsr_raw = analogRead(GSR_PIN);
  float gsrResistance = calculateGSRResistance(data.gsr_raw);
  data.gsr_conductance = 1.0 / gsrResistance * 1000000.0;  // 微西门子

  // 验证数据有效性
  data.emg_valid = validateEMGData(data.emg_raw);
  data.gsr_valid = validateGSRData(data.gsr_raw);

  // 实时传感器状态检查
  checkSensorHealth(data);

  return data;
}

// ==================== EMG数据验证 ====================
bool validateEMGData(int emgValue) {
  // 检查是否在合理范围内
  if (emgValue >= ADC_RESOLUTION - 10) {
    emgInvalidCount++;
    return false;  // 满值，无效
  } else if (emgValue <= 10) {
    emgInvalidCount++;
    return false;  // 零值，无效
  } else {
    emgValidCount++;
    return true;   // 正常范围
  }
}

// ==================== GSR数据验证 ====================
bool validateGSRData(int gsrValue) {
  return (gsrValue > 10 && gsrValue < ADC_RESOLUTION - 10);
}

// ==================== GSR电阻计算 ====================
float calculateGSRResistance(int rawValue) {
  // Grove GSR v1.2 官方公式
  // R = ((1024 + 2 × ADC) × 10000) / (512 - ADC)

  float numerator = (1024.0 + 2.0 * rawValue) * 10000.0;
  float denominator = 512.0 - rawValue;

  if (denominator <= 0) {
    return 500000.0;  // 防止除零，返回最大电阻
  }

  float resistance = numerator / denominator;

  // 限制在合理范围内
  if (resistance < 50000.0) resistance = 50000.0;
  if (resistance > 500000.0) resistance = 500000.0;

  return resistance;
}

// ==================== 传感器健康检查 ====================
void checkSensorHealth(SensorData data) {
  // EMG传感器健康检查
  if (!data.emg_valid) {
    emgSensorOK = false;
  } else if (data.emg_valid && emgValidCount > 10) {
    // 连续有效数据，恢复传感器状态
    emgSensorOK = true;
  }

  // GSR传感器健康检查
  if (!data.gsr_valid) {
    gsrSensorOK = false;
  } else {
    gsrSensorOK = true;
  }
}

// ==================== 处理传感器数据 ====================
void processSensorData(SensorData data) {
  // 只处理有效数据
  if (data.emg_valid) {
    // EMG滤波处理
    emgBuffer[emgIndex] = data.emg_voltage;
    emgIndex = (emgIndex + 1) % EMG_FILTER_SIZE;
    float emgFiltered = getAverage(emgBuffer, EMG_FILTER_SIZE);

    // 更新EMG信号特征
    updateEMGSignalCharacteristics(emgFiltered);
  }

  if (data.gsr_valid) {
    // GSR滤波处理
    gsrBuffer[gsrIndex] = data.gsr_conductance;
    gsrIndex = (gsrIndex + 1) % GSR_FILTER_SIZE;
    float gsrFiltered = getAverage(gsrBuffer, GSR_FILTER_SIZE);
  }

  // 校准阶段处理
  if (!isCalibrated && data.emg_valid && data.gsr_valid) {
    float emgFiltered = getAverage(emgBuffer, EMG_FILTER_SIZE);
    float gsrFiltered = getAverage(gsrBuffer, GSR_FILTER_SIZE);
    processCalibration(emgFiltered, gsrFiltered);
  }

  // 更新全局变量
  sampleCount++;
}

// ==================== 更新EMG信号特征 ====================
void updateEMGSignalCharacteristics(float emgValue) {
  static float emgSum = 0.0;
  static int emgCount = 0;

  emgSum += emgValue;
  emgCount++;

  // 计算平均值
  emgSignalMean = emgSum / emgCount;

  // 计算信号范围
  static float emgMaxSignal = 0.0;
  static float emgMinSignal = VOLTAGE_REFERENCE;

  if (emgValue > emgMaxSignal) emgMaxSignal = emgValue;
  if (emgValue < emgMinSignal) emgMinSignal = emgValue;

  emgSignalRange = emgMaxSignal - emgMinSignal;

  // 检测到有效EMG信号
  if (emgSignalRange > 0.1) {  // 100mV变化
    emgSignalDetected = true;
  }
}

// ==================== 校准处理 ====================
void processCalibration(float emgValue, float gsrValue) {
  // 跳过异常EMG值
  if (emgValue > VOLTAGE_REFERENCE * 0.95 || emgValue < VOLTAGE_REFERENCE * 0.05) {
    Serial.println("\n⚠️  检测到EMG异常值，跳过本次校准样本");
    return;
  }

  // 累积校准数据
  emgBaseline = (emgBaseline * calibrationCount + emgValue) / (calibrationCount + 1);
  gsrBaseline = (gsrBaseline * calibrationCount + gsrValue) / (calibrationCount + 1);
  calibrationCount++;

  // 进度显示
  if (calibrationCount % 50 == 0) {
    Serial.print(".");
  }

  // 校准完成检查
  if (calibrationCount >= CALIBRATION_SAMPLES) {
    completeCalibration();
  }
}

// ==================== 完成校准 ====================
void completeCalibration() {
  isCalibrated = true;

  Serial.println();
  Serial.println();
  Serial.println("✅ 校准完成！");
  Serial.println("📊 校准结果:");
  Serial.print("   EMG基线电压: ");
  Serial.print(emgBaseline, 4);
  Serial.println("V");
  Serial.print("   GSR基线电导: ");
  Serial.print(gsrBaseline, 2);
  Serial.println(" μS");

  // 校准质量评估
  if (emgBaseline < 0.2 || emgBaseline > VOLTAGE_REFERENCE * 0.8) {
    Serial.println("⚠️  EMG基线异常，建议检查:");
    Serial.println("   1. 外部电源电压是否正确");
    Serial.println("   2. 电极片贴附是否良好");
    Serial.println("   3. 传感器连接是否正确");
  }

  if (emgSignalDetected) {
    Serial.println("✅ 检测到EMG信号，传感器工作正常");
  } else {
    Serial.println("⚠️  未检测到明显EMG信号，建议:");
    Serial.println("   1. 移动或收缩相关肌肉");
    Serial.println("   2. 检查电极片接触");
    Serial.println("   3. 调整传感器增益");
  }

  Serial.println("🚀 系统准备就绪，开始实时监测！");
  Serial.println("==============================================");
}

// ==================== 移动平均滤波 ====================
float getAverage(float buffer[], int size) {
  float sum = 0.0;
  for (int i = 0; i < size; i++) {
    sum += buffer[i];
  }
  return sum / size;
}

// ==================== 输出数据 ====================
void outputData(SensorData data) {
  // 只输出有效数据
  if (!data.emg_valid || !data.gsr_valid) {
    return;  // 跳过无效数据
  }

  // CSV格式输出: EMG_ADC,GSR_ADC,EMG_VOLTAGE,GSR_CONDUCTANCE
  Serial.print(data.emg_raw);
  Serial.print(",");
  Serial.print(data.gsr_raw);
  Serial.print(",");
  Serial.print(data.emg_voltage, 4);
  Serial.print(",");
  Serial.print(data.gsr_conductance, 2);
  Serial.println();
}

// ==================== 更新统计信息 ====================
void updateStatistics(SensorData data) {
  // 更新EMG极值（只统计有效数据）
  if (data.emg_valid) {
    if (data.emg_raw > emgMax) emgMax = data.emg_raw;
    if (data.emg_raw < emgMin) emgMin = data.emg_raw;
  }
}

// ==================== 定期诊断 ====================
void performDiagnostics() {
  Serial.println();
  Serial.println("🔍 系统诊断报告");
  Serial.println("--------------------------------");

  // 基本统计
  Serial.print("📈 采样总数: ");
  Serial.println(sampleCount);

  // EMG状态
  Serial.print("💪 EMG传感器: ");
  Serial.print(emgSensorOK ? "✅ 正常" : "❌ 异常");
  if (emgSignalDetected) {
    Serial.print(" (检测到信号)");
  }
  Serial.print(" | 范围: ");
  Serial.print(emgMin);
  Serial.print("-");
  Serial.print(emgMax);
  Serial.print(" | 有效率: ");
  Serial.print(emgValidCount * 100.0 / (emgValidCount + emgInvalidCount), 1);
  Serial.println("%");

  // GSR状态
  Serial.print("🖐️  GSR传感器: ");
  Serial.println(gsrSensorOK ? "✅ 正常" : "❌ 异常");

  // 校准状态
  Serial.print("🎯 校准状态: ");
  Serial.println(isCalibrated ? "✅ 已完成" : "⏳ 进行中");

  if (isCalibrated) {
    Serial.print("📊 当前基线: EMG=");
    Serial.print(emgBaseline, 4);
    Serial.print("V, GSR=");
    Serial.print(gsrBaseline, 2);
    Serial.println(" μS");

    Serial.print("📊 信号特征: 范围=");
    Serial.print(emgSignalRange, 4);
    Serial.print("V, 平均=");
    Serial.print(emgSignalMean, 4);
    Serial.println("V");
  }

  // 性能指标
  Serial.print("⚡ 系统运行时间: ");
  Serial.print(millis() / 1000);
  Serial.println("秒");

  Serial.println("--------------------------------");

  // EMG异常分析
  float invalidRate = emgInvalidCount * 100.0 / (emgValidCount + emgInvalidCount);
  if (invalidRate > 50.0) {
    Serial.println("🚨 警告: EMG传感器数据异常率高");
    Serial.println("💡 紧急建议:");
    Serial.println("   1. 检查外部电源连接（最重要！）");
    Serial.println("   2. 确认电源电压在9V-18V范围内");
    Serial.println("   3. 检查所有GND共地连接");
    Serial.println("   4. 验证EMG传感器型号和规格");
  } else if (invalidRate > 10.0) {
    Serial.println("⚠️  注意: EMG传感器偶尔异常");
    Serial.println("💡 建议:");
    Serial.println("   1. 检查电源稳定性");
    Serial.println("   2. 改善电极片接触");
    Serial.println("   3. 远离电磁干扰源");
  } else if (emgSignalDetected) {
    Serial.println("✅ EMG传感器工作良好，信号正常");
  } else {
    Serial.println("🤔 EMG传感器连接正常但信号微弱");
    Serial.println("💡 建议:");
    Serial.println("   1. 尝试移动或收缩肌肉");
    Serial.println("   2. 检查电极片贴附位置");
    Serial.println("   3. 调整传感器增益设置");
  }

  Serial.println("==============================================");
}