#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试多种波特率连接Arduino
"""

import serial
import time

def test_baud_rate(baud_rate, timeout=5):
    """测试特定波特率"""
    try:
        print(f"🔍 测试波特率: {baud_rate}")
        ser = serial.Serial('/dev/cu.usbmodem2101', baud_rate, timeout=1)

        # 重置设备
        ser.dtr = False
        time.sleep(0.1)
        ser.dtr = True
        time.sleep(2)  # 等待设备启动

        start_time = time.time()
        data_found = False

        while time.time() - start_time < timeout:
            if ser.in_waiting > 0:
                line = ser.readline().decode('utf-8', errors='ignore').strip()
                if line:
                    print(f"✅ 找到数据! 波特率: {baud_rate}")
                    print(f"📟 {line}")
                    data_found = True
                    break
            time.sleep(0.1)

        ser.close()
        return data_found

    except Exception as e:
        print(f"❌ 波特率 {baud_rate} 测试失败: {e}")
        return False

def main():
    print("🔍 EmotionHand 波特率测试")
    print("=" * 40)

    # 常见的波特率列表
    baud_rates = [9600, 19200, 38400, 57600, 115200, 230400, 460800, 921600]

    for baud in baud_rates:
        if test_baud_rate(baud):
            print(f"🎉 成功找到工作的波特率: {baud}")
            return
        print()

    print("⚠️ 所有波特率都测试失败")
    print("可能的问题:")
    print("1. 设备硬件故障")
    print("2. USB连接问题")
    print("3. 需要手动按RESET按钮")

if __name__ == "__main__":
    main()