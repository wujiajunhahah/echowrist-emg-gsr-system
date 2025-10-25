#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
快速测试Arduino输出
"""

import serial
import time

def quick_test():
    try:
        print("🔌 快速连接测试...")
        ser = serial.Serial('/dev/cu.usbmodem2101', 115200, timeout=1)
        print("✅ 连接成功!")

        # 等待设备启动
        time.sleep(3)
        print("📥 监控输出...")

        start_time = time.time()
        data_count = 0

        while time.time() - start_time < 10:  # 10秒测试
            if ser.in_waiting > 0:
                lines = ser.readlines()
                for line in lines:
                    try:
                        decoded = line.decode('utf-8').strip()
                        if decoded:
                            print(f"📟 {decoded}")
                            data_count += 1
                    except:
                        print(f"📟 [原始数据] {line}")
            time.sleep(0.1)

        ser.close()
        print(f"\n📊 测试完成: 收到 {data_count} 行数据")
        return data_count > 0

    except Exception as e:
        print(f"❌ 测试失败: {e}")
        return False

if __name__ == "__main__":
    quick_test()