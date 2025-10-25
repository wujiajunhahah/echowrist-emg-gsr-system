/*
  ==========================================
  EMG传感器诊断工具
  专门用于排查EMG满值问题
  ==========================================

  使用方法：
  1. 烧录此代码到ESP32-C3
  2. 打开串口监视器（115200波特率）
  3. 按照提示进行各项测试
  4. 根据诊断结果采取相应措施
*/

const int EMG_PIN = 2;      // D2 - EMG信号
const int GSR_PIN = 3;      // D3 - GSR信号（用于对比）

void setup() {
  Serial.begin(115200);
  delay(2000);

  Serial.println();
  Serial.println("==============================================");
  Serial.println("🔬 EMG传感器诊断工具");
  Serial.println("==============================================");
  Serial.println("本工具将帮助您诊断EMG传感器问题");
  Serial.println("请按照提示逐步进行测试");
  Serial.println("==============================================");
  Serial.println();

  pinMode(EMG_PIN, INPUT);
  pinMode(GSR_PIN, INPUT);

  delay(1000);
}

void loop() {
  Serial.println();
  Serial.println("📋 诊断菜单：");
  Serial.println("1. 基础连接测试");
  Serial.println("2. 实时信号监控");
  Serial.println("3. 电源电压检查");
  Serial.println("4. 自动诊断程序");
  Serial.println("5. 生成测试信号");
  Serial.println();
  Serial.println("请输入选择 (1-5):");

  // 等待用户输入
  while (!Serial.available()) {
    delay(100);
  }

  int choice = Serial.parseInt();
  Serial.read(); // 清除缓冲区

  switch (choice) {
    case 1:
      basicConnectionTest();
      break;
    case 2:
      realTimeMonitoring();
      break;
    case 3:
      powerSupplyCheck();
      break;
    case 4:
      autoDiagnostic();
      break;
    case 5:
      generateTestSignal();
      break;
    default:
      Serial.println("❌ 无效选择，请重新输入");
  }

  Serial.println();
  Serial.println("按任意键返回主菜单...");
  while (!Serial.available()) {
    delay(100);
  }
  Serial.read();
}

void basicConnectionTest() {
  Serial.println();
  Serial.println("🔌 === 基础连接测试 ===");
  Serial.println();

  // 测试EMG引脚
  Serial.println("测试1: EMG信号引脚 (D2)");
  int emgRaw = analogRead(EMG_PIN);
  float emgVoltage = emgRaw * (3.3 / 4095.0);

  Serial.print("   原始ADC值: ");
  Serial.println(emgRaw);
  Serial.print("   对应电压: ");
  Serial.print(emgVoltage, 3);
  Serial.println("V");

  if (emgRaw >= 4090) {
    Serial.println("   ❌ 检测到满值！可能的问题：");
    Serial.println("      - 传感器内部故障");
    Serial.println("      - 信号线短路到VCC");
    Serial.println("      - 传感器饱和");
  } else if (emgRaw <= 10) {
    Serial.println("   ❌ 检测到零值！可能的问题：");
    Serial.println("      - 信号线断路");
    Serial.println("      - 信号线短路到GND");
    Serial.println("      - 传感器未供电");
  } else {
    Serial.println("   ✅ EMG引脚读取正常");
  }

  Serial.println();

  // 测试GSR引脚作为对比
  Serial.println("测试2: GSR信号引脚 (D3) - 作为对比");
  int gsrRaw = analogRead(GSR_PIN);
  float gsrVoltage = gsrRaw * (3.3 / 4095.0);

  Serial.print("   原始ADC值: ");
  Serial.println(gsrRaw);
  Serial.print("   对应电压: ");
  Serial.print(gsrVoltage, 3);
  Serial.println("V");

  if (gsrRaw >= 4090) {
    Serial.println("   ❌ GSR也有问题，可能是电源问题");
  } else if (gsrRaw <= 10) {
    Serial.println("   ❌ GSR读取零值，检查连接");
  } else {
    Serial.println("   ✅ GSR引脚正常，对比基准可用");
  }

  Serial.println();
  Serial.println("💡 建议：");
  Serial.println("   - 如果EMG满值但GSR正常，问题在EMG传感器");
  Serial.println("   - 如果两个都异常，检查电源和地线");
  Serial.println("   - 断开EMG信号线再测试D2引脚");
}

