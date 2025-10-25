#!/bin/bash

# EmotionHand 启动脚本
echo "🧠 启动 EmotionHand 真实实时情绪识别系统..."

# 停止可能占用串口的进程
echo "🔧 清理串口资源..."
pkill -f "serial-mo" 2>/dev/null || true
sleep 2

# 检查设备连接
echo "🔍 检查ESP32-C3设备..."
if [ -e "/dev/cu.usbmodem2101" ]; then
    echo "✅ 设备已连接: /dev/cu.usbmodem2101"
else
    echo "❌ 未找到设备，请检查USB连接"
    exit 1
fi

# 启动增强版可视化系统
echo "🚀 启动实时情绪可视化系统..."
cd "/Users/wujiajun/Downloads/emotionhand-main"

# 尝试不同的端口
PORTS=(
    "/dev/cu.usbmodem2101"
    "/dev/cu.usbserial2101"
    "/dev/cu.wchusbserial2101"
)

for port in "${PORTS[@]}"; do
    if [ -e "$port" ]; then
        echo "📡 尝试连接端口: $port"
        python real_emotion_visualizer_enhanced.py --port "$port" --baudrate 115200
        break
    fi
done

echo "🎯 系统启动完成！"