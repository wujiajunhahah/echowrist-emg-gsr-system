#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
重置设备并测试Arduino输出
"""

import serial
import time
import subprocess

def reset_device():
    """通过DTR信号重置设备"""
    try:
        ser = serial.Serial('/dev/cu.usbmodem2101', 115200, timeout=1)
        ser.dtr = False
        time.sleep(0.1)
        ser.dtr = True
        time.sleep(0.5)
        ser.close()
        print("🔄 设备已重置")
        return True
    except:
        return False

def monitor_after_reset():
    """重置后监控串口输出"""
    try:
        print("🔌 连接到Arduino设备...")
        ser = serial.Serial('/dev/cu.usbmodem2101', 115200, timeout=1)
        print("✅ 连接成功!")
        print("📥 等待Arduino启动和输出...")
        print("=" * 50)

        start_time = time.time()
        data_received = False

        while time.time() - start_time < 15:  # 监控15秒
            if ser.in_waiting > 0:
                line = ser.readline().decode('utf-8').strip()
                if line:
                    print(f"📟 {line}")
                    data_received = True
            else:
                print(".", end="", flush=True)
                time.sleep(0.1)

        print("\n" + "=" * 50)
        if data_received:
            print("✅ 收到Arduino输出数据!")
        else:
            print("⚠️ 未收到数据，可能需要:")
            print("   1. 手动按RESET按钮")
            print("   2. 重新烧录代码")
            print("   3. 检查硬件连接")

        ser.close()
        return data_received

    except serial.SerialException as e:
        print(f"❌ 串口连接失败: {e}")
        return False

def main():
    print("🔄 EmotionHand 设备重置和测试")
    print("=" * 40)

    # 重置设备
    reset_device()

    # 等待2秒让设备完全重启
    print("⏳ 等待设备重启...")
    time.sleep(2)

    # 监控输出
    monitor_after_reset()

if __name__ == "__main__":
    main()