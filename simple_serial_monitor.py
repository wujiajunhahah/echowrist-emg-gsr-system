#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单的串口监控脚本
检查Arduino是否在输出数据
"""

import serial
import time

def monitor_serial():
    try:
        print("🔌 连接到Arduino设备...")
        ser = serial.Serial('/dev/cu.usbmodem2101', 115200, timeout=1)
        print("✅ 连接成功!")
        print("📥 监控串口输出 (按Ctrl+C停止):")
        print("=" * 50)

        # 等待Arduino启动
        time.sleep(2)

        while True:
            if ser.in_waiting > 0:
                line = ser.readline().decode('utf-8').strip()
                if line:
                    print(f"📟 {line}")
            else:
                print(".", end="", flush=True)
                time.sleep(0.1)

    except serial.SerialException as e:
        print(f"❌ 串口连接失败: {e}")
    except KeyboardInterrupt:
        print("\n👋 监控已停止")
    finally:
        if 'ser' in locals():
            ser.close()

if __name__ == "__main__":
    monitor_serial()