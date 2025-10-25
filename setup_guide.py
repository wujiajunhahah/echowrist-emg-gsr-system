#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
EmotionHand 硬件设置向导
一步一步引导用户完成硬件设置
"""

import serial
import serial.tools.list_ports
import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time

class HardwareSetupWizard:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("EmotionHand 硬件设置向导")
        self.root.geometry("800x600")

        self.current_step = 1
        self.total_steps = 5

        self.setup_ui()

    def setup_ui(self):
        # 标题
        title_label = ttk.Label(self.root,
                               text="EmotionHand 硬件设置向导",
                               font=('Arial', 16, 'bold'))
        title_label.pack(pady=20)

        # 进度条
        self.progress_var = tk.IntVar(value=1)
        self.progress_bar = ttk.Progressbar(self.root,
                                          variable=self.progress_var,
                                          maximum=self.total_steps,
                                          length=600)
        self.progress_bar.pack(pady=10)

        # 步骤显示
        self.step_frame = ttk.LabelFrame(self.root, text="", padding=20)
        self.step_frame.pack(pady=20, padx=20, fill=tk.BOTH, expand=True)

        # 导航按钮
        nav_frame = ttk.Frame(self.root)
        nav_frame.pack(pady=10)

        self.prev_btn = ttk.Button(nav_frame, text="上一步",
                                 command=self.prev_step, state=tk.DISABLED)
        self.prev_btn.pack(side=tk.LEFT, padx=5)

        self.next_btn = ttk.Button(nav_frame, text="下一步",
                                 command=self.next_step)
        self.next_btn.pack(side=tk.LEFT, padx=5)

        self.test_btn = ttk.Button(nav_frame, text="测试连接",
                                command=self.test_connection)
        self.test_btn.pack(side=tk.LEFT, padx=5)

        # 初始显示
        self.show_step()

    def show_step(self):
        """显示当前步骤"""
        # 清除步骤框架
        for widget in self.step_frame.winfo_children():
            widget.destroy()

        if self.current_step == 1:
            self.show_step1()
        elif self.current_step == 2:
            self.show_step2()
        elif self.current_step == 3:
            self.show_step3()
        elif self.current_step == 4:
            self.show_step4()
        elif self.current_step == 5:
            self.show_step5()

        # 更新进度条
        self.progress_var.set(self.current_step)

        # 更新按钮状态
        self.prev_btn.config(state=tk.NORMAL if self.current_step > 1 else tk.DISABLED)
        self.next_btn.config(state=tk.NORMAL if self.current_step < self.total_steps else tk.DISABLED)

        # 更新标题
        step_titles = [
            "步骤 1/5: 硬件连接检查",
            "步骤 2/5: Arduino代码烧录",
            "步骤 3/5: 串口连接测试",
            "步骤 4/5: 系统启动",
            "步骤 5/5: 完成"
        ]
        self.step_frame.config(text=step_titles[self.current_step - 1])

    def show_step1(self):
        """步骤1: 硬件连接检查"""
        # 检测串口
        ports = list(serial.tools.list_ports.comports())

        if ports:
            ports_text = "🔍 发现的串口设备:\n\n"
            for i, port in enumerate(ports, 1):
                ports_text += f"{i}. {port.device}\n"
                if port.description:
                    ports_text += f"   描述: {port.description}\n"
                if port.hwid:
                    ports_text += f"   硬件ID: {port.hwid}\n"
                ports_text += "\n"
        else:
            ports_text = "❌ 未发现串口设备\n\n"

        ports_text += "💡 硬件连接清单:\n"
        ports_text += "   ✅ XIAO ESP32C3 已通过USB连接\n"
        ports_text += "   ✅ EMG模块 (Muscle Sensor v3) 已连接到Pin D2\n"
        ports_text += "   ✅ GSR模块 (Grove GSR v1.2) 已连接到Pin D3\n"
        ports_text += "   ✅ 面包板连接已确认\n"
        ports_text += "   ✅ 电源供应稳定 (3.3V)\n"

        info_label = ttk.Label(self.step_frame, text=ports_text, justify=tk.LEFT)
        info_label.pack()

        # 添加提示
        tip_text = "📝 提示:\n"
        tip_text += "   1. 确保XIAO的电源灯亮起\n"
        tip_text += "   2. 检查USB连接是否牢固\n"
        tip_text += "   3. 如果没有发现设备，请重新插拔USB\n"
        tip_text += "   4. 检查设备管理器中是否有新设备出现"

        tip_label = ttk.Label(self.step_frame, text=tip_text,
                               foreground="blue", justify=tk.LEFT)
        tip_label.pack(pady=(20, 0))

    def show_step2(self):
        """步骤2: Arduino代码烧录"""
        instructions = """
