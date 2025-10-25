/*
  ==========================================
  EchoWrist 完整版 EMG/GSR 传感器系统
  Seeed Studio XIAO ESP32C3
  ==========================================

  硬件连接：
  --------
  EMG传感器 (Advancer Technologies Muscle Sensor v3):
  - +Vs  → XIAO 3V3
  - GND  → XIAO GND
  - -Vs  → XIAO GND
  - SIG  → XIAO D2 (GPIO2)

  GSR传感器 (Grove GSR v1.2):
  - VCC  → XIAO 3V3
  - GND  → XIAO GND
  - SIG  → XIAO D3 (GPIO3)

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
const float VOLTAGE_REFERENCE = 3.3;     // 参考电压3.3V

// ==================== 滤波参数 ====================
const int EMG_FILTER_SIZE = 5;           // EMG移动平均滤波
const int GSR_FILTER_SIZE = 10;          // GSR移动平均滤波
const float EMG_NOISE_THRESHOLD = 50.0;  // EMG噪声阈值

// ==================== 校准参数 ====================
const int CALIBRATION_SAMPLES = 500;     // 5秒校准 (500 * 10ms)
const float EMG_CALIBRATION_TOLERANCE = 0.1;  // EMG校准容差

// ==================== 数据结构 ====================
struct SensorData {
  int emg_raw;
  int gsr_raw;
  float emg_voltage;
  float gsr_conductance;
  unsigned long timestamp;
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
unsigned long emgActivityCount = 0;

// 传感器状态
bool emgSensorOK = true;
bool gsrSensorOK = true;
unsigned long lastDiagnosticTime = 0;

// ==================== 初始化设置 ====================
void setup() {
  // 初始化串口
  Serial.begin(BAUD_RATE);
  delay(2000);

  // 输出系统信息
  Serial.println();
  Serial.println("==============================================");
  Serial.println("🦾 EchoWrist 完整版 EMG/GSR 传感器系统");
  Serial.println("硬件: Seeed Studio XIAO ESP32C3");
  Serial.println("版本: v2.0 Professional");
  Serial.println("==============================================");
  Serial.println("📋 传感器配置:");
  Serial.println("   EMG: Muscle Sensor v3 (Pin D2)");
  Serial.println("   GSR: Grove GSR v1.2 (Pin D3)");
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
    emgBuffer[i] = 0.0;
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
  if (emgTest >= ADC_RESOLUTION - 10 || emgTest <= 10) {
    emgSensorOK = false;
    Serial.println("❌ EMG传感器异常: 读取值超出正常范围");
  } else {
    Serial.println("✅ EMG传感器自检通过");
  }

  // 测试GSR传感器
  int gsrTest = analogRead(GSR_PIN);
  if (gsrTest >= ADC_RESOLUTION - 10 || gsrTest <= 10) {
    gsrSensorOK = false;
    Serial.println("❌ GSR传感器异常: 读取值超出正常范围");
  } else {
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
  Serial.print("⏳ 校准进度: ");

  calibrationCount = 0;
  emgBaseline = 0.0;
  gsrBaseline = 0.0;
  isCalibrated = false;
}

// ==================== 读取传感器数据 ====================
SensorData readSensors() {
  SensorData data;

  // 读取原始ADC值
  data.emg_raw = analogRead(EMG_PIN);
  data.gsr_raw = analogRead(GSR_PIN);
  data.timestamp = millis();

  // 转换为电压
  data.emg_voltage = data.emg_raw * (VOLTAGE_REFERENCE / ADC_RESOLUTION);

  // 计算GSR电阻和电导
  float gsrResistance = calculateGSRResistance(data.gsr_raw);
  data.gsr_conductance = 1.0 / gsrResistance * 1000000.0;  // 微西门子

  // 实时传感器状态检查
  checkSensorHealth(data);

  return data;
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
  if (data.emg_raw >= ADC_RESOLUTION - 10) {
    emgSensorOK = false;
    emgActivityCount++;
  } else if (data.emg_raw > 100 && data.emg_raw < ADC_RESOLUTION - 100) {
    emgSensorOK = true;
  }

  // GSR传感器健康检查
  if (data.gsr_raw <= 10 || data.gsr_raw >= ADC_RESOLUTION - 10) {
    gsrSensorOK = false;
  } else {
    gsrSensorOK = true;
  }
}

// ==================== 处理传感器数据 ====================
void processSensorData(SensorData data) {
  // EMG滤波处理
  emgBuffer[emgIndex] = data.emg_voltage;
  emgIndex = (emgIndex + 1) % EMG_FILTER_SIZE;
  float emgFiltered = getAverage(emgBuffer, EMG_FILTER_SIZE);

  // GSR滤波处理
  gsrBuffer[gsrIndex] = data.gsr_conductance;
  gsrIndex = (gsrIndex + 1) % GSR_FILTER_SIZE;
  float gsrFiltered = getAverage(gsrBuffer, GSR_FILTER_SIZE);

  // 校准阶段处理
  if (!isCalibrated) {
    processCalibration(emgFiltered, gsrFiltered);
  }

  // 更新全局变量
  sampleCount++;
}

// ==================== 校准处理 ====================
void processCalibration(float emgValue, float gsrValue) {
  // 跳过异常EMG值
  if (emgValue > VOLTAGE_REFERENCE * 0.9) {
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
  if (emgBaseline < 0.1 || emgBaseline > VOLTAGE_REFERENCE * 0.8) {
    Serial.println("⚠️  EMG基线异常，建议检查传感器连接");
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
  // CSV格式输出: EMG_ADC,GSR_ADC,EMG_VOLTAGE,GSR_CONDUCTANCE
  Serial.print("DATA:");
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
  // 更新EMG极值
  if (data.emg_raw > emgMax) emgMax = data.emg_raw;
  if (data.emg_raw < emgMin) emgMin = data.emg_raw;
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
  Serial.print(" | 范围: ");
  Serial.print(emgMin);
  Serial.print("-");
  Serial.print(emgMax);
  Serial.print(" | 满值次数: ");
  Serial.println(emgActivityCount);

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
  }

  // 性能指标
  Serial.print("⚡ 系统运行时间: ");
  Serial.print(millis() / 1000);
  Serial.println("秒");

  Serial.println("--------------------------------");

  // EMG异常分析
  if (emgActivityCount > sampleCount * 0.8) {
    Serial.println("🚨 警告: EMG传感器频繁输出满值");
    Serial.println("💡 建议: 检查以下项目:");
    Serial.println("   1. EMG传感器信号线连接");
    Serial.println("   2. 传感器供电是否正常");
    Serial.println("   3. 电极片是否正确贴附");
    Serial.println("   4. 传感器是否损坏");
  }

  Serial.println("==============================================");
}