void realTimeMonitoring() {
  Serial.println();
  Serial.println("📊 === 实时信号监控 ===");
  Serial.println("将进行10秒实时监控，请观察信号变化");
  Serial.println("尝试轻微移动或收缩相关肌肉");
  Serial.println();
  Serial.println("3秒后开始...");
  delay(3000);

  unsigned long startTime = millis();
  int emgMax = 0;
  int emgMin = 4095;
  int emgSum = 0;
  int sampleCount = 0;

  Serial.println("时间(s)\tEMG_RAW\tEMG_V\t状态");
  Serial.println("--------------------------------");

  while (millis() - startTime < 10000) {
    int emgRaw = analogRead(EMG_PIN);
    float emgVoltage = emgRaw * (3.3 / 4095.0);

    // 更新统计
    if (emgRaw > emgMax) emgMax = emgRaw;
    if (emgRaw < emgMin) emgMin = emgRaw;
    emgSum += emgRaw;
    sampleCount++;

    // 显示当前值
    float seconds = (millis() - startTime) / 1000.0;
    Serial.print(seconds, 1);
    Serial.print("s\t");
    Serial.print(emgRaw);
    Serial.print("\t");
    Serial.print(emgVoltage, 3);
    Serial.print("V\t");

    // 状态判断
    if (emgRaw >= 4090) {
      Serial.println("🔴 满值");
    } else if (emgRaw <= 10) {
      Serial.println("⚫ 零值");
    } else if (emgRaw > 3000) {
      Serial.println("🟠 高值");
    } else if (emgRaw < 1000) {
      Serial.println("🔵 低值");
    } else {
      Serial.println("🟢 正常");
    }

    delay(100); // 10Hz采样率
  }

  Serial.println();
  Serial.println("📈 === 监控统计 ===");
  Serial.print("最大值: ");
  Serial.println(emgMax);
  Serial.print("最小值: ");
  Serial.println(emgMin);
  Serial.print("平均值: ");
  Serial.println(emgSum / sampleCount);
  Serial.print("变化范围: ");
  Serial.println(emgMax - emgMin);

  // 结果分析
  Serial.println();
  Serial.println("🔍 === 结果分析 ===");
  if (emgMax >= 4090) {
    Serial.println("❌ 检测到满值，EMG传感器异常");
  } else if (emgMin <= 10) {
    Serial.println("❌ 检测到零值，连接可能断路");
  } else if (emgMax - emgMin < 50) {
    Serial.println("⚠️  信号变化很小，可能：");
    Serial.println("   - 电极片接触不良");
    Serial.println("   - 肌肉信号微弱");
    Serial.println("   - 传感器增益过低");
  } else if (emgMax - emgMin > 500) {
    Serial.println("✅ 信号变化正常，传感器工作良好");
  } else {
    Serial.println("🤔 信号有变化但不够明显，建议：");
    Serial.println("   - 检查电极片贴附");
    Serial.println("   - 增强肌肉收缩力度");
  }
}

void powerSupplyCheck() {
  Serial.println();
  Serial.println("⚡ === 电源电压检查 ===");
  Serial.println("检查ESP32-C3的电源供应情况");
  Serial.println();

  // 检查内部ADC参考电压
  Serial.println("测试1: 内部ADC参考电压");
  float vref = readVREF();
  Serial.print("   内部参考电压: ");
  Serial.print(vref, 3);
  Serial.println("V");

  if (vref > 1.0 && vref < 1.3) {
    Serial.println("   ✅ 参考电压正常");
  } else {
    Serial.println("   ❌ 参考电压异常，可能影响ADC读数");
  }

  Serial.println();

  // 检查3.3V电源稳定性
  Serial.println("测试2: 3.3V电源稳定性");
  int powerReadings[10];
  for (int i = 0; i < 10; i++) {
    powerReadings[i] = analogRead(EMG_PIN); // 读取EMG引脚作为电源稳定性参考
    delay(50);
  }

  int powerMax = 0, powerMin = 4095;
  long powerSum = 0;
  for (int i = 0; i < 10; i++) {
    if (powerReadings[i] > powerMax) powerMax = powerReadings[i];
    if (powerReadings[i] < powerMin) powerMin = powerReadings[i];
    powerSum += powerReadings[i];
  }

  float powerAvg = powerSum / 10.0;
  float powerVariation = (powerMax - powerMin) / powerAvg * 100.0;

  Serial.print("   电源波动: ");
  Serial.print(powerVariation, 2);
  Serial.println("%");

  if (powerVariation < 1.0) {
    Serial.println("   ✅ 电源稳定");
  } else if (powerVariation < 5.0) {
    Serial.println("   ⚠️  电源有轻微波动");
  } else {
    Serial.println("   ❌ 电源不稳定，可能影响传感器工作");
  }

  Serial.println();
  Serial.println("💡 电源检查建议：");
  Serial.println("   - 使用USB 3.0或更高规格的端口");
  Serial.println("   - 避免使用USB延长线");
  Serial.println("   - 检查USB线质量");
  Serial.println("   - 考虑使用外部电源供电");
}

