#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
EchoWrist 调试版本 - 显示原始数据流
用于诊断传感器数据问题
"""

import tkinter as tk
from tkinter import ttk, scrolledtext
import threading
import time
import serial
import serial.tools.list_ports
from collections import deque
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.animation import FuncAnimation
import numpy as np

class EchoWristDebug:
    def __init__(self, port='/dev/cu.usbmodem2101', baudrate=115200):
        self.port = port
        self.baudrate = baudrate
        self.serial_conn = None
        self.is_connected = False
        self.running = True

        # 数据缓冲区
        self.emg_buffer = deque(maxlen=200)
        self.gsr_buffer = deque(maxlen=200)
        self.raw_data_log = deque(maxlen=50)

        # 创建主窗口
        self.root = tk.Tk()
        self.root.title("🔍 EchoWrist 调试版 - 传感器数据诊断")
        self.root.geometry("1400x800")
        self.root.configure(bg='#f0f0f0')

        # 设置UI
        self.setup_ui()

        # 连接设备
        self.connect_device()

    def setup_ui(self):
        """设置用户界面"""
        # 顶部标题
        title_frame = tk.Frame(self.root, bg='#FF5722', height=60)
        title_frame.pack(fill=tk.X, padx=5, pady=5)

        title_label = tk.Label(title_frame,
                              text="🔍 EchoWrist 传感器数据诊断工具",
                              font=('Arial', 18, 'bold'),
                              fg='white', bg='#FF5722')
        title_label.pack(pady=15)

        # 主要内容区域
        main_container = tk.Frame(self.root, bg='#f0f0f0')
        main_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # 左侧控制面板
        control_frame = tk.Frame(main_container, bg='white', relief=tk.RAISED, borderwidth=2, width=300)
        control_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        control_frame.pack_propagate(False)

        # 设备状态
        device_frame = tk.LabelFrame(control_frame, text="📡 设备状态",
                                    font=('Arial', 12, 'bold'), bg='white')
        device_frame.pack(padx=10, pady=10, fill=tk.X)

        self.device_status_label = tk.Label(device_frame,
                                          text="🔌 未连接",
                                          font=('Arial', 11),
                                          fg='#F44336', bg='white')
        self.device_status_label.pack(pady=5)

        self.port_label = tk.Label(device_frame,
                                  text=f"端口: {self.port}",
                                  font=('Arial', 10),
                                  fg='#666666', bg='white')
        self.port_label.pack(pady=2)

        # 数据统计
        stats_frame = tk.LabelFrame(control_frame, text="📊 数据统计",
                                   font=('Arial', 12, 'bold'), bg='white')
        stats_frame.pack(padx=10, pady=10, fill=tk.X)

        self.data_count_label = tk.Label(stats_frame,
                                        text="数据包: 0",
                                        font=('Arial', 10),
                                        fg='#666666', bg='white')
        self.data_count_label.pack(pady=2)

        self.error_count_label = tk.Label(stats_frame,
                                        text="错误: 0",
                                        font=('Arial', 10),
                                        fg='#F44336', bg='white')
        self.error_count_label.pack(pady=2)

        # 最新数据
        latest_frame = tk.LabelFrame(control_frame, text="📈 最新数据",
                                    font=('Arial', 12, 'bold'), bg='white')
        latest_frame.pack(padx=10, pady=10, fill=tk.X)

        self.emg_latest_label = tk.Label(latest_frame,
                                        text="EMG: --",
                                        font=('Arial', 11, 'bold'),
                                        fg='#2196F3', bg='white')
        self.emg_latest_label.pack(pady=3)

        self.gsr_latest_label = tk.Label(latest_frame,
                                        text="GSR: --",
                                        font=('Arial', 11, 'bold'),
                                        fg='#FF9800', bg='white')
        self.gsr_latest_label.pack(pady=3)

        # 控制按钮
        button_frame = tk.Frame(control_frame, bg='white')
        button_frame.pack(pady=20)

        self.connect_btn = tk.Button(button_frame,
                                   text="🔄 重新连接",
                                   font=('Arial', 11, 'bold'),
                                   bg='#4CAF50', fg='white',
                                   command=self.reconnect_device,
                                   width=15, height=2)
        self.connect_btn.pack(pady=5)

        self.clear_btn = tk.Button(button_frame,
                                 text="🗑️ 清除数据",
                                 font=('Arial', 10),
                                 bg='#FF9800', fg='white',
                                 command=self.clear_data,
                                 width=15, height=1)
        self.clear_btn.pack(pady=5)

        # 右侧数据显示区域
        right_container = tk.Frame(main_container, bg='#f0f0f0')
        right_container.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        # 原始数据日志
        log_frame = tk.LabelFrame(right_container, text="📝 原始数据日志",
                                 font=('Arial', 12, 'bold'), bg='white')
        log_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        self.log_text = scrolledtext.ScrolledText(log_frame, height=10,
                                                 font=('Courier', 9),
                                                 bg='#f8f8f8')
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # 图表区域
        chart_frame = tk.Frame(right_container, bg='white', relief=tk.RAISED, borderwidth=2)
        chart_frame.pack(fill=tk.BOTH, expand=True)

        # 创建matplotlib图形
        self.fig = plt.Figure(figsize=(10, 4), facecolor='white', tight_layout=True)

        # EMG信号图
        self.ax_emg = self.fig.add_subplot(121)
        self.ax_emg.set_title('📈 EMG 信号', fontsize=12, fontweight='bold')
        self.ax_emg.set_xlabel('采样点')
        self.ax_emg.set_ylabel('幅值 (ADC)')
        self.ax_emg.grid(True, alpha=0.3)
        self.ax_emg.set_ylim(0, 4096)

        # GSR信号图
        self.ax_gsr = self.fig.add_subplot(122)
        self.ax_gsr.set_title('📊 GSR 信号', fontsize=12, fontweight='bold')
        self.ax_gsr.set_xlabel('采样点')
        self.ax_gsr.set_ylabel('幅值 (ADC)')
        self.ax_gsr.grid(True, alpha=0.3)
        self.ax_gsr.set_ylim(0, 4096)

        # 创建画布
        self.canvas = FigureCanvasTkAgg(self.fig, chart_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # 启动动画
        self.animation = FuncAnimation(self.fig, self.update_plots,
                                     interval=100, blit=False)

    def connect_device(self):
        """连接串口设备"""
        try:
            if self.serial_conn:
                self.serial_conn.close()

            self.serial_conn = serial.Serial(self.port, self.baudrate, timeout=0.1)
            self.is_connected = True
            self.device_status_label.config(text="✅ 已连接", fg='#4CAF50')
            self.log_message(f"✅ 成功连接到 {self.port}")

            # 启动数据读取线程
            self.data_thread = threading.Thread(target=self.read_serial_data, daemon=True)
            self.data_thread.start()

        except Exception as e:
            self.is_connected = False
            error_msg = f"❌ 连接失败: {str(e)}"
            self.device_status_label.config(text=error_msg, fg='#F44336')
            self.log_message(error_msg)

    def reconnect_device(self):
        """重新连接设备"""
        self.log_message("🔄 重新连接设备...")
        self.connect_device()

    def clear_data(self):
        """清除所有数据"""
        self.emg_buffer.clear()
        self.gsr_buffer.clear()
        self.raw_data_log.clear()
        self.log_text.delete(1.0, tk.END)
        self.log_message("🗑️ 数据已清除")

    def log_message(self, message):
        """添加日志消息"""
        timestamp = time.strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)

    def safe_parse_data(self, line):
        """安全解析数据行"""
        try:
            line = line.strip()
            if not line:
                return None, None, None

            # 处理两种格式: "RAW:4095,839" 和 "095,1339"
            if line.startswith('RAW:'):
                data_part = line[4:]
                prefix = 'RAW:'
            else:
                data_part = line
                prefix = ''

            # 分割并解析
            parts = data_part.split(',')
            if len(parts) >= 2:
                try:
                    emg_raw = int(parts[0].strip())
                    gsr_raw = int(parts[1].strip())

                    # 验证数据范围
                    if 0 <= emg_raw <= 4095 and 0 <= gsr_raw <= 4095:
                        return emg_raw, gsr_raw, f"{prefix}{data_part}"
                except ValueError:
                    pass

        except Exception as e:
            pass

        return None, None, None

    def read_serial_data(self):
        """读取串口数据"""
        data_count = 0
        error_count = 0

        while self.running and self.is_connected:
            try:
                if self.serial_conn and self.serial_conn.in_waiting > 0:
                    line = self.serial_conn.readline().decode('utf-8', errors='ignore').strip()

                    emg_raw, gsr_raw, raw_str = self.safe_parse_data(line)

                    if emg_raw is not None and gsr_raw is not None:
                        # 记录原始数据
                        self.raw_data_log.append(raw_str)

                        # 添加到缓冲区
                        self.emg_buffer.append(emg_raw)
                        self.gsr_buffer.append(gsr_raw)

                        # 更新统计
                        data_count += 1

                        # 每10个数据记录一次日志
                        if data_count % 10 == 0:
                            self.log_message(f"数据: EMG={emg_raw:4d}, GSR={gsr_raw:4d}")

                    else:
                        error_count += 1
                        if line:  # 只记录非空行的错误
                            self.log_message(f"❌ 解析失败: '{line}'")

                    # 更新UI（在主线程中）
                    self.root.after(0, self.update_stats, data_count, error_count, emg_raw, gsr_raw)

            except serial.SerialException as e:
                self.log_message(f"❌ 串口错误: {e}")
                self.is_connected = False
                self.root.after(0, lambda: self.device_status_label.config(text="❌ 连接断开", fg='#F44336'))
                break
            except Exception as e:
                error_count += 1
                self.log_message(f"❌ 读取错误: {e}")

            time.sleep(0.01)

    def update_stats(self, data_count, error_count, emg_raw, gsr_raw):
        """更新统计显示"""
        self.data_count_label.config(text=f"数据包: {data_count}")
        self.error_count_label.config(text=f"错误: {error_count}")

        if emg_raw is not None:
            self.emg_latest_label.config(text=f"EMG: {emg_raw:4d}")
        if gsr_raw is not None:
            self.gsr_latest_label.config(text=f"GSR: {gsr_raw:4d}")

    def update_plots(self, frame):
        """更新图表"""
        if len(self.emg_buffer) > 0:
            # 更新EMG图
            self.ax_emg.clear()
            self.ax_emg.set_title('📈 EMG 信号', fontsize=12, fontweight='bold')
            self.ax_emg.set_xlabel('采样点')
            self.ax_emg.set_ylabel('幅值 (ADC)')
            self.ax_emg.grid(True, alpha=0.3)
            self.ax_emg.plot(list(self.emg_buffer), color='#2196F3', linewidth=1)
            self.ax_emg.set_ylim(0, 4096)

            # 添加基线
            self.ax_emg.axhline(y=2048, color='red', linestyle='--', alpha=0.5, label='基线')

        if len(self.gsr_buffer) > 0:
            # 更新GSR图
            self.ax_gsr.clear()
            self.ax_gsr.set_title('📊 GSR 信号', fontsize=12, fontweight='bold')
            self.ax_gsr.set_xlabel('采样点')
            self.ax_gsr.set_ylabel('幅值 (ADC)')
            self.ax_gsr.grid(True, alpha=0.3)
            self.ax_gsr.plot(list(self.gsr_buffer), color='#FF9800', linewidth=1)
            self.ax_gsr.set_ylim(0, 4096)

            # 添加基线
            self.ax_gsr.axhline(y=2048, color='red', linestyle='--', alpha=0.5, label='基线')

        self.canvas.draw()

    def run(self):
        """运行应用"""
        def on_closing():
            self.running = False
            if self.serial_conn:
                self.serial_conn.close()
            self.root.quit()
            self.root.destroy()

        self.root.protocol("WM_DELETE_WINDOW", on_closing)

        self.log_message("🔍 EchoWrist 调试工具启动")
        self.log_message(f"📡 目标设备: {self.port}")
        self.log_message("📋 观察EMG和GSR传感器数据流")

        self.root.mainloop()

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='EchoWrist 传感器数据调试工具')
    parser.add_argument('--port', type=str, default='/dev/cu.usbmodem2101',
                       help='串口设备路径')
    parser.add_argument('--baudrate', type=int, default=115200,
                       help='波特率')

    args = parser.parse_args()

    app = EchoWristDebug(port=args.port, baudrate=args.baudrate)
    app.run()