🔥 Arduino IDE 烧录指南:

1. 打开 Arduino IDE

2. 安装XIAO ESP32C3支持包:
   - 文件 → 首选项 → 附加开发板管理器
   - 搜索 "XIAO ESP32C3"
   - 安装 "Seeed XIAO ESP32C3"

3. 选择开发板:
   - 工具 → 开发板
   - 选择 "Seeed XIAO ESP32C3"

4. 加载代码:
   - 文件 → 打开
   - 选择 arduino_xiao_emg_gsr.ino

5. 配置设置:
   - 开发板: Seeed XIAO ESP32C3
   - 端口: 选择对应的串口
   - 上传速度: 115200

6. 烧录代码:
   - 点击上传按钮
   - 等待烧录完成

✅ 烧录成功后，XIAO的LED灯会快速闪烁几次
"""

        instruction_label = ttk.Label(self.step_frame, text=instructions,
                                     justify=tk.LEFT, font=('Courier', 10))
        instruction_label.pack()

        self.test_btn.config(text="测试Arduino连接", state=tk.NORMAL)

    def show_step3(self):
        """步骤3: 串口连接测试"""
        # 获取串口列表
        ports = list(serial.tools.list_ports.comports())

        if not ports:
            ttk.Label(self.step_frame, text="❌ 未发现串口设备",
                         foreground="red", font=('Arial', 12, 'bold')).pack()
            return

        # 串口选择
        port_frame = ttk.Frame(self.step_frame)
        port_frame.pack(pady=10)

        ttk.Label(port_frame, text="选择串口设备:").pack(side=tk.LEFT, padx=5)
        self.port_var = tk.StringVar()
        if ports:
            self.port_var.set(ports[0].device)

        port_combo = ttk.Combobox(port_frame, textvariable=self.port_var,
                                     state="readonly", width=30)
        port_combo.pack(side=tk.LEFT, padx=5)

        self.refresh_btn = ttk.Button(port_frame, text="刷新", command=self.refresh_ports)
        self.refresh_btn.pack(side=tk.LEFT, padx=5)

        # 连接测试区域
        test_frame = ttk.LabelFrame(self.step_frame, text="连接测试", padding=10)
        test_frame.pack(pady=20, fill=tk.X)

        self.connection_status = ttk.Label(test_frame, text="等待测试...",
                                           font=('Arial', 12))
        self.connection_status.pack()

        # 测试按钮
        test_btn_frame = ttk.Frame(test_frame)
        test_btn_frame.pack(pady=10)

        ttk.Button(test_btn_frame, text="开始测试连接",
                   command=self.start_connection_test).pack(side=tk.LEFT, padx=5)

        self.test_btn.config(text="测试连接", state=tk.NORMAL)

    def show_step4(self):
        """步骤4: 系统启动"""
        instructions = """
🚀 启动EmotionHand硬件系统:

1. 确保Arduino代码已烧录完成

2. 运行硬件版系统:
   python emotionhand_hardware.py

3. 系统界面将自动:
   - 检测串口设备
   - 连接到XIAO开发板
   - 开始自动校准
   - 显示实时数据

4. 校准过程:
   - 保持肌肉放松
   - 等待校准完成
   - 开始实时监测

5. 监测功能:
   - 实时EMG信号显示
   - GSR信号变化监测
   - 情绪状态识别
   - 手势识别结果

✅ 成功后，你将看到8个实时数据面板
"""

        instruction_label = ttk.Label(self.step_frame, text=instructions,
                                     justify=tk.LEFT, font=('Arial', 11))
        instruction_label.pack()

        self.test_btn.config(text="启动硬件系统", state=tk.NORMAL)

    def show_step5(self):
        """步骤5: 完成"""
        success_text = """
🎉 恭喜！硬件系统设置完成！