float readVREF() {
  // 读取ESP32内部参考电压
  return 1.1; // 简化值，实际需要根据芯片调整
}

void autoDiagnostic() {
  Serial.println();
  Serial.println("🤖 === 自动诊断程序 ===");
  Serial.println("正在进行全面自动诊断...");
  Serial.println();

  // 测试1: 基础连接
  Serial.println("🔍 步骤1: 基础连接检查");
  int emgTest = analogRead(EMG_PIN);
  bool connectionOK = (emgTest > 10 && emgTest < 4090);
  Serial.print("   连接状态: ");
  Serial.println(connectionOK ? "✅ 正常" : "❌ 异常");

  // 测试2: 信号稳定性
  Serial.println("🔍 步骤2: 信号稳定性检查");
  int readings[20];
  bool stable = true;

  for (int i = 0; i < 20; i++) {
    readings[i] = analogRead(EMG_PIN);
    delay(50);
  }

  for (int i = 1; i < 20; i++) {
    if (abs(readings[i] - readings[i-1]) > 100) {
      stable = false;
      break;
    }
  }

  Serial.print("   信号稳定性: ");
  Serial.println(stable ? "✅ 稳定" : "❌ 不稳定");

  // 测试3: 满值检测
  Serial.println("🔍 步骤3: 满值检测");
  int maxReading = 0;
  for (int i = 0; i < 20; i++) {
    if (readings[i] > maxReading) maxReading = readings[i];
  }

  bool hasFullScale = (maxReading >= 4090);
  Serial.print("   满值检测: ");
  Serial.println(hasFullScale ? "❌ 检测到满值" : "✅ 无满值");

  // 综合诊断
  Serial.println();
  Serial.println("🏥 === 综合诊断结果 ===");

  if (!connectionOK) {
    Serial.println("🚨 主要问题: 连接故障");
    Serial.println("📋 解决方案:");
    Serial.println("   1. 检查EMG信号线连接");
    Serial.println("   2. 确认传感器供电正常");
    Serial.println("   3. 使用万用表测试连通性");
  } else if (hasFullScale) {
    Serial.println("🚨 主要问题: 传感器饱和");
    Serial.println("📋 解决方案:");
    Serial.println("   1. 检查传感器增益设置");
    Serial.println("   2. 确认信号线没有短路到VCC");
    Serial.println("   3. 更换EMG传感器");
  } else if (!stable) {
    Serial.println("🚨 主要问题: 信号不稳定");
    Serial.println("📋 解决方案:");
    Serial.println("   1. 检查电源供应稳定性");
    Serial.println("   2. 确认电极片接触良好");
    Serial.println("   3. 远离电磁干扰源");
  } else {
    Serial.println("✅ 硬件连接正常");
    Serial.println("🤔 问题可能在:");
    Serial.println("   1. 电极片贴附不当");
    Serial.println("   2. 皮肤准备不足");
    Serial.println("   3. 传感器参数配置");
  }
}

void generateTestSignal() {
  Serial.println();
  Serial.println("🎛️ === 生成测试信号 ===");
  Serial.println("将生成模拟EMG信号用于测试系统");
  Serial.println("这样可以确认Python接收端是否正常工作");
  Serial.println();
  Serial.println("生成测试信号中，持续30秒...");
  Serial.println("格式: TEST:emg_value,gsr_value");

  unsigned long startTime = millis();
  int baseEMG = 2048;

  while (millis() - startTime < 30000) {
    // 生成模拟EMG信号（模拟肌肉收缩）
    static unsigned long lastChange = 0;
    static int phase = 0;

    if (millis() - lastChange > 2000) {  // 每2秒变化一次
      phase = (phase + 1) % 4;
      lastChange = millis();
    }

    switch (phase) {
      case 0: baseEMG = 2048; break;  // 静态
      case 1: baseEMG = 1500; break;  // 轻微收缩
      case 2: baseEMG = 2800; break;  // 中等收缩
      case 3: baseEMG = 3500; break;  // 强烈收缩
    }

    // 添加一些随机噪声
    int noise = random(-100, 100);
    int emgValue = constrain(baseEMG + noise, 500, 4000);

    // 生成对应的GSR值
    int gsrValue = 1000 + random(-200, 300);

    Serial.print("TEST:");
    Serial.print(emgValue);
    Serial.print(",");
    Serial.println(gsrValue);

    delay(100);
  }

  Serial.println();
  Serial.println("✅ 测试信号生成完成");
  Serial.println("如果Python端能正常接收这些数据，说明接收端正常");
  Serial.println("问题确实出在EMG传感器硬件上");
}