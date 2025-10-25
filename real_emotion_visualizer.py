#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
真实实时情绪可视化器 - 连接ESP32-C3 SuperMini的实时情绪识别与可视化
基于您的真实EMG+GSR传感器数据
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import tkinter as tk
from tkinter import ttk
import threading
import time
from collections import deque
import queue
import serial
import warnings
warnings.filterwarnings('ignore')

# 设置matplotlib字体
import matplotlib
matplotlib.rcParams['font.family'] = 'DejaVu Sans'
matplotlib.rcParams['axes.unicode_minus'] = False

class RealEmotionVisualizer:
    def __init__(self, port='/dev/cu.usbmodem2101', baudrate=115200):
        self.port = port
        self.baudrate = baudrate
        self.serial_connection = None

        # 创建主窗口
        self.root = tk.Tk()
        self.root.title("EmotionHand - 真实实时情绪可视化")
        self.root.geometry("1400x900")

        # 情绪状态定义
        self.emotion_states = {
            'Neutral': {'color': '#808080', 'emoji': '😐', 'range': (0.4, 0.6), 'name': '平静'},
            'Happy': {'color': '#FFD700', 'emoji': '😊', 'range': (0.6, 0.8), 'name': '开心'},
            'Stress': {'color': '#FF6B6B', 'emoji': '😰', 'range': (0.8, 1.0), 'name': '压力'},
            'Focus': {'color': '#4ECDC4', 'emoji': '🎯', 'range': (0.2, 0.4), 'name': '专注'},
            'Excited': {'color': '#FF1744', 'emoji': '🤩', 'range': (0.0, 0.2), 'name': '兴奋'},
            'Fatigued': {'color': '#9C27B0', 'emoji': '😴', 'range': (0.0, 0.3), 'name': '疲劳'}
        }

        # 手势状态定义
        self.gesture_states = {
            'Open': {'emoji': '✋', 'name': '张开'},
            'Pinch': {'emoji': '🤏', 'name': '捏合'},
            'Fist': {'emoji': '✊', 'name': '握拳'}
        }

        # 当前状态
        self.current_emotion = 'Neutral'
        self.current_gesture = 'Open'
        self.emotion_confidence = 0.5
        self.gesture_confidence = 0.5

        # 数据存储
        self.emg_data = deque(maxlen=500)
        self.gsr_data = deque(maxlen=500)
        self.emotion_history = deque(maxlen=100)
        self.gesture_history = deque(maxlen=100)
        self.time_stamps = deque(maxlen=500)

        # 原始数据存储
        self.emg_raw_data = deque(maxlen=100)
        self.gsr_raw_data = deque(maxlen=100)

        # 动画相关
        self.animation = None
        self.is_running = False
        self.start_time = time.time()
        self.last_data_time = 0

        # 连接状态
        self.connected = False

        # 设置界面
        self.setup_ui()

        # 尝试连接串口
        self.connect_serial()

    def setup_ui(self):
        """设置用户界面"""
        # 主框架
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # 标题和连接状态
        title_frame = ttk.Frame(main_frame)
        title_frame.pack(fill=tk.X, pady=5)

        title_label = ttk.Label(title_frame, text="🧠 EmotionHand 真实情绪识别系统",
                               font=('Arial', 18, 'bold'))
        title_label.pack(side=tk.LEFT)

        # 连接状态指示器
        self.connection_label = ttk.Label(title_frame, text="🔴 未连接",
                                      font=('Arial', 12))
        self.connection_label.pack(side=tk.RIGHT, padx=10)

        # 状态显示框架
        status_frame = ttk.LabelFrame(main_frame, text="当前状态", padding=15)
        status_frame.pack(fill=tk.X, pady=5)

        # 状态网格
        status_grid = ttk.Frame(status_frame)
        status_grid.pack(fill=tk.X)

        # 情绪状态
        ttk.Label(status_grid, text="情绪状态:", font=('Arial', 12, 'bold')).grid(row=0, column=0, sticky='w', padx=5)
        self.emotion_label = ttk.Label(status_grid,
                                      text=f"😐 平静 - 置信度: 0.50",
                                      font=('Arial', 14))
        self.emotion_label.grid(row=0, column=1, sticky='w', padx=5)

        # 手势状态
        ttk.Label(status_grid, text="手势状态:", font=('Arial', 12, 'bold')).grid(row=1, column=0, sticky='w', padx=5)
        self.gesture_label = ttk.Label(status_grid,
                                      text=f"✋ 张开 - 置信度: 0.50",
                                      font=('Arial', 14))
        self.gesture_label.grid(row=1, column=1, sticky='w', padx=5)

        # 传感器状态
        self.sensor_label = ttk.Label(status_frame, text="传感器: EMG=--- GSR=---",
                                      font=('Arial', 10))
        self.sensor_label.pack(pady=5)

        # 创建图形区域
        self.setup_plots(main_frame)

        # 控制按钮
        control_frame = ttk.Frame(main_frame)
        control_frame.pack(fill=tk.X, pady=10)

        self.start_btn = ttk.Button(control_frame, text="🚀 开始监测",
                                   command=self.start_monitoring)
        self.start_btn.pack(side=tk.LEFT, padx=5)

        self.stop_btn = ttk.Button(control_frame, text="⏹️ 停止监测",
                                  command=self.stop_monitoring,
                                  state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=5)

        self.connect_btn = ttk.Button(control_frame, text="🔌 重新连接",
                                    command=self.reconnect_serial)
        self.connect_btn.pack(side=tk.LEFT, padx=5)

        # 信息标签
        ttk.Label(control_frame, text="📡 连接ESP32-C3 SuperMini (端口: /dev/cu.usbmodem2101, 波特率: 115200)").pack(side=tk.LEFT, padx=20)

    def setup_plots(self, parent):
        """设置图表"""
        # 创建matplotlib图形
        self.fig = plt.Figure(figsize=(14, 7), facecolor='white')

        # EMG信号图
        self.ax_emg = self.fig.add_subplot(231)
        self.ax_emg.set_title('EMG原始信号', fontsize=12, fontweight='bold')
        self.ax_emg.set_xlabel('时间 (s)')
        self.ax_emg.set_ylabel('ADC值 (0-4095)')
        self.ax_emg.grid(True, alpha=0.3)
        self.ax_emg.set_ylim(0, 4095)

        # GSR信号图
        self.ax_gsr = self.fig.add_subplot(232)
        self.ax_gsr.set_title('GSR原始信号', fontsize=12, fontweight='bold')
        self.ax_gsr.set_xlabel('时间 (s)')
        self.ax_gsr.set_ylabel('ADC值 (0-4095)')
        self.ax_gsr.grid(True, alpha=0.3)
        self.ax_gsr.set_ylim(0, 4095)

        # EMG处理信号图
        self.ax_emg_processed = self.fig.add_subplot(233)
        self.ax_emg_processed.set_title('EMG处理信号', fontsize=12, fontweight='bold')
        self.ax_emg_processed.set_xlabel('时间 (s)')
        self.ax_emg_processed.set_ylabel('幅值')
        self.ax_emg_processed.grid(True, alpha=0.3)
        self.ax_emg_processed.set_ylim(-1, 1)

        # GSR处理信号图
        self.ax_gsr_processed = self.fig.add_subplot(234)
        self.ax_gsr_processed.set_title('GSR处理信号', fontsize=12, fontweight='bold')
        self.ax_gsr_processed.set_xlabel('时间 (s)')
        self.ax_gsr_processed.set_ylabel('电导 (μS)')
        self.ax_gsr_processed.grid(True, alpha=0.3)
        self.ax_gsr_processed.set_ylim(0, 5)

        # 情绪状态图
        self.ax_emotion = self.fig.add_subplot(235)
        self.ax_emotion.set_title('情绪状态时间线', fontsize=12, fontweight='bold')
        self.ax_emotion.set_xlabel('时间 (s)')
        self.ax_emotion.set_ylabel('情绪状态')
        self.ax_emotion.set_ylim(-0.5, len(self.emotion_states) - 0.5)
        self.ax_emotion.set_yticks(range(len(self.emotion_states)))
        self.ax_emotion.set_yticklabels([f"{s['emoji']} {s['name']}" for s in self.emotion_states.values()])
        self.ax_emotion.grid(True, alpha=0.3)

        # 手势状态图
        self.ax_gesture = self.fig.add_subplot(236)
        self.ax_gesture.set_title('手势状态时间线', fontsize=12, fontweight='bold')
        self.ax_gesture.set_xlabel('时间 (s)')
        self.ax_gesture.set_ylabel('手势状态')
        self.ax_gesture.set_ylim(-0.5, len(self.gesture_states) - 0.5)
        self.ax_gesture.set_yticks(range(len(self.gesture_states)))
        self.ax_gesture.set_yticklabels([f"{s['emoji']} {s['name']}" for s in self.gesture_states.values()])
        self.ax_gesture.grid(True, alpha=0.3)

        # 设置图形布局
        self.fig.tight_layout(pad=2.0)

        # 嵌入到tkinter
        self.canvas = FigureCanvasTkAgg(self.fig, parent)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def connect_serial(self):
        """连接串口"""
        try:
            if self.serial_connection:
                self.serial_connection.close()

            self.serial_connection = serial.Serial(self.port, self.baudrate, timeout=1)
            time.sleep(2)  # 等待连接稳定

            # 清空缓冲区
            self.serial_connection.reset_input_buffer()

            self.connected = True
            self.connection_label.config(text="🟢 已连接", foreground='green')
            print(f"✅ 成功连接到 {self.port}")

            # 启动数据读取线程
            self.data_thread = threading.Thread(target=self.read_serial_data, daemon=True)
            self.data_thread.start()

        except Exception as e:
            self.connected = False
            self.connection_label.config(text="🔴 连接失败", foreground='red')
            print(f"❌ 连接失败: {e}")

    def reconnect_serial(self):
        """重新连接串口"""
        print("🔄 重新连接串口...")
        self.connect_serial()

    def read_serial_data(self):
        """读取串口数据的线程"""
        while True:
            if self.connected and self.serial_connection:
                try:
                    if self.serial_connection.in_waiting > 0:
                        line = self.serial_connection.readline().decode('utf-8').strip()
                        if line and ',' in line:
                            # 解析数据格式: EMG,GSR
                            parts = line.split(',')
                            if len(parts) >= 2:
                                try:
                                    emg_raw = float(parts[0])
                                    gsr_raw = float(parts[1])

                                    # 存储原始数据
                                    self.emg_raw_data.append(emg_raw)
                                    self.gsr_raw_data.append(gsr_raw)
                                    self.last_data_time = time.time()

                                except ValueError:
                                    continue
                except Exception as e:
                    print(f"❌ 串口读取错误: {e}")
                    self.connected = False
                    self.connection_label.config(text="🔴 连接断开", foreground='red')

            time.sleep(0.01)  # 10ms读取间隔

    def process_sensor_data(self):
        """处理传感器数据"""
        if len(self.emg_raw_data) > 0 and len(self.gsr_raw_data) > 0:
            # 获取最新的原始数据
            emg_raw = list(self.emg_raw_data)[-1]
            gsr_raw = list(self.gsr_raw_data)[-1]

            # 简单的信号处理
            emg_normalized = emg_raw / 4095.0  # 归一化到0-1

            # GSR转换为电导值 (简化公式)
            if gsr_raw > 0:
                gsr_conductance = (4095.0 - gsr_raw) / 1000.0  # 简化的电导计算
                gsr_conductance = max(0, min(5, gsr_conductance))  # 限制范围
            else:
                gsr_conductance = 0

            # 基于信号特征检测情绪
            emotion, emotion_conf = self.detect_emotion(emg_normalized, gsr_conductance)

            # 基于EMG信号检测手势
            gesture, gesture_conf = self.detect_gesture(emg_raw)

            return emg_normalized, gsr_conductance, emotion, emotion_conf, gesture, gesture_conf

        return 0, 0, 'Neutral', 0.5, 'Open', 0.5

    def detect_emotion(self, emg_val, gsr_val):
        """基于EMG和GSR信号检测情绪"""
        # 简单的情绪检测逻辑
        if emg_val > 0.8:  # 高EMG活动
            if gsr_val > 3.0:
                return 'Stress', 0.8
            else:
                return 'Excited', 0.7
        elif emg_val < 0.2:  # 低EMG活动
            if gsr_val < 1.0:
                return 'Fatigued', 0.6
            else:
                return 'Focus', 0.7
        else:  # 中等EMG活动
            if gsr_val > 2.5:
                return 'Happy', 0.6
            else:
                return 'Neutral', 0.5

    def detect_gesture(self, emg_raw):
        """基于EMG原始值检测手势"""
        # 简单的手势检测
        if emg_raw > 3500:  # 高值
            return 'Fist', 0.8
        elif emg_raw > 2000:  # 中值
            return 'Pinch', 0.7
        else:  # 低值
            return 'Open', 0.6

    def update_data(self):
        """更新数据"""
        if not self.connected:
            return

        current_time = time.time() - self.start_time

        # 检查是否有新数据
        if time.time() - self.last_data_time > 1.0:
            return  # 1秒没有新数据，跳过更新

        # 处理传感器数据
        emg_val, gsr_val, emotion, emotion_conf, gesture, gesture_conf = self.process_sensor_data()

        # 更新当前状态
        self.current_emotion = emotion
        self.emotion_confidence = emotion_conf
        self.current_gesture = gesture
        self.gesture_confidence = gesture_conf

        # 存储数据
        self.emg_data.append(emg_val)
        self.gsr_data.append(gsr_val)
        self.emotion_history.append(emotion)
        self.gesture_history.append(gesture)
        self.time_stamps.append(current_time)

        # 更新传感器状态显示
        if len(self.emg_raw_data) > 0 and len(self.gsr_raw_data) > 0:
            emg_latest = list(self.emg_raw_data)[-1]
            gsr_latest = list(self.gsr_raw_data)[-1]
            self.sensor_label.config(text=f"传感器: EMG={emg_latest:.0f} GSR={gsr_latest:.0f}")

    def update_plots(self, frame):
        """更新图表"""
        if not self.is_running:
            return

        # 更新数据
        self.update_data()

        if len(self.time_stamps) > 0:
            times = list(self.time_stamps)

            # 更新EMG原始信号图
            if len(self.emg_raw_data) > 0:
                self.ax_emg.clear()
                self.ax_emg.set_title('EMG原始信号', fontsize=12, fontweight='bold')
                self.ax_emg.set_xlabel('时间 (s)')
                self.ax_emg.set_ylabel('ADC值 (0-4095)')
                self.ax_emg.grid(True, alpha=0.3)

                emg_raw_times = times[-len(self.emg_raw_data):]
                emg_raw_values = list(self.emg_raw_data)
                self.ax_emg.plot(emg_raw_times, emg_raw_values, 'b-', linewidth=1, alpha=0.7)
                self.ax_emg.set_ylim(0, 4095)

            # 更新GSR原始信号图
            if len(self.gsr_raw_data) > 0:
                self.ax_gsr.clear()
                self.ax_gsr.set_title('GSR原始信号', fontsize=12, fontweight='bold')
                self.ax_gsr.set_xlabel('时间 (s)')
                self.ax_gsr.set_ylabel('ADC值 (0-4095)')
                self.ax_gsr.grid(True, alpha=0.3)

                gsr_raw_times = times[-len(self.gsr_raw_data):]
                gsr_raw_values = list(self.gsr_raw_data)
                self.ax_gsr.plot(gsr_raw_times, gsr_raw_values, 'g-', linewidth=1, alpha=0.7)
                self.ax_gsr.set_ylim(0, 4095)

            # 更新EMG处理信号图
            if len(self.emg_data) > 0:
                self.ax_emg_processed.clear()
                self.ax_emg_processed.set_title('EMG处理信号', fontsize=12, fontweight='bold')
                self.ax_emg_processed.set_xlabel('时间 (s)')
                self.ax_emg_processed.set_ylabel('幅值')
                self.ax_emg_processed.grid(True, alpha=0.3)

                emg_values = list(self.emg_data)
                emotion_color = self.emotion_states[self.current_emotion]['color']
                self.ax_emg_processed.plot(times, emg_values, color=emotion_color, linewidth=1.5, alpha=0.8)
                self.ax_emg_processed.set_ylim(-1, 1)

            # 更新GSR处理信号图
            if len(self.gsr_data) > 0:
                self.ax_gsr_processed.clear()
                self.ax_gsr_processed.set_title('GSR处理信号', fontsize=12, fontweight='bold')
                self.ax_gsr_processed.set_xlabel('时间 (s)')
                self.ax_gsr_processed.set_ylabel('电导 (μS)')
                self.ax_gsr_processed.grid(True, alpha=0.3)

                gsr_values = list(self.gsr_data)
                emotion_color = self.emotion_states[self.current_emotion]['color']
                self.ax_gsr_processed.plot(times, gsr_values, color=emotion_color, linewidth=1.5, alpha=0.8)
                self.ax_gsr_processed.set_ylim(0, 5)

            # 更新情绪状态图
            if len(self.emotion_history) > 0:
                self.ax_emotion.clear()
                self.ax_emotion.set_title('情绪状态时间线', fontsize=12, fontweight='bold')
                self.ax_emotion.set_xlabel('时间 (s)')
                self.ax_emotion.set_ylabel('情绪状态')
                self.ax_emotion.set_ylim(-0.5, len(self.emotion_states) - 0.5)
                self.ax_emotion.set_yticks(range(len(self.emotion_states)))
                self.ax_emotion.set_yticklabels([f"{s['emoji']} {s['name']}" for s in self.emotion_states.values()])
                self.ax_emotion.grid(True, alpha=0.3)

                emotion_times = times[-len(self.emotion_history):]
                emotion_values = []
                emotion_colors = []

                for emotion in self.emotion_history:
                    if emotion in self.emotion_states:
                        idx = list(self.emotion_states.keys()).index(emotion)
                        emotion_values.append(idx)
                        emotion_colors.append(self.emotion_states[emotion]['color'])

                self.ax_emotion.scatter(emotion_times, emotion_values, c=emotion_colors, s=30, alpha=0.7)

            # 更新手势状态图
            if len(self.gesture_history) > 0:
                self.ax_gesture.clear()
                self.ax_gesture.set_title('手势状态时间线', fontsize=12, fontweight='bold')
                self.ax_gesture.set_xlabel('时间 (s)')
                self.ax_gesture.set_ylabel('手势状态')
                self.ax_gesture.set_ylim(-0.5, len(self.gesture_states) - 0.5)
                self.ax_gesture.set_yticks(range(len(self.gesture_states)))
                self.ax_gesture.set_yticklabels([f"{s['emoji']} {s['name']}" for s in self.gesture_states.values()])
                self.ax_gesture.grid(True, alpha=0.3)

                gesture_times = times[-len(self.gesture_history):]
                gesture_values = []
                gesture_colors = []

                for gesture in self.gesture_history:
                    if gesture in self.gesture_states:
                        idx = list(self.gesture_states.keys()).index(gesture)
                        gesture_values.append(idx)
                        gesture_colors.append('#4CAF50')  # 绿色表示手势

                self.ax_gesture.scatter(gesture_times, gesture_values, c=gesture_colors, s=30, alpha=0.7)

            # 更新状态标签
            emotion_info = self.emotion_states.get(self.current_emotion, self.emotion_states['Neutral'])
            gesture_info = self.gesture_states.get(self.current_gesture, self.gesture_states['Open'])

            self.emotion_label.config(
                text=f"{emotion_info['emoji']} {emotion_info['name']} - 置信度: {self.emotion_confidence:.2f}"
            )
            self.gesture_label.config(
                text=f"{gesture_info['emoji']} {gesture_info['name']} - 置信度: {self.gesture_confidence:.2f}"
            )

        # 刷新画布
        self.canvas.draw()

    def start_monitoring(self):
        """开始监测"""
        if not self.is_running:
            self.is_running = True
            self.start_time = time.time()
            self.start_btn.config(state=tk.DISABLED)
            self.stop_btn.config(state=tk.NORMAL)
            self.connect_btn.config(state=tk.DISABLED)

            # 创建动画
            self.animation = FuncAnimation(self.fig, self.update_plots,
                                         interval=100, blit=False)
            self.canvas.draw()

            print("✅ 开始实时监测")
            print("📊 系统正在分析您的EMG和GSR传感器数据...")

    def stop_monitoring(self):
        """停止监测"""
        if self.is_running:
            self.is_running = False
            self.start_btn.config(state=tk.NORMAL)
            self.stop_btn.config(state=tk.DISABLED)
            self.connect_btn.config(state=tk.NORMAL)

            if self.animation is not None:
                self.animation.event_source.stop()
                self.animation = None

            print("⏹️ 停止监测")

    def run(self):
        """运行应用"""
        def on_closing():
            if self.is_running:
                self.stop_monitoring()
            if self.serial_connection:
                self.serial_connection.close()
            self.root.quit()
            self.root.destroy()

        self.root.protocol("WM_DELETE_WINDOW", on_closing)

        print("🚀 EmotionHand 真实实时情绪识别系统启动")
        print("📡 连接ESP32-C3 SuperMini传感器")
        print("📋 使用说明:")
        print("   • 点击'开始监测'开始实时可视化")
        print("   • 系统会自动分析您的EMG和GSR信号")
        print("   • 观察情绪状态和手势识别的实时变化")
        print("   • 贴上EMG电极片可获得更准确的情绪检测")

        self.root.mainloop()

if __name__ == "__main__":
    visualizer = RealEmotionVisualizer()
    visualizer.run()