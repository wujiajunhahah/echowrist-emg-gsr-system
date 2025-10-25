#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ESP32-C3 SuperMini 自动化部署脚本
自动检测、上传、重启和测试
"""

import serial
import time
import subprocess
import glob
import os

def find_esp32_port():
    """自动检测ESP32设备端口"""
    print("🔍 搜索ESP32设备端口...")

    # 搜索所有可能的USB串口
    ports = glob.glob('/dev/cu.usbmodem*')

    if not ports:
        print("❌ 未找到USB设备")
        return None

    # 测试每个端口
    for port in ports:
        try:
            ser = serial.Serial(port, 9600, timeout=1)
            time.sleep(0.5)
            ser.close()
            print(f"✅ 找到设备端口: {port}")
            return port
        except:
            continue

    print("❌ 未找到可用的ESP32设备")
    return None

def upload_code(port, sketch_name):
    """上传Arduino代码"""
    print(f"📤 上传代码: {sketch_name}")

    # 创建sketch目录
    os.makedirs(sketch_name, exist_ok=True)

    # 复制.ino文件到sketch目录
    subprocess.run(['cp', f'{sketch_name}.ino', f'{sketch_name}/'],
                   cwd='/Users/wujiajun/Downloads/emotionhand-main')

    # 编译
    print("📝 编译代码...")
    compile_cmd = [
        'arduino-cli', 'compile',
        '--fqbn', 'esp32:esp32:esp32c3',
        sketch_name
    ]

    result = subprocess.run(compile_cmd,
                          cwd='/Users/wujiajun/Downloads/emotionhand-main',
                          capture_output=True, text=True)

    if result.returncode != 0:
        print(f"❌ 编译失败: {result.stderr}")
        return False

    print("✅ 编译成功")

    # 上传
    print("📤 上传到设备...")
    upload_cmd = [
        'arduino-cli', 'upload',
        '--fqbn', 'esp32:esp32:esp32c3',
        '--port', port,
        sketch_name
    ]

    result = subprocess.run(upload_cmd,
                          cwd='/Users/wujiajun/Downloads/emotionhand-main',
                          capture_output=True, text=True)

    if result.returncode != 0:
        print(f"❌ 上传失败: {result.stderr}")
        return False

    print("✅ 上传成功")
    return True

def test_device_boot(port):
    """测试设备启动状态"""
    print("🔍 测试设备启动状态...")

    # 测试9600波特率
    try:
        ser = serial.Serial(port, 9600, timeout=2)
        time.sleep(2)

        if ser.in_waiting > 0:
            response = ser.read(ser.in_waiting).decode('utf-8', errors='ignore')
            ser.close()

            if 'ESP-ROM' in response:
                print("⚠️ 设备处于引导模式")
                return 'bootloader'
            elif 'ESP32-C3' in response or 'START' in response:
                print("✅ 设备正常启动")
                return 'normal'

        ser.close()
    except:
        pass

    # 测试115200波特率
    try:
        ser = serial.Serial(port, 115200, timeout=2)
        time.sleep(2)

        if ser.in_waiting > 0:
            response = ser.read(ser.in_waiting).decode('utf-8', errors='ignore')
            ser.close()

            if 'ESP32-C3' in response or 'START' in response or 'EmotionHand' in response:
                print("✅ 设备正常启动 (115200波特率)")
                return 'normal'

        ser.close()
    except:
        pass

    print("❓ 设备无响应")
    return 'unknown'

def monitor_device_output(port, duration=10):
    """监控设备输出"""
    print(f"📥 监控设备输出 ({duration}秒)...")

    baud_rates = [9600, 115200]

    for baud_rate in baud_rates:
        try:
            print(f"🔍 尝试 {baud_rate} 波特率...")
            ser = serial.Serial(port, baud_rate, timeout=1)
            time.sleep(1)

            start_time = time.time()
            data_count = 0
            last_data_time = time.time()

            while time.time() - start_time < duration:
                if ser.in_waiting > 0:
                    lines = ser.readlines()
                    for line in lines:
                        try:
                            decoded = line.decode('utf-8').strip()
                            if decoded:
                                print(f"📟 [{baud_rate}] {decoded}")
                                data_count += 1
                                last_data_time = time.time()

                                # 检测到成功启动信号
                                if 'START' in decoded or 'EmotionHand' in decoded:
                                    print(f"🎉 设备成功启动! 波特率: {baud_rate}")
                                    ser.close()
                                    return True, baud_rate
                        except:
                            pass
                else:
                    # 如果5秒没有数据，尝试下一个波特率
                    if time.time() - last_data_time > 5:
                        break

                time.sleep(0.1)

            ser.close()

        except Exception as e:
            print(f"❌ 波特率 {baud_rate} 测试失败: {e}")

    print(f"📊 监控完成，总共收到 {data_count} 行数据")
    return data_count > 0, None

def prompt_user_restart():
    """提示用户手动重启设备"""
    print("\n" + "="*60)
    print("🔄 请手动重启ESP32-C3 SuperMini设备")
    print("="*60)
    print("📱 找到设备上的按钮:")
    print("   - BOOT按钮 (进入下载模式)")
    print("   - RESET按钮 (重启设备)")
    print()
    print("🔧 按键操作顺序:")
    print("   1. 按住 BOOT 按钮 (不要松开)")
    print("   2. 按一下 RESET 按钮")
    print("   3. 松开 RESET 按钮")
    print("   4. 松开 BOOT 按钮")
    print()
    print("🔌 如果没有BOOT按钮:")
    print("   - 重新插拔USB线")
    print("   - 或者按住RESET按钮3-5秒")
    print("="*60)

    input("完成操作后按Enter键继续...")
    print()

def main():
    print("🤖 ESP32-C3 SuperMini 自动化部署工具")
    print("🎯 自动检测、上传、重启和测试")
    print("="*50)

    # 1. 查找设备端口
    port = find_esp32_port()
    if not port:
        return

    # 2. 上传代码
    sketch_name = "esp32c3_reference_test"
    if not upload_code(port, sketch_name):
        return

    # 3. 测试设备状态
    print("\n🔍 检查设备状态...")
    boot_status = test_device_boot(port)

    # 4. 如果在引导模式，提示用户手动重启
    max_attempts = 3
    for attempt in range(max_attempts):
        if boot_status == 'bootloader':
            print(f"\n⚠️ 第 {attempt + 1} 次检测到设备处于引导模式")

            if attempt < max_attempts - 1:
                prompt_user_restart()
                print("🔄 检查重启结果...")
                boot_status = test_device_boot(port)
            else:
                print("❌ 多次重启失败，请检查硬件连接")
                return
        elif boot_status == 'normal':
            print("✅ 设备状态正常")
            break
        else:
            print("❓ 设备状态未知，尝试手动重启...")
            prompt_user_restart()
            boot_status = test_device_boot(port)

    # 5. 监控设备输出
    print("\n📥 开始监控设备输出...")
    success, baud_rate = monitor_device_output(port, duration=15)

    if success:
        print(f"\n🎉 部署成功!")
        print(f"✅ 设备工作正常，波特率: {baud_rate}")
        print("🚀 可以开始测试传感器数据")
    else:
        print("\n❌ 设备未正常输出数据")
        print("🔧 建议:")
        print("   1. 检查传感器连接")
        print("   2. 重新插拔USB线")
        print("   3. 尝试不同的USB端口")

if __name__ == "__main__":
    main()