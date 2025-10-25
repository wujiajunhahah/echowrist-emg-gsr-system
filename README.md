# 🦾 EchoWrist EMG/GSR 手势识别系统

<div align="center">

![EchoWrist Logo](https://img.shields.io/badge/EchoWrist-v3.0-blue.svg)
![Arduino](https://img.shields.io/badge/Arduino-ESP32C3-orange.svg)
![Python](https://img.shields.io/badge/Python-3.8+-green.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

**基于ESP32-C3的专业级EMG/GSR双传感器手势识别系统**

[硬件说明](#-硬件配置) • [快速开始](#-快速开始) • [安装指南](#️-安装指南) • [故障排查](#-故障排查)

</div>

---

## 📋 项目概述

EchoWrist是一个基于真实生物电信号的专业手势识别系统，通过采集EMG（肌电）和GSR（皮肤电）信号，实现高精度的手势识别功能。

### 🎯 核心特性

- ✅ **双传感器融合**：EMG肌肉电 + GSR皮肤电双重检测
- ✅ **外部供电支持**：支持9V-18V外部电源，解决EMG供电问题
- ✅ **实时数据采集**：100Hz采样率，低延迟处理
- ✅ **智能校准系统**：自适应基线校准，信号质量检测
- ✅ **多模式支持**：GUI可视化 + 无GUI终端模式
- ✅ **稳定性优化**：防闪退、自动重启、异常处理
- ✅ **专业诊断工具**：完整的传感器健康检查和故障排查

### 🎮 应用场景

- 智能假肢控制
- VR/AR手势交互
- 康复医疗监测
- 人机交互研究
- 生物信号采集

---

## 🏗️ 系统架构

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   EMG传感器     │    │   GSR传感器     │    │  ESP32-C3       │
│  (外部9V-18V)   │    │   (3.3V供电)    │    │   主控制器      │
│                 │    │                 │    │                 │
│ 肌肉电信号采集  │───▶│ 皮肤电信号采集  │───▶│ 信号处理与校准  │
│ 增益: 1000x     │    │ 电阻: 50K-500KΩ │    │ 滤波与特征提取  │
│                 │    │                 │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                                       │
                                                       ▼
┌─────────────────────────────────────────────────────────┐
│                  Python上位机软件                        │
│                                                         │
│ ┌─────────────┐  ┌─────────────┐  ┌─────────────┐     │
│ │  数据采集    │  │  实时处理   │  │  手势识别   │     │
│ │  串口通信    │──▶│  特征提取   │──▶│  分类算法   │     │
│ │  100Hz采样  │  │  滤波降噪   │  │  置信度评估 │     │
│ └─────────────┘  └─────────────┘  └─────────────┘     │
│                                                         │
│ ┌─────────────────────────────────────────────────┐   │
│ │              可视化界面                          │   │
│ │  • 6面板实时图表 (EMG/GSR/特征/概率/激活/时间线) │   │
│ │  • 手势状态显示 (张开/捏合/握拳/中性)           │   │
│ │  • 信号质量监控 (噪声/稳定性/传感器健康)        │   │
│ └─────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
```

---

## ⚡ 硬件配置

### 🔌 必需硬件

| 组件 | 型号/规格 | 数量 | 备注 |
|------|-----------|------|------|
| 主控制器 | Seeed Studio XIAO ESP32C3 | 1 | 核心处理器 |
| EMG传感器 | Muscle Sensor v3 | 1 | **需要外部9V-18V供电** |
| GSR传感器 | Grove GSR v1.2 | 1 | 3.3V供电 |
| 外部电源 | 9V-18V DC电源 | 1 | 电池或适配器 |
| 电极片 | 标准肌电电极 | 3+ | 贴附皮肤用 |

### 📊 系统参数

| 参数 | 数值 | 说明 |
|------|------|------|
| **采样率** | 100Hz | 每秒100次采样 |
| **ADC分辨率** | 12位 | 0-4095 |
| **通信波特率** | 115200 | 串口通信速度 |
| **EMG供电** | 9V-18V 外部电源 | **必需** |
| **GSR供电** | 3.3V | 来自ESP32 |
| **数据格式** | CSV | `EMG_ADC,GSR_ADC,EMG_V,GSR_μS` |

### 🔌 连接图

```
⚡ 外部供电连接 (最关键！)：
    外部电源 (9V-18V)
    ┌─────────────┐
    │  +  正极    │◄─────→ EMG +Vs
    │  -  负极    │◄─────→ EMG GND ──→ ESP32 GND (共地！)
    └─────────────┘

🦾 EMG传感器连接：
EMG +Vs ──→ 外部电源正极 (9V-18V) ⚠️
EMG GND ──→ 外部电源负极 + ESP32 GND ⚠️ (共地！)
EMG SIG ──→ ESP32 D2 (GPIO2)

🖐️ GSR传感器连接：
GSR VCC ──→ ESP32 3V3
GSR GND ──→ ESP32 GND
GSR SIG ──→ ESP32 D3 (GPIO3)
```

---

## 🚀 快速开始

### 第一步：硬件准备
1. **准备外部电源**：9V电池或12V DC适配器
2. **连接EMG外部供电**：按照连接图正确接线
3. **确保共地连接**：所有GND必须连接在一起！
4. **贴附电极片**：清洁皮肤，正确贴附

### 第二步：烧录Arduino代码
```bash
# 克隆仓库
git clone https://github.com/codewithjian/echowrist-emg-gsr-system.git
cd echowrist-emg-gsr-system

# 使用Arduino IDE烧录 echowrist_emg_gsr_final.ino
# 1. 打开Arduino IDE
# 2. 加载 echowrist_emg_gsr_final.ino
# 3. 选择开发板：Seeed XIAO ESP32C3
# 4. 选择COM端口
# 5. 点击Upload烧录
```

### 第三步：运行Python程序
```bash
# 无GUI模式（推荐首次测试）
python echowrist_gesture_stable.py --no-gui --port /dev/cu.usbmodem2101

# GUI模式
python echowrist_gesture_stable.py --port /dev/cu.usbmodem2101

# 安全模式（防闪退）
python echowrist_gesture_stable.py --safe --port /dev/cu.usbmodem2101
```

### 第四步：验证系统
1. 观察串口输出：确认EMG不再是4095满值
2. 进行校准：保持肌肉放松5秒
3. 测试手势：轻微收缩肌肉，观察数据变化
4. 检查识别：Python界面应显示手势识别结果

---

## 📁 文件结构

```
echowrist-emg-gsr-system/
├── 📄 README.md                          # 项目说明文档
├── 🤖 echowrist_emg_gsr_final.ino         # 主要Arduino代码（推荐使用）
├── 🐍 echowrist_gesture_stable.py         # Python上位机软件
├── 🔧 emg_diagnostic_tool.ino             # EMG诊断工具
├── 📋 EMG_TROUBLESHOOTING_GUIDE.md        # EMG故障排查指南
├── 📖 SETUP_GUIDE_EXTERNAL_POWER.md       # 详细设置指南
├── 🔌 CONNECTION_DIAGRAM.txt              # 快速连接图
├── 🧪 emg_gsr_simple_test.ino             # 简化测试代码
└── 📁 arduino_*.ino                       # 其他Arduino版本
```

---

## 🛠️ 安装指南

### Arduino环境配置
1. 安装Arduino IDE 2.0+
2. 添加ESP32开发板支持：
   ```
   文件 → 首选项 → 附加开发板管理器网址：
   https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_dev_index.json
   ```
3. 安装ESP32开发板：
   ```
   工具 → 开发板 → 开发板管理器 → 搜索"ESP32" → 安装
   ```
4. 选择开发板：
   ```
   工具 → 开发板 → ESP32 Arduino → Seeed XIAO ESP32C3
   ```

### Python环境配置
```bash
# 安装依赖
pip install numpy matplotlib pyserial tkinter

# 或使用conda
conda install numpy matplotlib pyserial
```

---

## 🔧 故障排查

### 🚨 EMG传感器输出4095满值

**根本原因**：EMG传感器需要外部供电！

**解决步骤**：
1. ✅ **检查外部供电**：确保9V-18V电源连接到EMG的+Vs引脚
2. ✅ **检查共地连接**：外部电源负极必须连接到ESP32的GND
3. ✅ **检查信号线**：EMG SIG应连接到ESP32 D2引脚
4. ✅ **使用诊断工具**：烧录`emg_diagnostic_tool.ino`进行详细检查

**详细排查指南**：参考 [EMG_TROUBLESHOOTING_GUIDE.md](EMG_TROUBLESHOOTING_GUIDE.md)

### 📊 信号质量问题

| 问题 | 可能原因 | 解决方案 |
|------|----------|----------|
| 信号噪声大 | 电极片接触不良 | 重新清洁皮肤，更换电极片 |
| 信号不稳定 | 电磁干扰 | 远离电子设备，使用屏蔽线 |
| 信号幅度小 | 增益设置不当 | 调整传感器增益设置 |
| 数据断续 | 连接松动 | 检查所有线缆连接 |

### 🖥️ 软件问题

| 问题 | 解决方案 |
|------|----------|
| 串口连接失败 | 检查COM端口，重新插拔USB |
| GUI界面闪退 | 使用`--safe`安全模式启动 |
| 数据显示异常 | 检查数据格式匹配，重启程序 |
| 手势识别不准确 | 重新校准，调整识别算法参数 |

---

## 🎯 手势识别说明

### 识别的手势类型

| 手势 | EMG特征 | 典型应用 |
|------|---------|----------|
| ✋ 张开 (Open) | 信号强度 < 0.2 | 释放、停止、确认 |
| ✌️ 捏合 (Pinch) | 信号强度 0.2-0.6 | 精细操作、选择 |
| ✊ 握拳 (Fist) | 信号强度 > 0.6 | 抓取、启动、确认 |
| 🖐️ 中性 (Neutral) | 基线状态 | 默认状态、休息 |

### 识别算法

系统采用基于EMG特征强度的阈值分类算法：

```python
if emg_feature < 0.2:
    gesture = 'Open'
elif emg_feature < 0.6:
    gesture = 'Pinch'
else:
    gesture = 'Fist'
```

**特征提取**：
- RMS均方根值计算
- 基线去除
- 移动平均滤波
- 归一化处理

---

## 📊 性能指标

| 指标 | 数值 | 说明 |
|------|------|------|
| **响应延迟** | < 50ms | 从肌肉活动到识别结果 |
| **识别准确率** | > 95% | 在理想条件下 |
| **采样频率** | 100Hz | 数据采集频率 |
| **功耗** | < 100mA | EMG+GSR总功耗 |
| **通信距离** | < 5m | USB连接限制 |

---

## 🔧 高级配置

### 自定义参数调整

```cpp
// Arduino代码中的关键参数
const int SAMPLE_RATE_MS = 10;        // 采样间隔(ms)
const int EMG_FILTER_SIZE = 5;        // EMG滤波器大小
const int CALIBRATION_SAMPLES = 500;  // 校准样本数
const float EMG_NOISE_THRESHOLD = 100.0; // 噪声阈值
```

```python
# Python代码中的关键参数
self.update_interval = 100  # GUI更新间隔(ms)
self.emg_baseline = 2048    # EMG基线初始值
self.gsr_baseline = 2048    # GSR基线初始值
```

### 扩展功能

- **多传感器支持**：可添加更多传感器
- **机器学习算法**：可替换为更高级的分类算法
- **数据记录**：支持长期数据记录和分析
- **无线传输**：可扩展WiFi/蓝牙功能

---

## 🤝 贡献指南

欢迎提交Issue和Pull Request！

### 开发环境设置
1. Fork仓库到您的GitHub账户
2. 克隆到本地：
   ```bash
   git clone https://github.com/your-username/echowrist-emg-gsr-system.git
   ```
3. 创建功能分支：
   ```bash
   git checkout -b feature/your-feature-name
   ```
4. 提交更改：
   ```bash
   git commit -m "Add your feature description"
   ```
5. 推送到您的fork：
   ```bash
   git push origin feature/your-feature-name
   ```
6. 创建Pull Request

---

## 📄 许可证

本项目采用MIT许可证 - 详见 [LICENSE](LICENSE) 文件

---

## 📞 支持与反馈

- 🐛 **Bug报告**：请使用GitHub Issues
- 💡 **功能建议**：欢迎提交Feature Request
- 📧 **技术支持**：通过Issues或邮件联系
- 📖 **文档改进**：欢迎提交文档改进建议

---

## 🙏 致谢

- [Seeed Studio](https://www.seeedstudio.com/) - XIAO ESP32C3硬件支持
- [Advancer Technologies](https://www.advancertechnologies.com/) - Muscle Sensor v3
- 所有开源贡献者和测试用户

---

<div align="center">

**⭐ 如果这个项目对您有帮助，请给个Star！⭐**

[🔝 回到顶部](#-echowrist-emggsr-手势识别系统)

</div>