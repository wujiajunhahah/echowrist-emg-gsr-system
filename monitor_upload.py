#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
上传进度监控器
监控ESP32安装状态和设备连接
"""

import subprocess
import time
import serial

def check_esp32_installation():
    """检查ESP32安装状态"""
    try:
        result = subprocess.run(["arduino-cli", "core", "list"],
                              capture_output=True, text=True)
        return "esp32:esp32" in result.stdout
    except:
        return False

def check_device_status():
    """检查设备状态"""
    try:
        result = subprocess.run(["arduino-cli", "board", "list"],
                              capture_output=True, text=True)
        return "/dev/cu.usbmodem2101" in result.stdout
    except:
        return False

def test_serial_connection():
    """测试串口连接"""
    try:
        ser = serial.Serial('/dev/cu.usbmodem2101', 115200, timeout=2)
        ser.close()
        return True
    except:
        return False

def main():
    print("📊 EmotionHand 上传进度监控器")
    print("=" * 40)

    while True:
        print("\n" + "=" * 40)

        # 检查ESP32安装
        esp32_ready = check_esp32_installation()
        print(f"📦 ESP32支持包: {'✅ 已安装' if esp32_ready else '⏳ 安装中...'}")

        # 检查设备连接
        device_ready = check_device_status()
        print(f"🔌 XIAO设备: {'✅ 已连接' if device_ready else '❌ 未连接'}")

        # 检查串口
        serial_ready = test_serial_connection()
        print(f"📡 串口通信: {'✅ 可用' if serial_ready else '❌ 不可用'}")

        # 状态汇总
        if esp32_ready and device_ready:
            print("\n🎯 状态: 准备烧录代码！")
            print("请在Arduino IDE中完成上传步骤")
        elif esp32_ready:
            print("\n⏳ 状态: ESP32支持包已就绪，等待烧录")
        else:
            print("\n📥 状态: 正在下载ESP32支持包...")

        print("\n💡 提示: 完成Arduino IDE烧录后按 Ctrl+C 退出")
        time.sleep(5)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n🚀 监控已停止，现在测试Arduino输出...")