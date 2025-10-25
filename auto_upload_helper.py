#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Arduino IDE自动上传助手
帮你一步步完成Arduino代码烧录
"""

import subprocess
import time
import os
import sys

def open_arduino_ide():
    """打开Arduino IDE"""
    try:
        print("🚀 正在启动Arduino IDE...")
        subprocess.run(["open", "/Applications/Arduino IDE.app"])
        print("✅ Arduino IDE已启动")
        return True
    except Exception as e:
        print(f"❌ 启动Arduino IDE失败: {e}")
        return False

def setup_guide():
    """显示设置指南"""
    guide = """
🎯 Arduino IDE 设置指南 - 请按顺序操作:

📋 第1步: 安装ESP32支持包
   1. 打开Arduino IDE (已自动启动)
   2. 点击左上角 "File" (文件)
   3. 选择 "Preferences" (首选项)
   4. 在 "Additional boards manager URLs" 中添加:
      https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json
   5. 点击 "OK" 保存

📋 第2步: 安装ESP32开发板
   1. 点击左侧 "Boards Manager" (开发板管理器图标)
   2. 搜索 "ESP32"
   3. 找到 "esp32 by Espressif Systems"
   4. 点击 "Install" (可能需要几分钟)
   5. 安装完成后关闭

📋 第3步: 配置开发板
   1. 点击左侧 "Boards" (开发板选择)
   2. 搜索 "ESP32C3"
   3. 选择 "ESP32C3 Dev Module"

📋 第4步: 选择端口
   1. 点击顶部菜单 "Tools" (工具)
   2. 选择 "Port" (端口)
   3. 选择 "/dev/cu.usbmodem2101"

📋 第5步: 加载代码
   1. 点击 "File" (文件)
   2. 选择 "Open" (打开)
   3. 导航到: /Users/wujiajun/Downloads/emotionhand-main/
   4. 选择 "arduino_xiao_emg_gsr.ino"

📋 第6步: 烧录代码
   1. 点击左上角 "Upload" 按钮 (→ 图标)
   2. 等待编译完成
   3. 等待上传完成
   4. 成功后XIAO的LED灯会闪烁

✅ 完成烧录后回到这里告诉我，我会立即测试和启动系统！

💡 小贴士:
   - 如果上传失败，按住XIAO上的BOOT按钮再点击上传
   - 整个过程可能需要5-10分钟
   - 网络连接良好可以加快支持包下载
"""

    print(guide)

    # 等待用户确认
    input("\n按Enter键开始，或者输入'skip'跳过自动启动: ")
    return True

def check_installation_status():
    """检查安装状态"""
    print("🔍 检查ESP32支持包安装状态...")

    # 检查是否已安装ESP32核心
    result = subprocess.run(["arduino-cli", "core", "list"],
                          capture_output=True, text=True)

    if "esp32:esp32" in result.stdout:
        print("✅ ESP32支持包已安装")
        return True
    else:
        print("⏳ ESP32支持包正在安装中...")
        return False

def main():
    print("🤖 Arduino IDE 自动上传助手")
    print("🎯 帮助你完成XIAO ESP32C3代码烧录")
    print("=" * 50)

    # 1. 打开Arduino IDE
    if not open_arduino_ide():
        return

    # 2. 显示设置指南
    setup_guide()

    # 3. 定期检查安装状态
    print("\n📊 监控安装进度...")
    for i in range(30):  # 检查30次，间隔10秒
        if check_installation_status():
            print("\n🎉 ESP32支持包安装完成！")
            print("现在可以开始烧录代码了")
            break

        print(f"检查进度... ({i+1}/30)")
        time.sleep(10)

    print("\n🎯 操作完成提醒:")
    print("完成Arduino IDE中的所有步骤后，请告诉我")
    print("我会立即:")
    print("  1. 测试Arduino代码输出")
    print("  2. 验证EMG+GSR数据")
    print("  3. 启动完整的EmotionHand硬件系统")

if __name__ == "__main__":
    main()