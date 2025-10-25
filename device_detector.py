#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
设备检测工具 - 帮助找到XIAO ESP32C3设备
"""

import serial
import serial.tools.list_ports
import time

def detect_xiao_devices():
    """检测XIAO设备"""
    print("🔍 正在检测XIAO ESP32C3设备...")
    print("=" * 50)

    # 获取所有串口
    ports = list(serial.tools.list_ports.comports())

    xiao_candidates = []

    for port in ports:
        # 检查可能的XIAO标识符
        port_info = f"{port.device} - {port.description} - {port.hwid}"

        # XIAO可能的标识符
        xiao_keywords = ['XIAO', 'ESP32C3', 'CP210', 'CH340', 'Silicon Labs', 'wch.cn']

        is_xiao = any(keyword.lower() in port_info.lower() for keyword in xiao_keywords)

        if is_xiao:
            xiao_candidates.append(port)
            print(f"✅ 发现可能的XIAO设备: {port.device}")
            print(f"   描述: {port.description}")
            print(f"   硬件ID: {port.hwid}")
            print()

    # 如果没有明确找到，显示所有设备让用户选择
    if not xiao_candidates:
        print("📋 发现的串口设备 (请手动选择可能的XIAO设备):")
        for i, port in enumerate(ports, 1):
            print(f"{i}. {port.device}")
            if port.description:
                print(f"   描述: {port.description}")
            if port.hwid:
                print(f"   硬件ID: {port.hwid}")
            print()

        # 尝试自动检测可能的Arduino设备
        arduino_keywords = ['Arduino', 'USB Serial', 'CH340', 'CP210', 'FTDI']
        possible_arduino = []

        for port in ports:
            port_info = f"{port.description} {port.hwid}"
            if any(keyword.lower() in port_info.lower() for keyword in arduino_keywords):
                possible_arduino.append(port)

        if possible_arduino:
            print("\n🎯 可能的Arduino/XIAO设备:")
            for port in possible_arduino:
                print(f"→ {port.device} ({port.description})")

    return xiao_candidates + possible_arduino

def test_serial_connection(port, baud_rate=115200):
    """测试串口连接"""
    try:
        print(f"🔌 正在测试连接: {port} (波特率: {baud_rate})")

        ser = serial.Serial(
            port=port,
            baudrate=baud_rate,
            timeout=2,
            write_timeout=2
        )

        # 等待设备启动
        time.sleep(2)

        # 读取初始数据
        data = ""
        start_time = time.time()

        while time.time() - start_time < 5:  # 等待5秒
            if ser.in_waiting > 0:
                line = ser.readline().decode('utf-8', errors='ignore').strip()
                if line:
                    data += line + "\n"
                    print(f"📥 收到数据: {line}")

                    # 检查是否是Arduino/XIAO输出
                    if 'EmotionHand' in line or 'Arduino' in line or 'Setup' in line:
                        print(f"✅ 确认是Arduino/XIAO设备!")
                        ser.close()
                        return True

        ser.close()
        print(f"⚠️ 设备已连接，但没有收到预期的数据")
        return False

    except Exception as e:
        print(f"❌ 连接失败: {e}")
        return False

def main():
    """主函数"""
    print("🚀 EmotionHand 设备检测工具")
    print("🎯 检测XIAO ESP32C3 + EMG+GSR传感器")
    print("=" * 50)

    # 检测设备
    candidate_ports = detect_xiao_devices()

    if not candidate_ports:
        print("\n❌ 未检测到明显的XIAO设备")
        print("\n💡 建议:")
        print("   1. 确保XIAO已通过USB连接到电脑")
        print("   2. 检查USB线缆是否牢固")
        print("   3. 查看设备管理器中是否出现新设备")
        print("   4. 尝试不同的USB端口")
        return

    # 如果找到候选设备，尝试连接测试
    print("\n🧪 开始连接测试...")

    for port in candidate_ports[:3]:  # 只测试前3个设备
        print(f"\n🔌 测试设备: {port.device}")
        if test_serial_connection(port.device):
            print(f"✅ 设备 {port.device} 连接成功!")
            print(f"\n📋 设备信息:")
            print(f"   串口: {port.device}")
            print(f"   描述: {port.description}")
            print(f"   波特率: 115200")

            return port.device

    print("\n❌ 所有设备连接测试都失败了")
    print("\n💡 故障排除:")
    print("   1. 检查Arduino IDE中是否能找到设备")
    print("   2. 尝试重新插拔USB连接")
    print("   3. 检查设备驱动是否正确安装")
    print("   4. 确认XIAO板上的LED灯是否亮起")

if __name__ == "__main__":
    main()