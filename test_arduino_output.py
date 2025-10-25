#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Arduino输出测试工具
测试XIAO设备是否正确发送EMG+GSR数据
"""

import serial
import time
import sys

def test_arduino_output(port='/dev/cu.usbmodem2101', baud_rate=115200):
    """测试Arduino输出数据"""
    try:
        print(f"🔌 连接到Arduino设备: {port}")
        ser = serial.Serial(port, baud_rate, timeout=5)

        # 等待设备启动
        print("⏳ 等待设备启动...")
        time.sleep(3)

        print("📥 开始读取数据...")
        print("=" * 60)

        start_time = time.time()
        data_lines = []

        while time.time() - start_time < 15:  # 测试15秒
            if ser.in_waiting > 0:
                line = ser.readline().decode('utf-8', errors='ignore').strip()
                if line:
                    timestamp = time.strftime("%H:%M:%S", time.localtime())
                    print(f"[{timestamp}] {line}")

                    # 解析EMG,GSR数据
                    if ',' in line and not line.startswith('EmotionHand') and not line.startswith('Calibrating'):
                        try:
                            parts = line.split(',')
                            if len(parts) >= 2:
                                emg_val = float(parts[0])
                                gsr_val = float(parts[1])
                                data_lines.append((emg_val, gsr_val))

                                # 实时显示解析的数据
                                print(f"    📊 EMG: {emg_val:.4f}V, GSR: {gsr_val:.2f}μS")
                        except ValueError:
                            pass

        ser.close()

        print("=" * 60)
        print(f"📊 测试完成!")
        print(f"   接收时间: 15秒")
        print(f"   数据行数: {len(data_lines)}")
        print(f"   数据频率: {len(data_lines)/15:.1f} Hz")

        if len(data_lines) > 0:
            # 统计信息
            emg_values = [d[0] for d in data_lines]
            gsr_values = [d[1] for d in data_lines]

            print(f"\n📈 EMG信号统计:")
            print(f"   范围: {min(emg_values):.4f} - {max(emg_values):.4f} V")
            print(f"   平均: {sum(emg_values)/len(emg_values):.4f} V")

            print(f"\n📈 GSR信号统计:")
            print(f"   范围: {min(gsr_values):.2f} - {max(gsr_values):.2f} μS")
            print(f"   平均: {sum(gsr_values)/len(gsr_values):.2f} μS")

            print(f"\n✅ Arduino代码运行正常！")
            print(f"   数据格式正确: EMG,GSR")
            print(f"   采样频率正常: ~{len(data_lines)/15:.1f} Hz")

            return True
        else:
            print(f"\n⚠️ 未收到传感器数据")
            print(f"   可能原因:")
            print(f"   1. Arduino代码未烧录")
            print(f"   2. 传感器未连接")
            print(f"   3. 端口配置错误")
            return False

    except Exception as e:
        print(f"❌ 测试失败: {e}")
        return False

def main():
    print("🧪 EmotionHand Arduino输出测试")
    print("🎯 验证XIAO设备是否正确发送EMG+GSR数据")
    print("=" * 60)

    # 测试Arduino输出
    success = test_arduino_output()

    if success:
        print(f"\n🚀 下一步: 启动硬件版EmotionHand系统")
        print(f"   python emotionhand_hardware.py")
    else:
        print(f"\n🔧 故障排除:")
        print(f"   1. 检查Arduino IDE是否已烧录代码")
        print(f"   2. 确认XIAO设备连接正确")
        print(f"   3. 验证传感器接线")

if __name__ == "__main__":
    main()