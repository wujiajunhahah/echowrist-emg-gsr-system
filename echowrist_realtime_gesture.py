#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
EchoWrist 实时手势识别系统 - 基于真实ESP32-C3传感器数据
完全不使用模拟数据，纯粹基于真实EMG/GSR信号
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import tkinter as tk
from tkinter import ttk
import threading
import time
import serial
import serial.tools.list_ports
from collections import deque
import warnings
warnings.filterwarnings('ignore')

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['DejaVu Sans', 'SimHei', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False

class EchoWristRealtimeGesture:
    def __init__(self, port='/dev/cu.usbmodem2101', baudrate=115200):
        self.port = port
        self.baudrate = baudrate
        self.serial_conn = None
        self.is_connected = False

        # 创建主窗口
        self.root = tk.Tk()
        self.root.title("🦾 EchoWrist - Real-time Gesture Recognition")
        self.root.geometry("1800x1000")
        self.root.configure(bg='#1a1a1a')

        # 手势状态定义
        self.gesture_states = {
            'Open': {'color': '#00ff41', 'emoji': '✋', 'description': '张开', 'threshold': 0.15},
            'Pinch': {'color': '#ffaa00', 'emoji': '✌️', 'description': '捏合', 'threshold': 0.45},
            'Fist': {'color': '#ff0041', 'emoji': '✊', 'description': '握拳', 'threshold': 0.75},
            'Neutral': {'color': '#888888', 'emoji': '🖐️', 'description': '中性', 'threshold': 0.0}
        }

        # 当前状态
        self.current_gesture = 'Neutral'
        self.gesture_confidence = 0.0
        self.prev_gesture = 'Neutral'
        self.gesture_stable_count = 0

        # 真实数据缓冲区
        self.raw_emg_buffer = deque(maxlen=1000)      # 原始EMG数据
        self.raw_gsr_buffer = deque(maxlen=1000)      # 原始GSR数据
        self.emg_filtered_buffer = deque(maxlen=500)  # 滤波后EMG
        self.emg_envelope_buffer = deque(maxlen=200)  # EMG包络
        self.gsr_processed_buffer = deque(maxlen=200) # 处理后GSR

        # 特征提取缓冲区
        self.emg_rms_buffer = deque(maxlen=100)       # EMG RMS特征
        self.emg_mav_buffer = deque(maxlen=100)       # EMG MAV特征
        self.gsr_slope_buffer = deque(maxlen=100)     # GSR斜率特征

        # 手势识别历史
        self.gesture_probability_history = {gesture: deque(maxlen=100) for gesture in self.gesture_states.keys()}
        self.gesture_timeline = deque(maxlen=200)
        self.activation_levels = {gesture: 0.0 for gesture in self.gesture_states.keys()}

        # 信号处理参数
        self.emg_baseline = 2048.0
        self.gsr_baseline = 2048.0
        self.baseline_samples = 0
        self.is_calibrating = True
        self.calibration_required_samples = 200  # 2秒校准

        # 滤波器参数
        self.emg_filter_coeff = 0.8  # EMG低通滤波系数
        self.emg_prev_filtered = 2048.0

        # 动画控制
        self.animation = None
        self.is_monitoring = False
        self.update_counter = 0
        self.last_data_time = time.time()

        # 设置UI
        self.setup_ui()

        # 尝试连接设备
        self.connect_device()

    def setup_ui(self):
        """设置用户界面 - 深色科技风格"""
        # 顶部标题栏
        title_frame = tk.Frame(self.root, bg='#0d47a1', height=70)
        title_frame.pack(fill=tk.X, padx=0, pady=0)
        title_frame.pack_propagate(False)

        title_label = tk.Label(title_frame,
                              text="🦾 ECHOWRIST - REAL-TIME GESTURE RECOGNITION",
                              font=('Consolas', 18, 'bold'),
                              fg='#00ff41', bg='#0d47a1')
        title_label.pack(pady=20)

        # 主要内容区域
        main_container = tk.Frame(self.root, bg='#1a1a1a')
        main_container.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # 左侧控制面板
        self.create_control_panel(main_container)

        # 中间图表区域
        self.create_charts_panel(main_container)

        # 右侧状态面板
        self.create_status_panel(main_container)

        # 底部信息栏
        self.create_info_bar()

    def create_control_panel(self, parent):
        """创建左侧控制面板"""
        control_frame = tk.Frame(parent, bg='#2d2d2d', width=250, relief=tk.RAISED, borderwidth=2)
        control_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 5))
        control_frame.pack_propagate(False)

        # 设备连接状态
        device_frame = tk.LabelFrame(control_frame, text="📡 DEVICE STATUS",
                                     font=('Consolas', 12, 'bold'),
                                     fg='#00ff41', bg='#2d2d2d')
        device_frame.pack(padx=10, pady=10, fill=tk.X)

        self.connection_status = tk.Label(device_frame,
                                         text="🔌 DISCONNECTED",
                                         font=('Consolas', 11, 'bold'),
                                         fg='#ff0041', bg='#2d2d2d')
        self.connection_status.pack(pady=5)

        self.port_info = tk.Label(device_frame,
                                 text=f"Port: {self.port}",
                                 font=('Consolas', 9),
                                 fg='#aaaaaa', bg='#2d2d2d')
        self.port_info.pack(pady=2)

        # 数据流状态
        data_frame = tk.LabelFrame(control_frame, text="📊 DATA STREAM",
                                   font=('Consolas', 12, 'bold'),
                                   fg='#00ff41', bg='#2d2d2d')
        data_frame.pack(padx=10, pady=10, fill=tk.X)

        self.data_rate_label = tk.Label(data_frame,
                                       text="Rate: 0 Hz",
                                       font=('Consolas', 10),
                                       fg='#aaaaaa', bg='#2d2d2d')
        self.data_rate_label.pack(pady=3)

        self.packets_received = tk.Label(data_frame,
                                        text="Packets: 0",
                                        font=('Consolas', 10),
                                        fg='#aaaaaa', bg='#2d2d2d')
        self.packets_received.pack(pady=3)

        # 校准状态
        calib_frame = tk.LabelFrame(control_frame, text="🔧 CALIBRATION",
                                    font=('Consolas', 12, 'bold'),
                                    fg='#ffaa00', bg='#2d2d2d')
        calib_frame.pack(padx=10, pady=10, fill=tk.X)

        self.calibration_status = tk.Label(calib_frame,
                                          text="⏳ WAITING...",
                                          font=('Consolas', 10, 'bold'),
                                          fg='#ffaa00', bg='#2d2d2d')
        self.calibration_status.pack(pady=5)

        self.calibration_progress = tk.Label(calib_frame,
                                           text="0 / 200 samples",
                                           font=('Consolas', 9),
                                           fg='#aaaaaa', bg='#2d2d2d')
        self.calibration_progress.pack(pady=2)

        # 控制按钮
        button_frame = tk.Frame(control_frame, bg='#2d2d2d')
        button_frame.pack(pady=20)

        self.start_btn = tk.Button(button_frame,
                                  text="🚀 START\nMONITORING",
                                  font=('Consolas', 11, 'bold'),
                                  fg='white', bg='#00ff41',
                                  activeforeground='#1a1a1a',
                                  activebackground='#00cc33',
                                  command=self.start_monitoring,
                                  width=15, height=3,
                                  relief=tk.FLAT, borderwidth=0)
        self.start_btn.pack(pady=5)

        self.stop_btn = tk.Button(button_frame,
                                 text="⏸️ STOP\nMONITORING",
                                 font=('Consolas', 11, 'bold'),
                                 fg='white', bg='#ff0041',
                                 activeforeground='#1a1a1a',
                                 activebackground='#cc0033',
                                 command=self.stop_monitoring,
                                 state=tk.DISABLED,
                                 width=15, height=3,
                                 relief=tk.FLAT, borderwidth=0)
        self.stop_btn.pack(pady=5)

        self.calibrate_btn = tk.Button(button_frame,
                                      text="🔧 RECALIBRATE",
                                      font=('Consolas', 10),
                                      fg='white', bg='#0d47a1',
                                      activeforeground='#1a1a1a',
                                      activebackground='#003366',
                                      command=self.start_calibration,
                                      width=15, height=2,
                                      relief=tk.FLAT, borderwidth=0)
        self.calibrate_btn.pack(pady=5)

        self.reconnect_btn = tk.Button(button_frame,
                                      text="🔄 RECONNECT",
                                      font=('Consolas', 10),
                                      fg='white', bg='#666666',
                                      activeforeground='#1a1a1a',
                                      activebackground='#444444',
                                      command=self.reconnect_device,
                                      width=15, height=2,
                                      relief=tk.FLAT, borderwidth=0)
        self.reconnect_btn.pack(pady=5)

    def create_charts_panel(self, parent):
        """创建中间图表区域"""
        charts_frame = tk.Frame(parent, bg='#0d1117', relief=tk.RAISED, borderwidth=2)
        charts_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)

        # 创建matplotlib图形 - 深色主题
        plt.style.use('dark_background')
        self.fig = plt.Figure(figsize=(14, 10), facecolor='#0d1117', tight_layout=True)

        # 定义子图 - 3x2布局
        # 子图1: EMG原始信号 + 滤波后信号
        self.ax_emg = self.fig.add_subplot(321)
        self.ax_emg.set_title('📈 EMG SIGNAL (RAW + FILTERED)', fontsize=11, fontweight='bold', color='#00ff41')
        self.ax_emg.set_xlabel('Samples', fontsize=9, color='#aaaaaa')
        self.ax_emg.set_ylabel('ADC Value', fontsize=9, color='#aaaaaa')
        self.ax_emg.grid(True, alpha=0.2, color='#333333')
        self.ax_emg.set_facecolor('#161b22')
        self.ax_emg.set_ylim(0, 4096)

        # 子图2: GSR原始信号
        self.ax_gsr = self.fig.add_subplot(322)
        self.ax_gsr.set_title('📊 GSR SIGNAL (RAW)', fontsize=11, fontweight='bold', color='#ffaa00')
        self.ax_gsr.set_xlabel('Samples', fontsize=9, color='#aaaaaa')
        self.ax_gsr.set_ylabel('ADC Value', fontsize=9, color='#aaaaaa')
        self.ax_gsr.grid(True, alpha=0.2, color='#333333')
        self.ax_gsr.set_facecolor('#161b22')
        self.ax_gsr.set_ylim(0, 4096)

        # 子图3: EMG特征提取 (RMS + MAV + Envelope)
        self.ax_emg_features = self.fig.add_subplot(323)
        self.ax_emg_features.set_title('⚡ EMG FEATURES (RMS + MAV + ENVELOPE)', fontsize=11, fontweight='bold', color='#00ff41')
        self.ax_emg_features.set_xlabel('Time', fontsize=9, color='#aaaaaa')
        self.ax_emg_features.set_ylabel('Feature Value', fontsize=9, color='#aaaaaa')
        self.ax_emg_features.grid(True, alpha=0.2, color='#333333')
        self.ax_emg_features.set_facecolor('#161b22')
        self.ax_emg_features.set_ylim(0, 1)

        # 子图4: 手势概率分布
        self.ax_gesture_prob = self.fig.add_subplot(324)
        self.ax_gesture_prob.set_title('🎯 GESTURE PROBABILITY DISTRIBUTION', fontsize=11, fontweight='bold', color='#ff0041')
        self.ax_gesture_prob.set_xlabel('Time', fontsize=9, color='#aaaaaa')
        self.ax_gesture_prob.set_ylabel('Probability', fontsize=9, color='#aaaaaa')
        self.ax_gesture_prob.set_ylim(0, 1)
        self.ax_gesture_prob.grid(True, alpha=0.2, color='#333333')
        self.ax_gesture_prob.set_facecolor('#161b22')

        # 子图5: 实时激活强度条
        self.ax_activation = self.fig.add_subplot(325)
        self.ax_activation.set_title('💡 REAL-TIME ACTIVATION LEVELS', fontsize=11, fontweight='bold', color='#00ccff')
        self.ax_activation.set_xlim(0, 1)
        self.ax_activation.set_ylim(-0.5, len(self.gesture_states) - 0.5)
        self.ax_activation.set_xlabel('Activation Intensity', fontsize=9, color='#aaaaaa')
        self.ax_activation.set_facecolor('#161b22')

        # 子图6: 手势识别时间线
        self.ax_timeline = self.fig.add_subplot(326)
        self.ax_timeline.set_title('📅 GESTURE RECOGNITION TIMELINE', fontsize=11, fontweight='bold', color='#ff00ff')
        self.ax_timeline.set_xlabel('Time', fontsize=9, color='#aaaaaa')
        self.ax_timeline.set_ylabel('Gesture State', fontsize=9, color='#aaaaaa')
        self.ax_timeline.set_ylim(-0.5, len(self.gesture_states) - 0.5)
        self.ax_timeline.grid(True, alpha=0.2, color='#333333')
        self.ax_timeline.set_facecolor('#161b22')

        # 设置子图y轴标签
        gesture_labels = list(self.gesture_states.keys())
        self.ax_activation.set_yticks(range(len(gesture_labels)))
        self.ax_activation.set_yticklabels(gesture_labels)
        self.ax_timeline.set_yticks(range(len(gesture_labels)))
        self.ax_timeline.set_yticklabels(gesture_labels)

        # 创建画布
        self.canvas = FigureCanvasTkAgg(self.fig, charts_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

    def create_status_panel(self, parent):
        """创建右侧状态面板"""
        status_frame = tk.Frame(parent, bg='#2d2d2d', width=280, relief=tk.RAISED, borderwidth=2)
        status_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(5, 0))
        status_frame.pack_propagate(False)

        # 当前手势识别状态
        gesture_frame = tk.LabelFrame(status_frame, text="🎯 CURRENT GESTURE",
                                     font=('Consolas', 14, 'bold'),
                                     fg='#00ff41', bg='#2d2d2d')
        gesture_frame.pack(padx=10, pady=10, fill=tk.X)

        self.current_gesture_label = tk.Label(gesture_frame,
                                             text=f"{self.gesture_states['Neutral']['emoji']} {self.gesture_states['Neutral']['description']}",
                                             font=('Consolas', 20, 'bold'),
                                             fg=self.gesture_states['Neutral']['color'],
                                             bg='#2d2d2d')
        self.current_gesture_label.pack(pady=10)

        self.confidence_label = tk.Label(gesture_frame,
                                        text="CONFIDENCE: 0%",
                                        font=('Consolas', 12),
                                        fg='#aaaaaa', bg='#2d2d2d')
        self.confidence_label.pack(pady=5)

        # 信号质量监测
        quality_frame = tk.LabelFrame(status_frame, text="📊 SIGNAL QUALITY",
                                     font=('Consolas', 12, 'bold'),
                                     fg='#00ccff', bg='#2d2d2d')
        quality_frame.pack(padx=10, pady=10, fill=tk.X)

        self.emg_quality_label = tk.Label(quality_frame,
                                         text="EMG: --",
                                         font=('Consolas', 10),
                                         fg='#aaaaaa', bg='#2d2d2d')
        self.emg_quality_label.pack(pady=3)

        self.gsr_quality_label = tk.Label(quality_frame,
                                         text="GSR: --",
                                         font=('Consolas', 10),
                                         fg='#aaaaaa', bg='#2d2d2d')
        self.gsr_quality_label.pack(pady=3)

        # 实时数据值
        data_frame = tk.LabelFrame(status_frame, text="📈 LIVE DATA VALUES",
                                   font=('Consolas', 12, 'bold'),
                                   fg='#ffaa00', bg='#2d2d2d')
        data_frame.pack(padx=10, pady=10, fill=tk.X)

        self.emg_value_label = tk.Label(data_frame,
                                       text="EMG: ----",
                                       font=('Consolas', 10),
                                       fg='#aaaaaa', bg='#2d2d2d')
        self.emg_value_label.pack(pady=2)

        self.gsr_value_label = tk.Label(data_frame,
                                       text="GSR: ----",
                                       font=('Consolas', 10),
                                       fg='#aaaaaa', bg='#2d2d2d')
        self.gsr_value_label.pack(pady=2)

        # 手势统计
        stats_frame = tk.LabelFrame(status_frame, text="📋 GESTURE STATISTICS",
                                    font=('Consolas', 12, 'bold'),
                                    fg='#ff00ff', bg='#2d2d2d')
        stats_frame.pack(padx=10, pady=10, fill=tk.X)

        self.stats_labels = {}
        for gesture, info in self.gesture_states.items():
            label = tk.Label(stats_frame,
                           text=f"{info['emoji']} {gesture}: 0%",
                           font=('Consolas', 9),
                           fg=info['color'], bg='#2d2d2d')
            label.pack(pady=2)
            self.stats_labels[gesture] = label

    def create_info_bar(self):
        """创建底部信息栏"""
        info_frame = tk.Frame(self.root, bg='#0d47a1', height=30)
        info_frame.pack(fill=tk.X, side=tk.BOTTOM)
        info_frame.pack_propagate(False)

        self.info_label = tk.Label(info_frame,
                                  text="🦾 EchoWrist Real-time Gesture Recognition | Ready to Start",
                                  font=('Consolas', 10),
                                  fg='#00ff41', bg='#0d47a1')
        self.info_label.pack(pady=5)

    def connect_device(self):
        """连接串口设备"""
        try:
            if self.serial_conn:
                self.serial_conn.close()

            self.serial_conn = serial.Serial(self.port, self.baudrate, timeout=0.1)
            self.is_connected = True
            self.connection_status.config(text="✅ CONNECTED", fg='#00ff41')
            self.info_label.config(text=f"🦾 Device connected: {self.port} | Ready to start monitoring")
            print(f"✅ 成功连接到 {self.port}")

            # 启动数据读取线程
            self.data_thread = threading.Thread(target=self.read_serial_data, daemon=True)
            self.data_thread.start()

        except Exception as e:
            self.is_connected = False
            self.connection_status.config(text=f"❌ ERROR: {str(e)[:20]}...", fg='#ff0041')
            self.info_label.config(text=f"❌ Connection failed: {str(e)}")
            print(f"❌ 连接失败: {e}")

    def reconnect_device(self):
        """重新连接设备"""
        self.info_label.config(text="🔄 Reconnecting device...")
        self.connect_device()

    def read_serial_data(self):
        """读取串口数据 - 纯真实数据"""
        packets_count = 0
        last_rate_update = time.time()

        while self.is_connected:
            try:
                if self.serial_conn.in_waiting > 0:
                    line = self.serial_conn.readline().decode('utf-8').strip()
                    if line.startswith('RAW:'):
                        parts = line[4:].split(',')
                        if len(parts) >= 2:
                            emg_raw = float(parts[0])
                            gsr_raw = float(parts[1])

                            # 处理真实数据
                            self.process_real_sensor_data(emg_raw, gsr_raw)
                            packets_count += 1
                            self.last_data_time = time.time()

                # 更新数据速率
                current_time = time.time()
                if current_time - last_rate_update >= 1.0:
                    rate = packets_count / (current_time - last_rate_update)
                    self.data_rate_label.config(text=f"Rate: {rate:.1f} Hz")
                    self.packets_received.config(text=f"Packets: {packets_count}")
                    packets_count = 0
                    last_rate_update = current_time

            except Exception as e:
                print(f"读取数据错误: {e}")
                break

            time.sleep(0.005)  # 200Hz最大读取频率

    def process_real_sensor_data(self, emg_raw, gsr_raw):
        """处理真实传感器数据 - 无模拟数据"""
        # 校准阶段
        if self.is_calibrating:
            self.emg_baseline = (self.emg_baseline * self.baseline_samples + emg_raw) / (self.baseline_samples + 1)
            self.gsr_baseline = (self.gsr_baseline * self.baseline_samples + gsr_raw) / (self.baseline_samples + 1)
            self.baseline_samples += 1

            # 更新校准进度
            progress = min(self.baseline_samples, self.calibration_required_samples)
            self.calibration_progress.config(text=f"{progress} / {self.calibration_required_samples} samples")

            if self.baseline_samples >= self.calibration_required_samples:
                self.is_calibrating = False
                self.calibration_status.config(text="✅ CALIBRATED", fg='#00ff41')
                self.info_label.config(text="✅ Calibration completed | Ready for gesture recognition")
                print(f"校准完成 - EMG基线: {self.emg_baseline:.1f}, GSR基线: {self.gsr_baseline:.1f}")
            return

        # 存储原始数据
        self.raw_emg_buffer.append(emg_raw)
        self.raw_gsr_buffer.append(gsr_raw)

        # EMG信号处理
        emg_filtered = self.apply_emg_filter(emg_raw)
        self.emg_filtered_buffer.append(emg_filtered)

        # EMG包络检测
        emg_envelope = self.detect_emg_envelope(emg_filtered)
        self.emg_envelope_buffer.append(emg_envelope)

        # GSR信号处理
        gsr_processed = self.process_gsr_signal(gsr_raw)
        self.gsr_processed_buffer.append(gsr_processed)

        # 特征提取 (每10个样本提取一次)
        if len(self.emg_filtered_buffer) >= 50 and self.update_counter % 10 == 0:
            self.extract_features()

        # 手势识别 (每20个样本识别一次)
        if len(self.emg_rms_buffer) > 0 and self.update_counter % 20 == 0:
            self.recognize_gesture_realtime()

        # 更新实时数据显示
        if self.update_counter % 5 == 0:
            self.emg_value_label.config(text=f"EMG: {int(emg_raw)}")
            self.gsr_value_label.config(text=f"GSR: {int(gsr_raw)}")

        self.update_counter += 1

    def apply_emg_filter(self, emg_raw):
        """应用EMG低通滤波器"""
        # 简单的一阶低通滤波器
        emg_filtered = self.emg_filter_coeff * self.emg_prev_filtered + (1 - self.emg_filter_coeff) * emg_raw
        self.emg_prev_filtered = emg_filtered
        return emg_filtered

    def detect_emg_envelope(self, emg_filtered):
        """检测EMG包络"""
        # 去直流
        emg_ac = abs(emg_filtered - self.emg_baseline)
        # 包络检测 (低通滤波)
        if len(self.emg_envelope_buffer) > 0:
            envelope = 0.9 * self.emg_envelope_buffer[-1] + 0.1 * emg_ac
        else:
            envelope = emg_ac
        return envelope

    def process_gsr_signal(self, gsr_raw):
        """处理GSR信号"""
        # 简单的去基线和归一化
        gsr_processed = abs(gsr_raw - self.gsr_baseline)
        return gsr_processed

    def extract_features(self):
        """提取EMG特征"""
        if len(self.emg_filtered_buffer) < 50:
            return

        # 获取最近的50个样本
        recent_emg = list(self.emg_filtered_buffer)[-50:]
        recent_envelope = list(self.emg_envelope_buffer)[-50:]

        # 去基线
        emg_centered = np.array(recent_emg) - self.emg_baseline

        # RMS特征
        rms = np.sqrt(np.mean(emg_centered ** 2))
        rms_normalized = np.clip(rms / 2000.0, 0, 1)
        self.emg_rms_buffer.append(rms_normalized)

        # MAV特征 (Mean Absolute Value)
        mav = np.mean(np.abs(emg_centered))
        mav_normalized = np.clip(mav / 1500.0, 0, 1)
        self.emg_mav_buffer.append(mav_normalized)

        # 包络特征
        if recent_envelope:
            envelope_mean = np.mean(recent_envelope)
            envelope_normalized = np.clip(envelope_mean / 1000.0, 0, 1)
            # 添加到RMS缓冲区作为额外特征
            self.emg_rms_buffer.append(envelope_normalized)

    def recognize_gesture_realtime(self):
        """实时手势识别 - 基于真实特征"""
        if len(self.emg_rms_buffer) < 5:
            return

        # 获取最近的特征值
        recent_rms = list(self.emg_rms_buffer)[-5:]
        avg_rms = np.mean(recent_rms)

        # 计算各手势的概率
        probabilities = {}

        # 基于RMS值的概率分布
        for gesture, info in self.gesture_states.items():
            if gesture == 'Neutral':
                # 中性状态概率 (所有手势都不明显时)
                prob = max(0, 1 - avg_rms * 2)
            elif gesture == 'Open':
                # 张开手势概率 (低EMG)
                prob = max(0, 1 - avg_rms * 3) if avg_rms < 0.3 else 0
            elif gesture == 'Pinch':
                # 捏合手势概率 (中等EMG)
                prob = max(0, 1 - abs(avg_rms - 0.4) * 4) if 0.2 < avg_rms < 0.6 else 0
            elif gesture == 'Fist':
                # 握拳手势概率 (高EMG)
                prob = max(0, min(1, (avg_rms - 0.5) * 3)) if avg_rms > 0.5 else 0

            probabilities[gesture] = np.clip(prob, 0, 1)

        # 归一化概率
        total_prob = sum(probabilities.values())
        if total_prob > 0:
            for gesture in probabilities:
                probabilities[gesture] /= total_prob

        # 找到最高概率的手势
        best_gesture = max(probabilities, key=probabilities.get)
        confidence = probabilities[best_gesture]

        # 稳定性检查 - 避免频繁切换
        if best_gesture == self.current_gesture:
            self.gesture_stable_count += 1
        else:
            if self.gesture_stable_count < 3:  # 需要连续3次确认才切换
                best_gesture = self.current_gesture
                confidence = max(confidence, self.gesture_confidence * 0.8)
            else:
                self.gesture_stable_count = 0

        # 更新状态
        self.prev_gesture = self.current_gesture
        self.current_gesture = best_gesture
        self.gesture_confidence = confidence

        # 更新概率历史
        for gesture, prob in probabilities.items():
            self.gesture_probability_history[gesture].append(prob)

        # 更新手势时间线
        self.gesture_timeline.append(self.current_gesture)

        # 更新激活强度
        for gesture in self.gesture_states:
            self.activation_levels[gesture] = probabilities.get(gesture, 0)

    def start_calibration(self):
        """开始校准"""
        self.is_calibrating = True
        self.baseline_samples = 0
        self.emg_baseline = 2048.0
        self.gsr_baseline = 2048.0
        self.calibration_status.config(text="⏳ CALIBRATING...", fg='#ffaa00')
        self.calibration_progress.config(text="0 / 200 samples")
        self.info_label.config(text="🔧 Calibration started - Keep hand relaxed")
        print("开始重新校准...")

    def start_monitoring(self):
        """开始监测"""
        if not self.is_connected:
            self.reconnect_device()
            time.sleep(1)

        if not self.is_connected:
            return

        self.is_monitoring = True
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.info_label.config(text="🚀 Real-time monitoring started - Move your hand to see gestures")
        print("🚀 开始实时监测")

        # 启动动画
        self.animation = FuncAnimation(self.fig, self.update_plots,
                                     interval=50, blit=False)
        self.canvas.draw()

    def stop_monitoring(self):
        """停止监测"""
        self.is_monitoring = False
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.info_label.config(text="⏸️ Monitoring stopped")

        if self.animation:
            self.animation.event_source.stop()
            self.animation = None

        print("⏸️ 停止监测")

    def update_plots(self, frame):
        """更新所有图表 - 纯真实数据可视化"""
        if not self.is_monitoring:
            return

        # 清除并重绘所有图表
        for ax in [self.ax_emg, self.ax_gsr, self.ax_emg_features, self.ax_gesture_prob,
                   self.ax_activation, self.ax_timeline]:
            ax.clear()

        # 1. EMG信号图 (原始 + 滤波)
        if len(self.raw_emg_buffer) > 0:
            self.ax_emg.set_title('📈 EMG SIGNAL (RAW + FILTERED)', fontsize=11, fontweight='bold', color='#00ff41')
            self.ax_emg.set_xlabel('Samples', fontsize=9, color='#aaaaaa')
            self.ax_emg.set_ylabel('ADC Value', fontsize=9, color='#aaaaaa')
            self.ax_emg.grid(True, alpha=0.2, color='#333333')
            self.ax_emg.set_facecolor('#161b22')

            # 原始信号 (灰色)
            raw_data = list(self.raw_emg_buffer)[-500:]
            self.ax_emg.plot(raw_data, color='#666666', linewidth=0.8, alpha=0.7, label='Raw')

            # 滤波后信号 (绿色)
            if len(self.emg_filtered_buffer) > 0:
                filtered_data = list(self.emg_filtered_buffer)[-500:]
                self.ax_emg.plot(filtered_data, color='#00ff41', linewidth=1.5, label='Filtered')

            # 基线
            self.ax_emg.axhline(y=self.emg_baseline, color='#ff0041', linestyle='--', alpha=0.5, label='Baseline')

            self.ax_emg.set_ylim(0, 4096)
            self.ax_emg.legend(loc='upper right', fontsize=8)

        # 2. GSR信号图
        if len(self.raw_gsr_buffer) > 0:
            self.ax_gsr.set_title('📊 GSR SIGNAL (RAW)', fontsize=11, fontweight='bold', color='#ffaa00')
            self.ax_gsr.set_xlabel('Samples', fontsize=9, color='#aaaaaa')
            self.ax_gsr.set_ylabel('ADC Value', fontsize=9, color='#aaaaaa')
            self.ax_gsr.grid(True, alpha=0.2, color='#333333')
            self.ax_gsr.set_facecolor('#161b22')

            gsr_data = list(self.raw_gsr_buffer)[-500:]
            self.ax_gsr.plot(gsr_data, color='#ffaa00', linewidth=1.5)
            self.ax_gsr.axhline(y=self.gsr_baseline, color='#ff0041', linestyle='--', alpha=0.5, label='Baseline')
            self.ax_gsr.set_ylim(0, 4096)
            self.ax_gsr.legend(loc='upper right', fontsize=8)

        # 3. EMG特征图
        if len(self.emg_rms_buffer) > 0:
            self.ax_emg_features.set_title('⚡ EMG FEATURES (RMS + MAV + ENVELOPE)', fontsize=11, fontweight='bold', color='#00ff41')
            self.ax_emg_features.set_xlabel('Time', fontsize=9, color='#aaaaaa')
            self.ax_emg_features.set_ylabel('Feature Value', fontsize=9, color='#aaaaaa')
            self.ax_emg_features.grid(True, alpha=0.2, color='#333333')
            self.ax_emg_features.set_facecolor('#161b22')
            self.ax_emg_features.set_ylim(0, 1)

            time_points = list(range(len(self.emg_rms_buffer)))

            # RMS特征
            self.ax_emg_features.plot(time_points, list(self.emg_rms_buffer),
                                    color='#00ff41', linewidth=2, label='RMS', alpha=0.8)

            # MAV特征
            if len(self.emg_mav_buffer) > 0:
                mav_time_points = list(range(len(self.emg_mav_buffer)))
                self.ax_emg_features.plot(mav_time_points, list(self.emg_mav_buffer),
                                        color='#00ccff', linewidth=2, label='MAV', alpha=0.8)

            self.ax_emg_features.legend(loc='upper right', fontsize=8)

        # 4. 手势概率分布
        if any(len(hist) > 0 for hist in self.gesture_probability_history.values()):
            self.ax_gesture_prob.set_title('🎯 GESTURE PROBABILITY DISTRIBUTION', fontsize=11, fontweight='bold', color='#ff0041')
            self.ax_gesture_prob.set_xlabel('Time', fontsize=9, color='#aaaaaa')
            self.ax_gesture_prob.set_ylabel('Probability', fontsize=9, color='#aaaaaa')
            self.ax_gesture_prob.set_ylim(0, 1)
            self.ax_gesture_prob.grid(True, alpha=0.2, color='#333333')
            self.ax_gesture_prob.set_facecolor('#161b22')

            # 绘制各手势的概率历史
            for gesture, info in self.gesture_states.items():
                prob_history = list(self.gesture_probability_history[gesture])[-50:]
                if prob_history:
                    time_points = list(range(len(prob_history)))
                    self.ax_gesture_prob.plot(time_points, prob_history,
                                            color=info['color'], linewidth=2,
                                            label=f"{gesture} ({info['emoji']})", alpha=0.8)

            self.ax_gesture_prob.legend(loc='upper right', fontsize=8)

        # 5. 实时激活强度条
        self.ax_activation.set_title('💡 REAL-TIME ACTIVATION LEVELS', fontsize=11, fontweight='bold', color='#00ccff')
        self.ax_activation.set_xlim(0, 1)
        self.ax_activation.set_ylim(-0.5, len(self.gesture_states) - 0.5)
        self.ax_activation.set_xlabel('Activation Intensity', fontsize=9, color='#aaaaaa')
        self.ax_activation.set_facecolor('#161b22')

        gesture_names = list(self.gesture_states.keys())
        for i, gesture in enumerate(gesture_names):
            activation = self.activation_levels.get(gesture, 0)
            color = self.gesture_states[gesture]['color']

            # 绘制激活条
            bars = self.ax_activation.barh(i, activation, color=color, alpha=0.8, height=0.6)

            # 添加数值标签
            if activation > 0.05:
                self.ax_activation.text(activation + 0.02, i, f'{activation:.2f}',
                                       va='center', ha='left', fontsize=8, color='white')

        self.ax_activation.set_yticks(range(len(gesture_names)))
        self.ax_activation.set_yticklabels([f"{self.gesture_states[g]['emoji']} {g}" for g in gesture_names])

        # 6. 手势识别时间线
        if len(self.gesture_timeline) > 0:
            self.ax_timeline.set_title('📅 GESTURE RECOGNITION TIMELINE', fontsize=11, fontweight='bold', color='#ff00ff')
            self.ax_timeline.set_xlabel('Time', fontsize=9, color='#aaaaaa')
            self.ax_timeline.set_ylabel('Gesture State', fontsize=9, color='#aaaaaa')
            self.ax_timeline.set_ylim(-0.5, len(self.gesture_states) - 0.5)
            self.ax_timeline.grid(True, alpha=0.2, color='#333333')
            self.ax_timeline.set_facecolor('#161b22')

            timeline_data = list(self.gesture_timeline)[-100:]
            time_points = list(range(len(timeline_data)))
            gesture_values = []
            gesture_colors = []

            for gesture in timeline_data:
                if gesture in self.gesture_states:
                    idx = list(self.gesture_states.keys()).index(gesture)
                    gesture_values.append(idx)
                    gesture_colors.append(self.gesture_states[gesture]['color'])

            if gesture_values:
                # 绘制散点图
                self.ax_timeline.scatter(time_points, gesture_values, c=gesture_colors, s=20, alpha=0.8)
                # 绘制连接线
                self.ax_timeline.plot(time_points, gesture_values, color='#666666', linewidth=1, alpha=0.3)

            self.ax_timeline.set_yticks(range(len(self.gesture_states)))
            self.ax_timeline.set_yticklabels([f"{self.gesture_states[g]['emoji']}" for g in self.gesture_states.keys()])

        # 更新状态显示
        self.update_status_display()

        # 刷新画布
        self.canvas.draw()

    def update_status_display(self):
        """更新状态显示"""
        # 更新当前手势
        gesture_info = self.gesture_states[self.current_gesture]
        self.current_gesture_label.config(
            text=f"{gesture_info['emoji']} {gesture_info['description']}",
            fg=gesture_info['color']
        )

        # 更新置信度
        confidence_percent = int(self.gesture_confidence * 100)
        self.confidence_label.config(text=f"CONFIDENCE: {confidence_percent}%")

        # 更新信号质量
        if len(self.raw_emg_buffer) > 50:
            recent_emg = list(self.raw_emg_buffer)[-50:]
            emg_std = np.std(recent_emg)
            emg_quality = "EXCELLENT" if emg_std > 100 else "GOOD" if emg_std > 50 else "LOW"
            emg_color = '#00ff41' if emg_std > 100 else '#ffaa00' if emg_std > 50 else '#ff0041'
            self.emg_quality_label.config(text=f"EMG: {emg_quality} (σ={emg_std:.0f})", fg=emg_color)

        if len(self.raw_gsr_buffer) > 50:
            recent_gsr = list(self.raw_gsr_buffer)[-50:]
            gsr_std = np.std(recent_gsr)
            gsr_quality = "ACTIVE" if gsr_std > 20 else "STABLE" if gsr_std > 5 else "STATIC"
            gsr_color = '#00ff41' if gsr_std > 20 else '#ffaa00' if gsr_std > 5 else '#ff0041'
            self.gsr_quality_label.config(text=f"GSR: {gsr_quality} (σ={gsr_std:.0f})", fg=gsr_color)

        # 更新手势统计
        if len(self.gesture_timeline) > 0:
            total_gestures = len(self.gesture_timeline)
            gesture_counts = {}
            for gesture in self.gesture_timeline:
                gesture_counts[gesture] = gesture_counts.get(gesture, 0) + 1

            for gesture, info in self.gesture_states.items():
                count = gesture_counts.get(gesture, 0)
                percentage = int((count / total_gestures) * 100) if total_gestures > 0 else 0
                self.stats_labels[gesture].config(text=f"{info['emoji']} {gesture}: {percentage}%")

    def run(self):
        """运行应用"""
        def on_closing():
            self.stop_monitoring()
            if self.serial_conn:
                self.serial_conn.close()
            self.root.quit()
            self.root.destroy()

        self.root.protocol("WM_DELETE_WINDOW", on_closing)

        print("🦾 EchoWrist Real-time Gesture Recognition System Started!")
        print("📋 System Features:")
        print("   • Real-time EMG/GSR signal processing")
        print("   • Advanced gesture recognition algorithms")
        print("   • 6-panel professional visualization")
        print("   • No simulated data - 100% real sensor input")
        print("   • Dark theme cyberpunk interface")
        print("\n🎮 Usage Instructions:")
        print("   1. Ensure ESP32-C3 device is connected")
        print("   2. Click '🚀 START MONITORING' button")
        print("   3. System will auto-calibrate in 2 seconds")
        print("   4. Move your hand to see real-time gesture recognition")
        print("   5. Watch the probability distribution and timeline")

        self.root.mainloop()

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='EchoWrist Real-time Gesture Recognition System')
    parser.add_argument('--port', type=str, default='/dev/cu.usbmodem2101',
                       help='Serial port device path')
    parser.add_argument('--baudrate', type=int, default=115200,
                       help='Baud rate for serial communication')

    args = parser.parse_args()

    app = EchoWristRealtimeGesture(port=args.port, baudrate=args.baudrate)
    app.run()