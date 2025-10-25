#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ESP32-S3自动烧录脚本
等待ESP32支持包安装完成后自动编译和烧录代码
"""

import subprocess
import time
import sys

def check_esp32_core():
    """检查ESP32核心是否安装完成"""
    try:
        result = subprocess.run(["arduino-cli", "core", "list"],
                              capture_output=True, text=True)
        return "esp32:esp32" in result.stdout
    except:
        return False

def compile_and_upload():
    """编译和上传代码"""
    print("🔥 开始编译ESP32-S3代码...")

    # 编译命令
    fqbn = "esp32:esp32:esp32s3"  # ESP32-S3开发板
    sketch_path = "/Users/wujiajun/Downloads/emotionhand-main/arduino_esp32s3_emg_gsr.ino"
    port = "/dev/cu.usbmodem2101"

    # 编译
    print("📝 编译中...")
    compile_cmd = [
        "arduino-cli", "compile",
        "--fqbn", fqbn,
        sketch_path
    ]

    try:
        result = subprocess.run(compile_cmd, capture_output=True, text=True, timeout=300)
        if result.returncode == 0:
            print("✅ 编译成功！")
        else:
            print(f"❌ 编译失败: {result.stderr}")
            return False
    except subprocess.TimeoutExpired:
        print("❌ 编译超时")
        return False
    except Exception as e:
        print(f"❌ 编译出错: {e}")
        return False

    # 上传
    print("📤 开始上传...")
    upload_cmd = [
        "arduino-cli", "upload",
        "--fqbn", fqbn,
        "--port", port,
        sketch_path
    ]

    try:
        result = subprocess.run(upload_cmd, capture_output=True, text=True, timeout=120)
        if result.returncode == 0:
            print("✅ 上传成功！")
            print("🎉 ESP32-S3代码烧录完成！")
            return True
        else:
            print(f"❌ 上传失败: {result.stderr}")
            return False
    except subprocess.TimeoutExpired:
        print("❌ 上传超时")
        return False
    except Exception as e:
        print(f"❌ 上传出错: {e}")
        return False

def main():
    print("🤖 ESP32-S3 自动烧录助手")
    print("🎯 等待ESP32支持包安装完成后自动烧录")
    print("=" * 50)

    # 等待ESP32核心安装完成
    print("⏳ 等待ESP32支持包安装完成...")
    for i in range(120):  # 最多等待10分钟
        if check_esp32_core():
            print("✅ ESP32支持包安装完成！")
            break

        print(f"等待中... ({i+1}/120)")
        time.sleep(5)
    else:
        print("❌ ESP32支持包安装超时")
        return

    # 开始编译和上传
    if compile_and_upload():
        print("\n🚀 下一步: 测试Arduino代码并启动EmotionHand系统")
        print("运行: python test_arduino_output.py")
    else:
        print("\n🔧 故障排除:")
        print("1. 检查设备连接")
        print("2. 确认端口正确")
        print("3. 检查Arduino代码语法")

if __name__ == "__main__":
    main()