✅ 已完成的工作:
   ✓ 硬件连接检查
   ✓ Arduino代码烧录
   ✓ 串口连接测试
   ✓ 系统启动验证

🎯 系统功能:
   • 6种情绪状态识别
   • 3种手势识别
   • 8个实时可视化面板
   • 自动校准系统
   • 数据保存和导出

📊 使用说明:
   • 连接硬件后启动系统
   • 进行60秒校准
   • 开始实时监测
   • 观察识别结果
   • 保存重要数据

🆘 获得更多功能:
   • 训练个性化模型
   • 导出详细报告
   • 调整识别参数
   • 集成其他传感器

💾 数据管理:
   • 自动保存监测数据
   • JSON格式完整数据
   • 详细的统计报告
   • 时间序列数据

📞 技术支持:
   • GitHub: emotionhand-emg-gsr
   • 完整文档和使用指南

开始你的EmotionHand硬件体验吧！
"""

        success_label = ttk.Label(self.step_frame, text=success_text,
                                      justify=tk.LEFT, font=('Arial', 11))
        success_label.pack()

        self.test_btn.config(state=tk.DISABLED)

    def refresh_ports(self):
        """刷新串口列表"""
        ports = list(serial.tools.list_ports.comports())
        if ports:
            self.port_var.set(ports[0].device)
            messagebox.showinfo("刷新", f"发现 {len(ports)} 个串口设备")
        else:
            messagebox.showwarning("刷新", "未发现串口设备")

    def start_connection_test(self):
        """开始连接测试"""
        port = self.port_var.get()
        if not port:
            messagebox.showerror("错误", "请选择串口设备")
            return

        # 更新状态
        self.connection_status.config(text="正在测试连接...", foreground="blue")
        self.root.update()

        # 在后台线程中测试连接
        def test_thread():
            try:
                ser = serial.Serial(port, 115200, timeout=3)

                # 读取几行数据
                data_count = 0
                start_time = time.time()

                while time.time() - start_time < 5:  # 测试5秒
                    if ser.in_waiting > 0:
                        line = ser.readline().decode('utf-8', errors='ignore').strip()
                        if line:
                            data_count += 1
                            print(f"收到数据: {line}")
                            if 'EmotionHand' in line or 'Setup' in line:
                                self.connection_status.config(
                                    text="✅ 连接成功！已接收到Arduino数据",
                                    foreground="green"
                                )
                                break

                    time.sleep(0.1)

                ser.close()

                if data_count == 0:
                    self.connection_status.config(
                        text="⚠️ 设备已连接，但未收到数据",
                        foreground="orange"
                    )
                else:
                    self.connection_status.config(
                        text=f"✅ 连接成功！接收到 {data_count} 行数据",
                        foreground="green"
                    )

            except Exception as e:
                self.connection_status.config(
                    text=f"❌ 连接失败: {str(e)}",
                    foreground="red"
                )

        threading.Thread(target=test_thread, daemon=True).start()

    def test_connection(self):
        """测试当前选择的串口"""
        port = self.port_var.get()
        if not port:
            messagebox.showerror("错误", "请先选择串口设备")
            return

        try:
            print(f"🔌 测试连接到: {port}")
            ser = serial.Serial(port, 115200, timeout=2)

            # 发送测试数据
            ser.write(b"TEST\n")
            time.sleep(0.5)

            # 读取响应
            if ser.in_waiting > 0:
                response = ser.readline().decode('utf-8', errors='ignore').strip()
                print(f"📥 收到响应: {response}")
                messagebox.showinfo("测试结果", f"设备响应: {response}")
            else:
                print("⚠️ 设备已连接，但没有响应")
                messagebox.showwarning("测试结果", "设备已连接但没有响应")

            ser.close()

        except Exception as e:
            print(f"❌ 测试失败: {e}")
            messagebox.showerror("测试失败", f"无法连接到设备: {e}")

    def next_step(self):
        """下一步"""
        if self.current_step < self.total_steps:
            self.current_step += 1
            self.show_step()

            # 特殊处理
            if self.current_step == 3:
                self.test_connection()

    def prev_step(self):
        """上一步"""
        if self.current_step > 1:
            self.current_step -= 1
            self.show_step()

    def run(self):
        """运行向导"""
        self.root.mainloop()

if __name__ == "__main__":
    app = HardwareSetupWizard()
    app.run()