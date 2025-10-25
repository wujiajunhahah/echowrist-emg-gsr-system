# 🚀 Arduino IDE 快速设置步骤

## 📋 当前状态
✅ Arduino IDE 已打开
✅ XIAO设备已连接 (`/dev/cu.usbmodem2101`)
⏳ ESP32支持包正在安装中

## 🎯 立即操作步骤

### 1️⃣ 添加ESP32支持包URL
- 点击顶部菜单: `File` → `Preferences`
- 在"Additional boards manager URLs"框中粘贴:
  ```
  https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json
  ```
- 点击 `OK`

### 2️⃣ 安装ESP32开发板
- 点击左侧图标: `Boards Manager` (📦图标)
- 搜索: `ESP32`
- 找到: `esp32 by Espressif Systems`
- 点击: `Install` (可能需要2-5分钟)

### 3️⃣ 选择开发板
- 点击左侧: `Boards`
- 搜索: `ESP32C3`
- 选择: `ESP32C3 Dev Module`

### 4️⃣ 选择端口
- 顶部菜单: `Tools` → `Port`
- 选择: `/dev/cu.usbmodem2101`

### 5️⃣ 加载代码文件
- 菜单: `File` → `Open`
- 导航到: `/Users/wujiajun/Downloads/emotionhand-main/`
- 选择: `arduino_xiao_emg_gsr.ino`

### 6️⃣ 烧录代码
- 点击左上角: `Upload` 按钮 (→ 箭头图标)
- 等待编译和上传完成
- ✅ 成功后XIAO的LED灯会闪烁

## 🔧 故障排除

**如果上传失败:**
1. 按住XIAO上的BOOT按钮
2. 点击Upload按钮
3. 看到上传进度时释放BOOT按钮

**如果找不到端口:**
1. 重新插拔USB线
2. 检查设备是否被其他程序占用

## ✅ 完成后

**告诉我"烧录完成"，我会立即:**
1. 测试Arduino代码输出
2. 验证EMG+GSR传感器数据
3. 启动完整的EmotionHand硬件系统

---
**重要**: 按顺序完成以上6个步骤，大约需要5-10分钟