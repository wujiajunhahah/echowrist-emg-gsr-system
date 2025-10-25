#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
EchoWrist 手势识别稳定版 - 防闪退版本
基于真实EMG/GSR传感器数据的实时手势识别系统
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
import serial
import serial.tools.list_ports
from collections import deque
import warnings
import sys
import traceback
warnings.filterwarnings('ignore')

# 设置中文字体和matplotlib优化
import matplotlib
matplotlib.use('TkAgg')  # 确保使用TkAgg后端
plt.rcParams['font.sans-serif'] = ['Arial', 'DejaVu Sans', 'SimHei', 'PingFang SC']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.max_open_warning'] = 0  # 禁用图形数量警告

class EchoWristGestureStable:
    def __init__(self, port='/dev/cu.usbmodem2101', baudrate=115200, safe_mode=False, no_gui=False):
        self.port = port
        self.baudrate = baudrate
        self.safe_mode = safe_mode
        self.no_gui = no_gui
        self.serial_conn = None
        self.is_connected = False
        self.data_thread = None
        self.running = True
        self.update_timer = None
        self.restart_count = 0
        self.max_restarts = 3

        # 安全模式设置
        if safe_mode:
            print("🛡️ 启动安全模式 (SAFE MODE)")
            warnings.filterwarnings('ignore', category=UserWarning)
            plt.rcParams['font.sans-serif'] = ['Arial', 'DejaVu Sans']
            self.update_interval = 200  # 降低刷新率到5FPS
        else:
            self.update_interval = 100  # 正常10FPS

        if not no_gui:
            # 创建主窗口
            self.root = tk.Tk()
            self.root.title("EchoWrist - Gesture Recognition System" if safe_mode else "🦾 EchoWrist - 稳定版手势识别系统")
            self.root.geometry("1600x900")
            self.root.configure(bg='#f0f0f0')
        else:
            self.root = None
            print("🖥️ 无GUI模式 - 仅终端输出")

        # 手势状态定义
        self.gesture_states = {
            'Open': {'color': '#4CAF50', 'symbol': 'O', 'description': '张开'},
            'Pinch': {'color': '#FF9800', 'symbol': 'P', 'description': '捏合'},
            'Fist': {'color': '#F44336', 'symbol': 'F', 'description': '握拳'},
            'Neutral': {'color': '#9E9E9E', 'symbol': 'N', 'description': '中性'}
        }

        # 当前状态
        self.current_gesture = 'Neutral'
        self.gesture_confidence = 0.0

        # 数据缓冲区
        self.emg_buffer = deque(maxlen=500)
        self.gsr_buffer = deque(maxlen=500)
        self.emg_feature_buffer = deque(maxlen=100)
        self.gesture_history = deque(maxlen=50)
        self.activation_buffer = deque(maxlen=50)

        # 信号处理参数
        self.emg_baseline = 2048
        self.gsr_baseline = 2048
        self.baseline_samples = 0
        self.is_calibrating = True

        # 动画控制
        self.animation = None
        self.is_monitoring = False
        self.update_counter = 0
        self.error_count = 0

        # 数据统计
        self.data_count = 0
        self.last_data_time = time.time()

        # 设置UI（仅在GUI模式下）
        if not no_gui:
            self.setup_ui()

        # 尝试连接设备
        self.connect_device()

    def setup_ui(self):
        """设置用户界面"""
        # 顶部标题框架
        title_frame = tk.Frame(self.root, bg='#2196F3', height=60)
        title_frame.pack(fill=tk.X, padx=5, pady=5)

        title_label = tk.Label(title_frame,
                              text="🦾 EchoWrist - 稳定版手势识别系统",
                              font=('Arial', 20, 'bold'),
                              fg='white', bg='#2196F3')
        title_label.pack(pady=15)

        # 主要内容区域
        main_container = tk.Frame(self.root, bg='#f0f0f0')
        main_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # 左侧状态面板
        self.create_status_panel(main_container)

        # 右侧图表区域
        self.create_charts_panel(main_container)

        # 底部控制面板
        self.create_control_panel()

    def create_status_panel(self, parent):
        """创建左侧状态面板"""
        status_frame = tk.Frame(parent, bg='white', relief=tk.RAISED, borderwidth=2)
        status_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))

        # 手势状态显示
        gesture_frame = tk.LabelFrame(status_frame, text="🎯 手势识别状态",
                                     font=('Arial', 14, 'bold'), bg='white')
        gesture_frame.pack(padx=10, pady=10, fill=tk.X)

        # 当前手势
        self.gesture_label = tk.Label(gesture_frame,
                                     text=f"[{self.gesture_states['Neutral']['symbol']}] {self.gesture_states['Neutral']['description']}",
                                     font=('Arial', 24, 'bold'),
                                     fg=self.gesture_states['Neutral']['color'],
                                     bg='white')
        self.gesture_label.pack(pady=10)

        # 置信度显示
        self.confidence_label = tk.Label(gesture_frame,
                                        text="置信度: 0%",
                                        font=('Arial', 12),
                                        fg='#666666', bg='white')
        self.confidence_label.pack(pady=5)

        # 设备连接状态
        device_frame = tk.LabelFrame(status_frame, text="📡 设备状态",
                                    font=('Arial', 12, 'bold'), bg='white')
        device_frame.pack(padx=10, pady=10, fill=tk.X)

        self.device_status_label = tk.Label(device_frame,
                                          text="🔌 未连接",
                                          font=('Arial', 10),
                                          fg='#F44336', bg='white')
        self.device_status_label.pack(pady=5)

        self.port_label = tk.Label(device_frame,
                                  text=f"端口: {self.port}",
                                  font=('Arial', 9),
                                  fg='#666666', bg='white')
        self.port_label.pack(pady=2)

        # 数据统计
        self.data_count_label = tk.Label(device_frame,
                                        text="数据包: 0",
                                        font=('Arial', 9),
                                        fg='#666666', bg='white')
        self.data_count_label.pack(pady=2)

        # 信号质量指示
        quality_frame = tk.LabelFrame(status_frame, text="📊 信号质量",
                                     font=('Arial', 12, 'bold'), bg='white')
        quality_frame.pack(padx=10, pady=10, fill=tk.X)

        self.emg_quality_label = tk.Label(quality_frame,
                                         text="EMG: --",
                                         font=('Arial', 10),
                                         fg='#666666', bg='white')
        self.emg_quality_label.pack(pady=3)

        self.gsr_quality_label = tk.Label(quality_frame,
                                         text="GSR: --",
                                         font=('Arial', 10),
                                         fg='#666666', bg='white')
        self.gsr_quality_label.pack(pady=3)

        # 校准状态
        self.calibration_label = tk.Label(status_frame,
                                         text="🔧 等待校准...",
                                         font=('Arial', 10, 'bold'),
                                         fg='#FF9800', bg='white')
        self.calibration_label.pack(pady=10)

        # 错误计数
        self.error_label = tk.Label(status_frame,
                                   text="错误: 0",
                                   font=('Arial', 9),
                                   fg='#F44336', bg='white')
        self.error_label.pack(pady=5)

    def create_charts_panel(self, parent):
        """创建右侧图表区域"""
        charts_frame = tk.Frame(parent, bg='white', relief=tk.RAISED, borderwidth=2)
        charts_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        # 创建matplotlib图形
        self.fig = plt.Figure(figsize=(14, 10), facecolor='white', tight_layout=True)

        # 子图1: EMG原始信号
        self.ax_emg = self.fig.add_subplot(321)
        self.ax_emg.set_title('EMG 原始信号', fontsize=12, fontweight='bold')
        self.ax_emg.set_xlabel('采样点')
        self.ax_emg.set_ylabel('幅值 (ADC)')
        self.ax_emg.grid(True, alpha=0.3)
        self.ax_emg.set_ylim(0, 4096)

        # 子图2: GSR原始信号
        self.ax_gsr = self.fig.add_subplot(322)
        self.ax_gsr.set_title('GSR 原始信号', fontsize=12, fontweight='bold')
        self.ax_gsr.set_xlabel('采样点')
        self.ax_gsr.set_ylabel('幅值 (ADC)')
        self.ax_gsr.grid(True, alpha=0.3)
        self.ax_gsr.set_ylim(0, 4096)

        # 子图3: EMG特征值
        self.ax_emg_feature = self.fig.add_subplot(323)
        self.ax_emg_feature.set_title('EMG 特征值', fontsize=12, fontweight='bold')
        self.ax_emg_feature.set_xlabel('时间')
        self.ax_emg_feature.set_ylabel('特征强度')
        self.ax_emg_feature.grid(True, alpha=0.3)
        self.ax_emg_feature.set_ylim(0, 1)

        # 子图4: 手势概率
        self.ax_gesture_prob = self.fig.add_subplot(324)
        self.ax_gesture_prob.set_title('手势分类概率', fontsize=12, fontweight='bold')
        self.ax_gesture_prob.set_xlabel('时间')
        self.ax_gesture_prob.set_ylabel('概率')
        self.ax_gesture_prob.set_ylim(0, 1)
        self.ax_gesture_prob.grid(True, alpha=0.3)

        # 子图5: 信号激活条
        self.ax_activation = self.fig.add_subplot(325)
        self.ax_activation.set_title('Signal Activation', fontsize=12, fontweight='bold')
        self.ax_activation.set_xlim(0, 1)
        self.ax_activation.set_ylim(0, len(self.gesture_states))
        self.ax_activation.set_xlabel('激活强度')
        self.ax_activation.set_yticks(range(len(self.gesture_states)))
        self.ax_activation.set_yticklabels(list(self.gesture_states.keys()))

        # 子图6: 手势时间线
        self.ax_timeline = self.fig.add_subplot(326)
        self.ax_timeline.set_title('手势识别时间线', fontsize=12, fontweight='bold')
        self.ax_timeline.set_xlabel('时间')
        self.ax_timeline.set_ylabel('手势状态')
        self.ax_timeline.set_ylim(-0.5, len(self.gesture_states) - 0.5)
        self.ax_timeline.grid(True, alpha=0.3)

        # 创建画布
        self.canvas = FigureCanvasTkAgg(self.fig, charts_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    def create_control_panel(self):
        """创建底部控制面板"""
        control_frame = tk.Frame(self.root, bg='#e0e0e0', height=80)
        control_frame.pack(fill=tk.X, side=tk.BOTTOM, padx=5, pady=5)

        # 开始/停止按钮
        self.start_btn = tk.Button(control_frame,
                                  text="🚀 开始监测",
                                  font=('Arial', 12, 'bold'),
                                  bg='#4CAF50', fg='white',
                                  command=self.start_monitoring,
                                  width=15, height=2)
        self.start_btn.pack(side=tk.LEFT, padx=20, pady=15)

        self.stop_btn = tk.Button(control_frame,
                                 text="⏸️ 停止监测",
                                 font=('Arial', 12, 'bold'),
                                 bg='#F44336', fg='white',
                                 command=self.stop_monitoring,
                                 state=tk.DISABLED,
                                 width=15, height=2)
        self.stop_btn.pack(side=tk.LEFT, padx=10, pady=15)

        # 重新连接按钮
        self.reconnect_btn = tk.Button(control_frame,
                                      text="🔄 重新连接",
                                      font=('Arial', 10),
                                      bg='#FF9800', fg='white',
                                      command=self.reconnect_device,
                                      width=12, height=1)
        self.reconnect_btn.pack(side=tk.LEFT, padx=10, pady=15)

        # 校准按钮
        self.calibrate_btn = tk.Button(control_frame,
                                      text="🔧 重新校准",
                                      font=('Arial', 10),
                                      bg='#2196F3', fg='white',
                                      command=self.start_calibration,
                                      width=12, height=1)
        self.calibrate_btn.pack(side=tk.LEFT, padx=10, pady=15)

    def safe_parse_data(self, line):
        """安全解析数据行"""
        try:
            line = line.strip()
            if not line:
                return None, None

            # 处理两种格式: "RAW:4095,839" 和 "095,1339"
            if line.startswith('RAW:'):
                data_part = line[4:]
            else:
                data_part = line

            # 分割并解析
            parts = data_part.split(',')
            if len(parts) >= 2:
                try:
                    emg_raw = int(parts[0].strip())
                    gsr_raw = int(parts[1].strip())

                    # 验证数据范围
                    if 0 <= emg_raw <= 4095 and 0 <= gsr_raw <= 4095:
                        # 检查是否为异常值（满值或零值）
                        if emg_raw >= 4090 or gsr_raw >= 4090:
                            print(f"[!] 检测到传感器满值 - EMG:{emg_raw}, GSR:{gsr_raw}")
                        return emg_raw, gsr_raw
                except ValueError:
                    pass

        except Exception as e:
            self.error_count += 1
            print(f"解析错误: {e}, 原始数据: '{line}'")

        return None, None

    def connect_device(self):
        """连接串口设备"""
        try:
            if self.serial_conn:
                self.serial_conn.close()

            self.serial_conn = serial.Serial(self.port, self.baudrate, timeout=0.1)
            self.is_connected = True
            if not self.no_gui:
                self.device_status_label.config(text="✅ 已连接", fg='#4CAF50')
            print(f"✅ 成功连接到 {self.port}")

            # 启动数据读取线程
            if self.data_thread and self.data_thread.is_alive():
                self.running = False
                time.sleep(0.1)

            self.running = True
            self.data_thread = threading.Thread(target=self.read_serial_data, daemon=True)
            self.data_thread.start()

        except Exception as e:
            self.is_connected = False
            error_msg = f"❌ 连接失败: {str(e)}"
            if not self.no_gui:
                self.device_status_label.config(text=error_msg, fg='#F44336')
            print(f"❌ 连接失败: {e}")

    def reconnect_device(self):
        """重新连接设备"""
        print("🔄 重新连接设备...")
        self.connect_device()

    def read_serial_data(self):
        """读取串口数据 - 增强错误处理"""
        debug_count = 0
        while self.running and self.is_connected:
            try:
                if self.serial_conn and self.serial_conn.in_waiting > 0:
                    line = self.serial_conn.readline().decode('utf-8', errors='ignore').strip()

                    # 调试输出前10行原始数据
                    if debug_count < 10 and line:
                        print(f"🔍 原始数据 [{debug_count}]: '{line}'")
                        debug_count += 1

                    emg_raw, gsr_raw = self.safe_parse_data(line)

                    if emg_raw is not None and gsr_raw is not None:
                        # 处理有效数据
                        self.process_sensor_data(emg_raw, gsr_raw)
                        self.data_count += 1
                        self.last_data_time = time.time()
                        self.error_count = 0  # 重置错误计数

            except serial.SerialException as e:
                print(f"串口错误: {e}")
                self.is_connected = False
                if not self.no_gui:
                    self.device_status_label.config(text="❌ 连接断开", fg='#F44336')
                break
            except Exception as e:
                self.error_count += 1
                print(f"读取数据错误: {e}")
                if self.error_count > 10:
                    print("错误过多，停止读取")
                    break

            time.sleep(0.01)  # 100Hz读取频率

    def calculate_gsr_resistance(self, gsr_raw):
        """根据官方公式计算GSR皮肤电阻

        公式：R = ((1024 + 2×ADC) × 10000) / (512 - ADC)
        """
        try:
            numerator = (1024.0 + 2.0 * gsr_raw) * 10000.0
            denominator = 512.0 - gsr_raw

            if denominator <= 0:
                return 500000.0  # 防止除零，返回最大电阻

            resistance = numerator / denominator

            # 限制在合理范围内 (50KΩ - 500KΩ)
            if resistance < 50000.0:
                resistance = 50000.0
            elif resistance > 500000.0:
                resistance = 500000.0

            return resistance
        except Exception as e:
            print(f"GSR电阻计算错误: {e}")
            return 200000.0  # 返回默认值

    def process_sensor_data(self, emg_raw, gsr_raw):
        """处理传感器数据 - 增强GSR处理"""
        try:
            # 传感器健康检查
            if emg_raw >= 4090:
                print(f"[!] EMG传感器异常：持续满值 {emg_raw}")
                # 可能需要重新校准或检查传感器连接
                if self.data_count % 100 == 0:
                    print("[W] 建议检查EMG传感器连接")

            # 计算GSR电阻和电导
            gsr_resistance = self.calculate_gsr_resistance(gsr_raw)
            gsr_conductance = 1.0 / gsr_resistance * 1000000.0  # 微西门子

            # 校准阶段
            if self.is_calibrating:
                # 检查校准数据的有效性
                if emg_raw < 4090:  # 只使用非满值数据进行校准
                    self.emg_baseline = (self.emg_baseline * self.baseline_samples + emg_raw) / (self.baseline_samples + 1)
                    self.gsr_baseline = (self.gsr_baseline * self.baseline_samples + gsr_conductance) / (self.baseline_samples + 1)
                    self.baseline_samples += 1
                else:
                    print(f"[!] 校准阶段跳过满值数据: EMG={emg_raw}")

                if self.baseline_samples >= 100:  # 1秒校准
                    self.is_calibrating = False
                    if not self.no_gui:
                        self.calibration_label.config(text="[OK] 校准完成", fg='#4CAF50')
                    print(f"[OK] 校准完成 - EMG基线: {self.emg_baseline:.1f}, GSR基线: {self.gsr_baseline:.1f} μS")
                return

            # 添加到缓冲区（除非是明显的异常值）
            if emg_raw < 4090:  # 只存储非满值数据
                self.emg_buffer.append(emg_raw)
                self.gsr_buffer.append(gsr_conductance)  # 存储电导值而不是原始ADC值
            else:
                # 对于满值数据，使用上一个有效值或基线值
                if len(self.emg_buffer) > 0:
                    self.emg_buffer.append(self.emg_buffer[-1])
                    self.gsr_buffer.append(gsr_conductance)
                else:
                    self.emg_buffer.append(self.emg_baseline)
                    self.gsr_buffer.append(self.gsr_baseline)

            # 计算特征值
            if len(self.emg_buffer) >= 50:
                emg_feature = self.calculate_emg_feature()
                self.emg_feature_buffer.append(emg_feature)

                # 手势识别
                gesture, confidence = self.recognize_gesture(emg_feature)
                self.current_gesture = gesture
                self.gesture_confidence = confidence
                self.gesture_history.append(gesture)

                # 更新激活强度
                activation_intensity = emg_feature
                self.activation_buffer.append(activation_intensity)

                # 终端输出（无GUI模式或安全模式）
                if self.no_gui or (self.safe_mode and self.data_count % 50 == 0):
                    symbol = self.gesture_states[gesture]['symbol']
                    status = "!" if emg_raw >= 4090 else "*"
                    print(f"[{status}] EMG:{emg_raw:4d} GSR:{gsr_raw:4d} R:{gsr_resistance:.0f}Ω C:{gsr_conductance:.1f}μS | "
                          f"特征:{emg_feature:.3f} | [{symbol}] {gesture} ({confidence:.2f})")

        except Exception as e:
            print(f"处理数据错误: {e}")
            traceback.print_exc()

    def calculate_emg_feature(self):
        """计算EMG特征值"""
        try:
            recent_emg = list(self.emg_buffer)[-50:]  # 最近50个样本

            # 去基线
            emg_centered = np.array(recent_emg) - self.emg_baseline

            # 计算RMS (均方根)
            rms = np.sqrt(np.mean(emg_centered ** 2))

            # 归一化到0-1
            normalized_feature = np.clip(rms / 1000.0, 0, 1)

            return normalized_feature
        except Exception as e:
            print(f"计算特征值错误: {e}")
            return 0.0

    def recognize_gesture(self, emg_feature):
        """基于EMG特征识别手势"""
        try:
            # 简单的阈值分类
            if emg_feature < 0.2:
                gesture = 'Open'
                confidence = 1.0 - emg_feature / 0.2
            elif emg_feature < 0.6:
                gesture = 'Pinch'
                confidence = 1.0 - abs(emg_feature - 0.4) / 0.2
            else:
                gesture = 'Fist'
                confidence = min(emg_feature / 0.6, 1.0)

            return gesture, confidence
        except Exception as e:
            print(f"手势识别错误: {e}")
            return 'Neutral', 0.0

    def start_calibration(self):
        """开始校准"""
        self.is_calibrating = True
        self.baseline_samples = 0
        self.emg_baseline = 2048
        self.gsr_baseline = 2048
        self.calibration_label.config(text="🔧 校准中...", fg='#FF9800')
        print("开始重新校准...")

    def start_monitoring(self):
        """开始监测"""
        if not self.is_connected:
            self.reconnect_device()

        self.is_monitoring = True
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)

        # 启动定时器更新（替代FuncAnimation）
        try:
            if self.update_timer:
                self.root.after_cancel(self.update_timer)

            # 使用after定时器，避免线程冲突
            self.update_timer = self.root.after(self.update_interval, self.update_plots_timer)
            print("🚀 开始实时监测")
        except Exception as e:
            print(f"启动动画错误: {e}")
            if not self.safe_mode:
                messagebox.showerror("错误", f"启动监测失败: {e}")

    def stop_monitoring(self):
        """停止监测"""
        self.is_monitoring = False
        if not self.no_gui:
            self.start_btn.config(state=tk.NORMAL)
            self.stop_btn.config(state=tk.DISABLED)

        if self.update_timer:
            self.root.after_cancel(self.update_timer)
            self.update_timer = None

        print("⏸️ 停止监测")

    def update_plots_timer(self):
        """定时器更新的图表函数 - 替代FuncAnimation"""
        if not self.is_monitoring:
            return

        try:
            # 调用原来的更新函数，但不传入frame参数
            self.update_plots(None)

            # 递归调用下一个定时器
            if self.is_monitoring:
                self.update_timer = self.root.after(self.update_interval, self.update_plots_timer)

        except Exception as e:
            print(f"⚠️ GUI update error: {e}")
            # 安全模式下自动重启
            if self.safe_mode and self.restart_count < self.max_restarts:
                self.restart_count += 1
                print(f"🔄 自动重启GUI更新 (第{self.restart_count}次)")
                self.update_timer = self.root.after(1000, self.update_plots_timer)
            else:
                print("❌ GUI更新停止，错误过多")
                self.stop_monitoring()

    def update_plots(self, frame):
        """更新所有图表 - 增强错误处理"""
        if not self.is_monitoring:
            return

        try:
            self.update_counter += 1

            # 更新数据计数
            self.data_count_label.config(text=f"数据包: {self.data_count}")
            self.error_label.config(text=f"错误: {self.error_count}")

            # 更新EMG信号图
            if len(self.emg_buffer) > 0:
                self.ax_emg.clear()
                self.ax_emg.set_title('EMG 原始信号', fontsize=12, fontweight='bold')
                self.ax_emg.set_xlabel('采样点')
                self.ax_emg.set_ylabel('幅值 (ADC)')
                self.ax_emg.grid(True, alpha=0.3)
                self.ax_emg.plot(list(self.emg_buffer), color='#2196F3', linewidth=1)
                self.ax_emg.set_ylim(0, 4096)

            # 更新GSR信号图
            if len(self.gsr_buffer) > 0:
                self.ax_gsr.clear()
                self.ax_gsr.set_title('GSR 原始信号', fontsize=12, fontweight='bold')
                self.ax_gsr.set_xlabel('采样点')
                self.ax_gsr.set_ylabel('幅值 (ADC)')
                self.ax_gsr.grid(True, alpha=0.3)
                self.ax_gsr.plot(list(self.gsr_buffer), color='#FF9800', linewidth=1)
                self.ax_gsr.set_ylim(0, 4096)

            # 更新EMG特征值图
            if len(self.emg_feature_buffer) > 0:
                self.ax_emg_feature.clear()
                self.ax_emg_feature.set_title('EMG 特征值', fontsize=12, fontweight='bold')
                self.ax_emg_feature.set_xlabel('时间')
                self.ax_emg_feature.set_ylabel('特征强度')
                self.ax_emg_feature.grid(True, alpha=0.3)
                self.ax_emg_feature.plot(list(self.emg_feature_buffer), color='#4CAF50', linewidth=2)
                self.ax_emg_feature.set_ylim(0, 1)

            # 更新手势概率图
            if len(self.emg_feature_buffer) > 0:
                self.ax_gesture_prob.clear()
                self.ax_gesture_prob.set_title('手势分类概率', fontsize=12, fontweight='bold')
                self.ax_gesture_prob.set_xlabel('时间')
                self.ax_gesture_prob.set_ylabel('概率')
                self.ax_gesture_prob.set_ylim(0, 1)
                self.ax_gesture_prob.grid(True, alpha=0.3)

                # 绘制各手势的概率
                time_points = list(range(len(self.emg_feature_buffer)))[-20:]
                for i, (gesture, info) in enumerate(self.gesture_states.items()):
                    if gesture == 'Neutral':
                        continue
                    prob_values = []
                    for emg_val in list(self.emg_feature_buffer)[-20:]:
                        # 模拟概率计算
                        if gesture == 'Open':
                            prob = max(0, 1 - emg_val * 2)
                        elif gesture == 'Pinch':
                            prob = max(0, 1 - abs(emg_val - 0.4) * 3)
                        else:  # Fist
                            prob = max(0, min(1, emg_val * 1.5))
                        prob_values.append(prob)

                    self.ax_gesture_prob.plot(time_points, prob_values,
                                            label=gesture, color=info['color'], linewidth=2)

                self.ax_gesture_prob.legend(loc='upper right')

            # 更新激活条形图
            if len(self.activation_buffer) > 0:
                self.ax_activation.clear()
                self.ax_activation.set_title('Signal Activation', fontsize=12, fontweight='bold')
                self.ax_activation.set_xlim(0, 1)
                self.ax_activation.set_ylim(0, len(self.gesture_states))
                self.ax_activation.set_xlabel('激活强度')
                self.ax_activation.set_yticks(range(len(self.gesture_states)))
                self.ax_activation.set_yticklabels(list(self.gesture_states.keys()))

                current_activation = self.activation_buffer[-1]
                for i, (gesture, info) in enumerate(self.gesture_states.items()):
                    if gesture == self.current_gesture:
                        bar_color = info['color']
                        alpha = 0.8
                    else:
                        bar_color = '#cccccc'
                        alpha = 0.3

                    # 计算每个手势的激活强度
                    if gesture == 'Open':
                        activation = max(0, 1 - current_activation * 2)
                    elif gesture == 'Pinch':
                        activation = max(0, 1 - abs(current_activation - 0.4) * 3)
                    elif gesture == 'Fist':
                        activation = max(0, min(1, current_activation * 1.5))
                    else:  # Neutral
                        activation = 0.2

                    self.ax_activation.barh(i, activation, color=bar_color, alpha=alpha, height=0.6)

            # 更新手势时间线
            if len(self.gesture_history) > 0:
                self.ax_timeline.clear()
                self.ax_timeline.set_title('手势识别时间线', fontsize=12, fontweight='bold')
                self.ax_timeline.set_xlabel('时间')
                self.ax_timeline.set_ylabel('手势状态')
                self.ax_timeline.set_ylim(-0.5, len(self.gesture_states) - 0.5)
                self.ax_timeline.grid(True, alpha=0.3)

                # 绘制手势时间线
                time_points = list(range(len(self.gesture_history)))
                gesture_values = []
                gesture_colors = []

                for gesture in self.gesture_history:
                    if gesture in self.gesture_states:
                        idx = list(self.gesture_states.keys()).index(gesture)
                        gesture_values.append(idx)
                        gesture_colors.append(self.gesture_states[gesture]['color'])

                if gesture_values:
                    self.ax_timeline.scatter(time_points, gesture_values,
                                           c=gesture_colors, s=30, alpha=0.7)
                    self.ax_timeline.plot(time_points, gesture_values,
                                        color='#666666', linewidth=1, alpha=0.5)

                self.ax_timeline.set_yticks(range(len(self.gesture_states)))
                self.ax_timeline.set_yticklabels(list(self.gesture_states.keys()))

            # 更新状态标签
            self.update_status_labels()

            # 刷新画布
            self.canvas.draw()

        except Exception as e:
            print(f"更新图表错误: {e}")
            traceback.print_exc()

    def update_status_labels(self):
        """更新状态标签"""
        try:
            # 更新手势状态
            gesture_info = self.gesture_states[self.current_gesture]
            self.gesture_label.config(
                text=f"[{gesture_info['symbol']}] {gesture_info['description']}",
                fg=gesture_info['color']
            )

            # 更新置信度
            confidence_percent = int(self.gesture_confidence * 100)
            self.confidence_label.config(text=f"置信度: {confidence_percent}%")

            # 更新信号质量
            if len(self.emg_buffer) > 0:
                emg_std = np.std(list(self.emg_buffer)[-50:])
                emg_quality = "良好" if emg_std > 50 else "弱"
                self.emg_quality_label.config(text=f"EMG: {emg_quality} (σ={emg_std:.1f})")

            if len(self.gsr_buffer) > 0:
                gsr_std = np.std(list(self.gsr_buffer)[-50:])
                gsr_quality = "良好" if gsr_std > 10 else "稳定"
                self.gsr_quality_label.config(text=f"GSR: {gsr_quality} (σ={gsr_std:.1f})")

        except Exception as e:
            print(f"更新状态标签错误: {e}")

    def run(self):
        """运行应用"""
        def on_closing():
            print("正在关闭应用...")
            self.running = False
            self.stop_monitoring()

            if self.serial_conn:
                self.serial_conn.close()

            self.root.quit()
            self.root.destroy()

        self.root.protocol("WM_DELETE_WINDOW", on_closing)

        print("🦾 EchoWrist 稳定版手势识别系统启动成功!")
        print("📋 功能说明:")
        print("   • 实时EMG/GSR信号采集")
        print("   • 手势识别: 张开/捏合/握拳")
        print("   • 6面板实时可视化")
        print("   • 自动校准系统")
        print("   • 增强错误处理")
        print("\n🎮 使用说明:")
        print("   1. 确保ESP32-C3设备已连接")
        print("   2. 点击'🚀 开始监测'")
        print("   3. 观察手势识别结果")
        print("   4. 移动手指测试不同手势")

        try:
            self.root.mainloop()
        except KeyboardInterrupt:
            print("\n程序被用户中断")
        except Exception as e:
            print(f"运行时错误: {e}")
            traceback.print_exc()

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='EchoWrist 稳定版手势识别系统')
    parser.add_argument('--port', type=str, default='/dev/cu.usbmodem2101',
                       help='串口设备路径')
    parser.add_argument('--baudrate', type=int, default=115200,
                       help='波特率')
    parser.add_argument('--safe', action='store_true',
                       help='安全模式：禁用动画缓存、降低刷新率、自动重启')
    parser.add_argument('--no-gui', action='store_true',
                       help='无GUI模式：仅在终端显示数据')

    args = parser.parse_args()

    # 重启机制
    restart_count = 0
    max_restarts = 3

    while restart_count <= max_restarts:
        try:
            print(f"🚀 启动 EchoWrist 手势识别系统 (第{restart_count + 1}次尝试)")
            if args.safe:
                print("🛡️ 安全模式已启用")
            if args.no_gui:
                print("🖥️ 无GUI模式已启用")

            app = EchoWristGestureStable(
                port=args.port,
                baudrate=args.baudrate,
                safe_mode=args.safe,
                no_gui=args.no_gui
            )

            # 无GUI模式直接运行数据监测
            if args.no_gui:
                print("📡 开始数据监控，按Ctrl+C停止...")
                try:
                    while app.running:
                        time.sleep(1)
                except KeyboardInterrupt:
                    print("\n⏹️ 用户停止监控")
                    app.running = False
                    if app.serial_conn:
                        app.serial_conn.close()
                    break
            else:
                app.run()

            # 正常退出
            break

        except Exception as e:
            restart_count += 1
            print(f"❌ 启动失败: {e}")
            traceback.print_exc()

            if restart_count <= max_restarts:
                print(f"🔄 {3}秒后自动重启 (第{restart_count}/{max_restarts}次)...")
                time.sleep(3)
            else:
                print("❌ 重启次数过多，请检查设备连接或系统环境")
                break