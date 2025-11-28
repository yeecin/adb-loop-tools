import tkinter as tk
from tkinter import messagebox, ttk
import subprocess
import time
import threading


class AndroidLoopTool:
    def __init__(self, root):
        self.root = root
        self.root.title("安卓设备循环测试工具")
        self.root.geometry("400x350")

        self.is_running = False
        self.stop_event = threading.Event()

        # 界面布局
        self.create_widgets()

    def create_widgets(self):
        # 标题
        label_title = tk.Label(self.root, text="安卓循环重启/恢复出厂工具", font=("Arial", 14, "bold"))
        label_title.pack(pady=15)

        # 循环次数输入
        frame_input = tk.Frame(self.root)
        frame_input.pack(pady=10)

        tk.Label(frame_input, text="设置循环次数:").pack(side=tk.LEFT, padx=5)
        self.entry_count = tk.Entry(frame_input, width=10)
        self.entry_count.insert(0, "5")  # 默认值
        self.entry_count.pack(side=tk.LEFT, padx=5)

        # 模式选择
        frame_mode = tk.Frame(self.root)
        frame_mode.pack(pady=10)
        self.mode_var = tk.StringVar(value="reboot")

        rb_reboot = tk.Radiobutton(frame_mode, text="循环重启 (Reboot)", variable=self.mode_var, value="reboot")
        rb_reboot.pack(anchor=tk.W)

        rb_reset = tk.Radiobutton(frame_mode, text="循环恢复出厂 (Factory Reset)\n(慎用! 数据将丢失)",
                                  variable=self.mode_var, value="reset", fg="red")
        rb_reset.pack(anchor=tk.W)

        # 状态显示
        self.status_label = tk.Label(self.root, text="状态: 待机", fg="blue")
        self.status_label.pack(pady=10)

        # 控制按钮
        frame_btn = tk.Frame(self.root)
        frame_btn.pack(pady=20)

        self.btn_start = tk.Button(frame_btn, text="开始运行", command=self.start_thread, bg="#dddddd", width=10)
        self.btn_start.pack(side=tk.LEFT, padx=10)

        self.btn_stop = tk.Button(frame_btn, text="停止", command=self.stop_process, bg="#ffcccc", width=10,
                                  state=tk.DISABLED)
        self.btn_stop.pack(side=tk.LEFT, padx=10)

    def run_adb_command(self, cmd):
        """执行ADB命令"""
        try:
            result = subprocess.run(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            return result.stdout.strip()
        except Exception as e:
            return str(e)

    def check_device(self):
        """检查是否有设备连接"""
        out = self.run_adb_command("adb devices")
        lines = out.split('\n')
        # 第一行是 "List of devices attached"，之后是设备
        devices = [line for line in lines[1:] if line.strip() and "device" in line]
        return len(devices) > 0

    def wait_for_device(self):
        """等待设备上线"""
        self.status_label.config(text="状态: 等待设备重新连接...")
        # 循环检查直到设备上线或被停止
        while not self.stop_event.is_set():
            if self.check_device():
                # 设备上线后，稍微多等一会儿确保系统稳定
                time.sleep(5)
                return True
            time.sleep(2)
        return False

    def execute_loop(self):
        try:
            count = int(self.entry_count.get())
            mode = self.mode_var.get()
        except ValueError:
            messagebox.showerror("错误", "请输入有效的数字")
            self.reset_ui()
            return

        if not self.check_device():
            messagebox.showerror("错误", "未检测到设备，请检查USB连接和调试模式")
            self.reset_ui()
            return

        if mode == "reset":
            confirm = messagebox.askyesno("高风险警告",
                                          "您选择了【循环恢复出厂设置】。\n\n这将清除设备所有数据！\n\n确定要继续吗？")
            if not confirm:
                self.reset_ui()
                return

        self.is_running = True
        self.stop_event.clear()
        self.btn_start.config(state=tk.DISABLED)
        self.btn_stop.config(state=tk.NORMAL)

        for i in range(1, count + 1):
            if self.stop_event.is_set():
                break

            self.status_label.config(text=f"状态: 正在执行第 {i}/{count} 次循环...")

            # 执行具体命令
            if mode == "reboot":
                print(f"Loop {i}: Sending reboot command...")
                self.run_adb_command("adb reboot")
            elif mode == "reset":
                print(f"Loop {i}: Sending factory reset broadcast...")
                # 注意：这通常需要系统权限或Root权限，或者是工程机
                # 标准广播：am broadcast -a android.intent.action.MASTER_CLEAR
                # 部分厂商可能不同，或者需要 --user 0
                self.run_adb_command("adb shell am broadcast -a android.intent.action.MASTER_CLEAR")
                # 备用命令（需Root）： adb shell recovery --wipe_data

            # 等待设备断开（命令发出后设备会重启）
            time.sleep(10)

            # 等待设备重新上线
            if not self.wait_for_device():
                break  # 如果在等待期间点了停止，就跳出循环

            # 每次循环后的缓冲时间，给系统一点启动时间
            if i < count:
                self.status_label.config(text=f"状态: 设备已上线，等待 30秒 后进行下一次...")
                for _ in range(30):  # 倒计时缓冲
                    if self.stop_event.is_set(): break
                    time.sleep(1)

        if not self.stop_event.is_set():
            self.status_label.config(text="状态: 任务完成")
            messagebox.showinfo("完成", "循环测试已完成！")
        else:
            self.status_label.config(text="状态: 任务已手动停止")

        self.reset_ui()

    def start_thread(self):
        t = threading.Thread(target=self.execute_loop)
        t.daemon = True
        t.start()

    def stop_process(self):
        self.stop_event.set()
        self.status_label.config(text="状态: 正在停止...")

    def reset_ui(self):
        self.is_running = False
        self.btn_start.config(state=tk.NORMAL)
        self.btn_stop.config(state=tk.DISABLED)


if __name__ == "__main__":
    root = tk.Tk()
    app = AndroidLoopTool(root)
    root.mainloop()