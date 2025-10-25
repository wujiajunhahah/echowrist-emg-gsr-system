#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Arduino 环境检查工具
检查Arduino IDE和驱动是否正确安装
"""

import subprocess
import sys
import os

def check_arduino_cli():
    """检查Arduino CLI工具"""
    try:
        result = subprocess.run(['arduino-cli', '--version'],
                                  capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            print("✅ Arduino CLI 已安装")
            print(f"版本: {result.stdout.strip()}")
            return True
        else:
            print("❌ Arduino CLI 未安装或有问题")
            return False
    except FileNotFoundError:
        print("❌ Arduino CLI 未找到")
        return False
    except subprocess.TimeoutExpired:
        print("❌ Arduino CLI 响应超时")
        return False

def check_arduino_ide():
    """检查Arduino IDE是否可用"""
    # 检查常见Arduino IDE路径
    arduino_paths = [
        "/Applications/Arduino.app",
        "/Applications/Arduino IDE.app",
        "C:\\Program Files (x86)\\Arduino\\arduino.exe"
    ]

    for path in arduino_paths:
        if os.path.exists(path):
            print(f"✅ 找到Arduino IDE: {path}")
            return True

    print("⚠️ 未找到Arduino IDE")
    return False

def check_xiao_support():
    """检查XIAO ESP32C3支持"""
    print("\n🔍 检查XIAO ESP32C3支持...")

    # 检查Arduino IDE的包管理器
    try:
        # 这里我们无法直接检查Arduino IDE的包管理器
        # 但可以提示用户检查
        print("请手动检查以下步骤:")
        print("1. 打开Arduino IDE")
        print("2. 文件 → 首选项")
        print("3. 附加开发板管理器")
        print("4. 搜索 'XIAO ESP32C3'")
        print("5. 安装 'Seeed XIAO ESP32C3' 或相关ESP32支持包")
        print("6. 重启Arduino IDE")

        return True
    except Exception as e:
        print(f"❌ 检查XIAO支持时出错: {e}")
        return False

def main():
    """主检查函数"""
    print("🔧 EmotionHand Arduino 环境检查")
    print("=" * 50)
    print()

    # 检查Python环境
    print("🐍 Python环境检查...")
    print(f"Python版本: {sys.version}")
    print(f"Python路径: {sys.executable}")
    print()

    # 检查Arduino CLI
    arduino_cli_ok = check_arduino_cli()

    # 检查Arduino IDE
    arduino_ide_ok = check_arduino_ide()

    # 检查XIAO支持
    xiao_support_ok = check_xiao_support()

    print("\n" + "=" * 50)
    print("📊 检查结果总结:")
    print(f"   Arduino CLI: {'✅ 已安装' if arduino_cli_ok else '❌ 未安装'}")
    print(f"   Arduino IDE: {'✅ 已安装' if arduino_ide_ok else '❌ 未安装'}")
    print(f"   XIAO ESP32C3: {'✅ 需要安装支持包' if xiao_support_ok else '❌ 需要检查'}")
    print()

    if arduino_ide_ok:
        print("🚀 下一步操作:")
        print("1. 打开Arduino IDE")
        print("2. 安装XIAO ESP32C3支持包")
        print("3. 加载 arduino_xiao_emg_gsr.ino")
        print("4. 选择XIAO ESP32C3开发板")
        print("5. 连接XIAO设备")
        print("6. 烧录代码")
    else:
        print("📥 需要先安装Arduino IDE:")
        print("1. 下载Arduino IDE: https://www.arduino.cc/en/software")
        print("2. 安装Arduino IDE")
        print("3. 重新运行此检查")

    if arduino_cli_ok:
        print("\n🔧 Arduino CLI 可用命令:")
        print("   arduino-cli board listall  # 列出所有开发板")
        print("   arduino-cli compile --fqbn arduino:xiao:esp32c3  # 编译代码")
        print("   arduino-cli upload --port /dev/tty.usbserial --fqbn arduino:xiao:esp32c3  # 上传代码")

if __name__ == "__main__":
    main()