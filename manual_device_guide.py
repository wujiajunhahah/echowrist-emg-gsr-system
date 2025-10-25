#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
手动设备操作指南
指导用户完成设备操作
"""

import serial
import time

def check_device_bootloader():
    """检查设备是否在引导模式"""
    try:
        ser = serial.Serial('/dev/cu.usbmodem2101', 9600, timeout=2)
        time.sleep(1)

        # 清空缓冲区
        ser.flushInput()

        # 发送回车看看是否有响应
        ser.write(b'\r\n')
        time.sleep(0.5)

        if ser.in_waiting > 0:
            response = ser.read(ser.in_waiting).decode('utf-8', errors='ignore')
            ser.close()

            if "ESP-ROM" in response or "esp32s3" in response:
                print("⚠️ 设备处于引导模式 (bootloader)")
                print("💡 解决方案:")
                print("   1. 按住设备上的RESET按钮")
                print("   2. 按住BOOT按钮")
                print("   3. 先松开RESET按钮")
                print("   4. 再松开BOOT按钮")
                print("   5. 等待2-3秒")
                return False
            else:
                print("✅ 设备正常启动")
                return True
        else:
            print("❓ 设备无响应")
            return False

    except Exception as e:
        print(f"❌ 检查失败: {e}")
        return False

def wait_for_normal_boot(timeout=10):
    """等待设备正常启动"""
    try:
        print(f"⏳ 等待设备正常启动 (最长{timeout}秒)...")
        ser = serial.Serial('/dev/cu.usbmodem2101', 115200, timeout=1)

        start_time = time.time()
        while time.time() - start_time < timeout:
            if ser.in_waiting > 0:
                line = ser.readline().decode('utf-8', errors='ignore').strip()
                if line and "ESP-ROM" not in line:
                    print(f"✅ 检测到正常输出: {line}")
                    ser.close()
                    return True
            time.sleep(0.1)

        ser.close()
        print("⏰ 等待超时")
        return False

    except Exception as e:
        print(f"❌ 等待失败: {e}")
        return False

def main():
    print("🔧 EmotionHand 手动设备操作指南")
    print("=" * 45)

    # 检查当前状态
    print("1️⃣ 检查设备状态...")
    is_normal = check_device_bootloader()

    if not is_normal:
        print("\n2️⃣ 请按以下步骤操作设备:")
        print("   📱 找到ESP32-S3开发板上的两个按钮:")
        print("      - RESET按钮 (通常标记为RST或RESET)")
        print("      - BOOT按钮 (通常标记为BOOT或DOWNLOAD)")
        print()
        print("   🔄 操作步骤:")
        print("      1. 按住BOOT按钮不放")
        print("      2. 按一下RESET按钮")
        print("      3. 松开RESET按钮")
        print("      4. 再松开BOOT按钮")
        print("      5. 等待2-3秒")
        print()

        input("完成操作后按Enter键继续...")

        # 再次检查
        print("\n3️⃣ 重新检查设备状态...")
        if wait_for_normal_boot():
            print("🎉 设备已正常启动!")
            print("🚀 现在可以测试传感器数据了")
        else:
            print("❌ 设备仍然未正常启动")
            print("🔧 可能需要:")
            print("   - 重新烧录代码")
            print("   - 检查USB连接")
            print("   - 尝试不同的USB端口")
    else:
        print("🎉 设备已正常启动!")

if __name__ == "__main__":
    main()