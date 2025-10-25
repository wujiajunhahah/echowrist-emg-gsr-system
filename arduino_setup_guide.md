# Arduino IDE 设置和烧录指南

## 🎯 当前状态
- ✅ XIAO ESP32C3 已连接到 `/dev/cu.usbmodem2101`
- ⏳ 需要烧录 Arduino 代码

## 📋 操作步骤

### 1. 打开 Arduino IDE
```bash
open "/Applications/Arduino IDE.app"
```

### 2. 安装 ESP32 支持包
1. **文件** → **首选项**
2. 在"附加开发板管理器"中添加:
   ```
   https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json
   ```
3. **工具** → **开发板** → **开发板管理器**
4. 搜索 "ESP32"
5. 安装 "esp32 by Espressif Systems" (选择最新版本)

### 3. 配置开发板设置
- **工具** → **开发板** → **ESP32 Arduino** → **ESP32C3 Dev Module**
- **工具** → **端口** → `/dev/cu.usbmodem2101`

### 4. 加载代码文件
1. **文件** → **打开**
2. 导航到: `/Users/wujiajun/Downloads/emotionhand-main/`
3. 选择: `arduino_xiao_emg_gsr.ino`

### 5. 烧录代码
1. 点击 **上传** 按钮 (→ 图标)
2. 等待编译完成
3. 等待上传完成
4. 成功后 XIAO 的 LED 灯会闪烁

## 🔧 验证烧录

烧录完成后，运行测试脚本验证:
```bash
cd "/Users/wujiajun/Downloads/emotionhand-main"
python test_arduino_output.py
```

## 📊 预期输出

成功烧录后，你应该看到类似输出:
```
EmotionHand Sensor System
Hardware: XIAO ESP32C3
EMG: Muscle Sensor v3 (Pin D2)
GSR: Grove GSR v1.2 (Pin D3)
Sample Rate: 1000Hz
Output Format: EMG,GSR
========================
Calibrating sensors... Keep muscles relaxed!
.........
EMG Baseline: 0.350V
GSR Baseline: 2.1 μS
System ready!
Output format: EMG(0-3.3V),GSR_Conductance(μS)
=====================================
0.3512,2.14
0.3523,2.15
0.3508,2.13
...
```

## ⚠️ 常见问题

### Q: 找不到开发板
- A: 确保 ESP32 支持包已正确安装
- A: 重启 Arduino IDE

### Q: 端口不显示
- A: 重新插拔 USB 连接
- A: 检查 XIAO 设备是否被其他程序占用

### Q: 上传失败
- A: 按住 XIAO 上的 BOOT 按钮，然后点击上传
- A: 在上传过程中释放 BOOT 按钮
- A: 检查 USB 线缆是否支持数据传输

### Q: 烧录后无数据
- A: 检查传感器连接是否正确
- A: 运行 `test_arduino_output.py` 进行详细诊断

## 🚀 下一步

Arduino 代码烧录成功后:
```bash
# 启动完整的硬件版 EmotionHand 系统
python emotionhand_hardware.py
```

---
**记住**: 完成烧录后回到这里告诉我，我会帮你验证和启动完整的系统！