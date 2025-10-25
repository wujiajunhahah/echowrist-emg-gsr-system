#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
EchoWrist 简化监控器 - 最稳定的版本
只显示核心数据，避免闪退
"""

import tkinter as tk
from tkinter import scrolledtext
import threading
import time
import serial
import sys

class SimpleEchoWristMonitor:
    def __init__(self, port='/dev/cu.usbmodem2101', baudrate=115200):
        self.port = port
        self.baudrate = baudrate
        self.serial_conn = None
        self.is_connected = False
        self.running = True

        # 数据计数
        self.data_count = 0
        self.error_count = 0

        # 创建最简单的窗口
        self.root = tk.Tk()
        self.root.title("EchoWrist - 数据监控器")
        self.root.geometry("800x600")
        self.root.configure(bg='#2b2b2b')

        # 设置界面
        self.setup_ui()

        # 连接设备
        self.connect_device()

    def setup_ui(self):
        """设置简单的用户界面"""
        # 标题
        title = tk.Label(self.root,
                        text="ECHOWRIST SENSOR MONITOR",
                        font=('Courier', 16, 'bold'),
                        fg='#00ff00', bg='#2b2b2b')
        title.pack(pady=10)

        # 状态框架
        status_frame = tk.Frame(self.root, bg='#2b2b2b')
        status_frame.pack(fill=tk.X, padx=20, pady=5)

        # 连接状态
        self.status_label = tk.Label(status_frame,
                                    text="STATUS: DISCONNECTED",
                                    font=('Courier', 12),
                                    fg='#ff0000', bg='#2b2b2b')
        self.status_label.pack(side=tk.LEFT, padx=10)

        # 数据计数
        self.count_label = tk.Label(status_frame,
                                   text="DATA: 0",
                                   font=('Courier', 12),
                                   fg='#ffff00', bg='#2b2b2b')
        self.count_label.pack(side=tk.LEFT, padx=10)

        # 错误计数
        self.error_label = tk.Label(status_frame,
                                   text="ERRORS: 0",
                                   font=('Courier', 12),
                                   fg='#ff9900', bg='#2b2b2b')
        self.error_label.pack(side=tk.LEFT, padx=10)

        # 最新数据显示
        data_frame = tk.Frame(self.root, bg='#2b2b2b')
        data_frame.pack(fill=tk.X, padx=20, pady=10)

        self.emg_label = tk.Label(data_frame,
                                 text="EMG: ----",
                                 font=('Courier', 14, 'bold'),
                                 fg='#00ffff', bg='#2b2b2b')
        self.emg_label.pack(side=tk.LEFT, padx=20)

        self.gsr_label = tk.Label(data_frame,
                                 text="GSR: ----",
                                 font=('Courier', 14, 'bold'),
                                 fg='#ff00ff', bg='#2b2b2b')
        self.gsr_label.pack(side=tk.LEFT, padx=20)

        # 数据显示区域
        log_label = tk.Label(self.root,
                            text="RAW DATA LOG:",
                            font=('Courier', 12, 'bold'),
                            fg='#00ff00', bg='#2b2b2b')
        log_label.pack(pady=(10, 5))

        # 文本显示区域
        self.text_area = scrolledtext.ScrolledText(
            self.root,
            height=20,
            font=('Courier', 10),
            bg='#1a1a1a',
            fg='#00ff00',
            insertbackground='#00ff00'
        )
        self.text_area.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 20))

        # 控制按钮
        button_frame = tk.Frame(self.root, bg='#2b2b2b')
        button_frame.pack(fill=tk.X, padx=20, pady=(0, 20))

        self.connect_btn = tk.Button(button_frame,
                                    text="CONNECT",
                                    font=('Courier', 12, 'bold'),
                                    bg='#00aa00', fg='white',
                                    command=self.connect_device,
                                    width=15)
        self.connect_btn.pack(side=tk.LEFT, padx=5)

        self.clear_btn = tk.Button(button_frame,
                                  text="CLEAR",
                                  font=('Courier', 12, 'bold'),
                                  bg='#aa0000', fg='white',
                                  command=self.clear_log,
                                  width=15)
        self.clear_btn.pack(side=tk.LEFT, padx=5)

        self.quit_btn = tk.Button(button_frame,
                                 text="QUIT",
                                 font=('Courier', 12, 'bold'),
                                 bg='#0000aa', fg='white',
                                 command=self.quit_app,
                                 width=15)
        self.quit_btn.pack(side=tk.LEFT, padx=5)

    def log_message(self, message):
        """添加日志消息到文本区域"""
        timestamp = time.strftime("%H:%M:%S")
        try:
            self.text_area.insert(tk.END, f"[{timestamp}] {message}\n")
            self.text_area.see(tk.END)

            # 限制行数，避免内存过多
            lines = int(self.text_area.index('end-1c').split('.')[0])
            if lines > 1000:
                self.text_area.delete('1.0', '100.0')
        except:
            pass  # 避免UI更新错误

    def connect_device(self):
        """连接设备"""
        try:
            self.log_message(f"尝试连接到 {self.port}...")

            if self.serial_conn:
                self.serial_conn.close()

            self.serial_conn = serial.Serial(self.port, self.baudrate, timeout=0.1)
            self.is_connected = True

            self.status_label.config(text="STATUS: CONNECTED", fg='#00ff00')
            self.log_message(f"✅ 成功连接到 {self.port}")

            # 启动数据读取线程
            if not hasattr(self, 'data_thread') or not self.data_thread.is_alive():
                self.running = True
                self.data_thread = threading.Thread(target=self.read_data, daemon=True)
                self.data_thread.start()

        except Exception as e:
            self.is_connected = False
            error_msg = f"❌ 连接失败: {e}"
            self.status_label.config(text="STATUS: DISCONNECTED", fg='#ff0000')
            self.log_message(error_msg)

    def parse_data(self, line):
        """解析数据行"""
        try:
            line = line.strip()
            if not line:
                return None, None

            # 处理 "RAW:4095,839" 格式
            if line.startswith('RAW:'):
                data_part = line[4:]
            else:
                data_part = line

            # 分割数据
            parts = data_part.split(',')
            if len(parts) >= 2:
                emg = int(parts[0].strip())
                gsr = int(parts[1].strip())

                # 验证范围
                if 0 <= emg <= 4095 and 0 <= gsr <= 4095:
                    return emg, gsr

        except:
            pass

        return None, None

    def read_data(self):
        """读取串口数据"""
        consecutive_errors = 0

        while self.running and self.is_connected:
            try:
                if self.serial_conn and self.serial_conn.in_waiting > 0:
                    line = self.serial_conn.readline().decode('utf-8', errors='ignore').strip()

                    if line:
                        emg, gsr = self.parse_data(line)

                        if emg is not None and gsr is not None:
                            # 有效数据
                            self.data_count += 1
                            consecutive_errors = 0

                            # 更新显示
                            self.root.after(0, self.update_display, emg, gsr)

                            # 每10个数据记录一次
                            if self.data_count % 10 == 0:
                                self.root.after(0, self.log_message, f"DATA: EMG={emg:4d}, GSR={gsr:4d}")
                        else:
                            # 解析失败
                            consecutive_errors += 1
                            self.error_count += 1

                            if consecutive_errors <= 5:  # 只记录前5个连续错误
                                self.root.after(0, self.log_message, f"❌ 无效数据: {line}")

                time.sleep(0.01)  # 100Hz

            except serial.SerialException as e:
                self.is_connected = False
                self.root.after(0, self.status_label.config, {"text": "STATUS: DISCONNECTED", "fg": "#ff0000"})
                self.root.after(0, self.log_message, f"❌ 串口错误: {e}")
                break
            except Exception as e:
                self.error_count += 1
                consecutive_errors += 1
                if consecutive_errors <= 3:  # 只记录前3个连续错误
                    self.root.after(0, self.log_message, f"❌ 读取错误: {e}")

                if consecutive_errors > 10:
                    self.root.after(0, self.log_message, "❌ 错误过多，停止读取")
                    break

    def update_display(self, emg, gsr):
        """更新数据显示"""
        try:
            self.count_label.config(text=f"DATA: {self.data_count}")
            self.error_label.config(text=f"ERRORS: {self.error_count}")
            self.emg_label.config(text=f"EMG: {emg:4d}")
            self.gsr_label.config(text=f"GSR: {gsr:4d}")
        except:
            pass

    def clear_log(self):
        """清除日志"""
        try:
            self.text_area.delete('1.0', tk.END)
            self.data_count = 0
            self.error_count = 0
            self.count_label.config(text="DATA: 0")
            self.error_label.config(text="ERRORS: 0")
            self.log_message("日志已清除")
        except:
            pass

    def quit_app(self):
        """退出应用"""
        self.log_message("正在关闭...")
        self.running = False

        if self.serial_conn:
            self.serial_conn.close()

        time.sleep(0.2)
        self.root.quit()
        self.root.destroy()

    def run(self):
        """运行应用"""
        self.log_message("=== EchoWrist 简化监控器启动 ===")
        self.log_message(f"目标设备: {self.port}")
        self.log_message("点击 CONNECT 按钮开始监控数据")
        self.log_message("")

        # 设置关闭事件
        self.root.protocol("WM_DELETE_WINDOW", self.quit_app)

        try:
            self.root.mainloop()
        except KeyboardInterrupt:
            self.quit_app()
        except Exception as e:
            print(f"运行错误: {e}")
            self.quit_app()

if __name__ == "__main__":
    # 最简单的启动方式
    monitor = SimpleEchoWristMonitor()
    monitor.run()