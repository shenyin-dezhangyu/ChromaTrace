import tkinter as tk
from tkinter import messagebox
import math

# ---------- 工具函数 ----------
def parse_hex_color(hex_str):
    """解析十六进制颜色字符串，返回 (r, g, b) 或 None"""
    if not hex_str:
        return None
    s = hex_str.strip()
    if s.startswith('#'):
        s = s[1:]
    s = s.replace(' ', '')
    if len(s) == 3:
        s = s[0] + s[0] + s[1] + s[1] + s[2] + s[2]
    if len(s) != 6:
        return None
    if not all(c in '0123456789ABCDEFabcdef' for c in s):
        return None
    try:
        r = int(s[0:2], 16)
        g = int(s[2:4], 16)
        b = int(s[4:6], 16)
    except ValueError:
        return None
    return (r, g, b)

def to_hex(r, g, b):
    """将RGB值转换为十六进制字符串（带#）"""
    def clamp(v):
        return max(0, min(255, round(v)))
    return f"#{clamp(r):02X}{clamp(g):02X}{clamp(b):02X}"

def rgb_to_saturation(r, g, b):
    """计算饱和度（0~1）"""
    maxv = max(r, g, b)
    minv = min(r, g, b)
    if maxv == 0:
        return 0
    return (maxv - minv) / maxv

# ---------- 核心算法 ----------
def restore_color(mixed_hex, bg_hex):
    """
    还原本色，返回字典：
        { 'r', 'g', 'b', 'alpha', 'saturation', 'error' }
    若出错，'error' 包含错误信息
    """
    mixed = parse_hex_color(mixed_hex)
    bg = parse_hex_color(bg_hex)
    if mixed is None:
        return {'error': '被污染的颜色格式无效，请使用 #RRGGBB 或 RRGGBB'}
    if bg is None:
        return {'error': '背景颜色格式无效，请使用 #RRGGBB 或 RRGGBB'}

    mr, mg, mb = mixed
    br, bg_g, bb = bg

    # 如果混合色与背景色相同，本色即背景色，alpha 任意（取1）
    if mr == br and mg == bg_g and mb == bb:
        return {
            'r': br, 'g': bg_g, 'b': bb,
            'alpha': 1.0,
            'saturation': rgb_to_saturation(br, bg_g, bb),
            'is_trivial': True
        }

    best_r = best_g = best_b = 0
    best_alpha = 0
    best_saturation = -1
    found = False

    step = 0.001
    epsilon = 1e-9

    for alpha in range(1, 1001):  # 0.001 ~ 1.000
        a = alpha / 1000.0
        # 计算前景色
        r = br + (mr - br) / a
        g = bg_g + (mg - bg_g) / a
        b = bb + (mb - bb) / a

        # 检查有效范围
        if r < -0.5 or r > 255.5 or g < -0.5 or g > 255.5 or b < -0.5 or b > 255.5:
            continue

        ri = round(r)
        gi = round(g)
        bi = round(b)

        if ri < 0 or ri > 255 or gi < 0 or gi > 255 or bi < 0 or bi > 255:
            continue

        sat = rgb_to_saturation(ri, gi, bi)
        if sat > best_saturation:
            best_saturation = sat
            best_r, best_g, best_b = ri, gi, bi
            best_alpha = a
            found = True

    if not found:
        return {'error': '未找到有效的还原结果，请检查输入颜色是否合理。'}

    return {
        'r': best_r, 'g': best_g, 'b': best_b,
        'alpha': best_alpha,
        'saturation': best_saturation,
        'is_trivial': False
    }

# ---------- GUI 应用 ----------
class ColorRestoreApp:
    def __init__(self, root):
        self.root = root
        root.title("🎨 本色还原 (Python GUI)")
        root.geometry("480x520")
        root.resizable(False, False)

        # 设置样式
        self.font_label = ('Segoe UI', 10)
        self.font_entry = ('Consolas', 11)
        self.font_result = ('Consolas', 16, 'bold')

        # ---------- 输入区域 ----------
        frame_input = tk.Frame(root, padx=20, pady=15)
        frame_input.pack(fill='x')

        # 被污染的颜色
        tk.Label(frame_input, text="被污染的颜色 (混合色):", font=self.font_label, anchor='w').grid(row=0, column=0, sticky='w', pady=(0,2))
        self.mixed_entry = tk.Entry(frame_input, font=self.font_entry, width=18)
        self.mixed_entry.grid(row=1, column=0, padx=(0,10), sticky='w')
        self.mixed_entry.insert(0, "#4A6FA5")
        # 颜色预览小方块
        self.mixed_preview = tk.Label(frame_input, bg="#4A6FA5", width=3, height=1, relief='solid')
        self.mixed_preview.grid(row=1, column=1, padx=(0,10))

        # 背景颜色
        tk.Label(frame_input, text="背景颜色 (底色):", font=self.font_label, anchor='w').grid(row=2, column=0, sticky='w', pady=(10,2))
        self.bg_entry = tk.Entry(frame_input, font=self.font_entry, width=18)
        self.bg_entry.grid(row=3, column=0, padx=(0,10), sticky='w')
        self.bg_entry.insert(0, "#F0F0F0")
        self.bg_preview = tk.Label(frame_input, bg="#F0F0F0", width=3, height=1, relief='solid')
        self.bg_preview.grid(row=3, column=1, padx=(0,10))

        # 按钮
        frame_buttons = tk.Frame(root)
        frame_buttons.pack(pady=10)
        self.restore_btn = tk.Button(frame_buttons, text="✨ 还原本色", command=self.restore, width=14, font=('Segoe UI', 11, 'bold'), bg="#6366f1", fg="white")
        self.restore_btn.pack(side='left', padx=5)
        self.swap_btn = tk.Button(frame_buttons, text="⇄ 交换", command=self.swap, width=10, font=('Segoe UI', 11))
        self.swap_btn.pack(side='left', padx=5)

        # ---------- 结果显示区域 ----------
        frame_result = tk.Frame(root, relief='groove', bd=2, padx=15, pady=15)
        frame_result.pack(fill='both', expand=True, padx=20, pady=10)

        # 色块
        self.color_block = tk.Label(frame_result, bg="#888888", width=12, height=4, relief='ridge')
        self.color_block.grid(row=0, column=0, rowspan=3, padx=(0,20))

        # 十六进制
        self.hex_label = tk.Label(frame_result, text="#RRGGBB", font=self.font_result, fg="#1a1a2e")
        self.hex_label.grid(row=0, column=1, sticky='w')

        # 复制按钮
        self.copy_btn = tk.Button(frame_result, text="📋 复制", command=self.copy_hex, font=('Segoe UI', 9), width=8)
        self.copy_btn.grid(row=0, column=2, padx=(10,0), sticky='w')

        # 透明度
        self.alpha_label = tk.Label(frame_result, text="透明度 α: 0.000", font=('Segoe UI', 10))
        self.alpha_label.grid(row=1, column=1, sticky='w', pady=(5,0))

        # 饱和度
        self.sat_label = tk.Label(frame_result, text="饱和度: 0.0%", font=('Segoe UI', 10))
        self.sat_label.grid(row=2, column=1, sticky='w', pady=(5,0))

        # 状态信息
        self.status_label = tk.Label(frame_result, text="输入颜色后点击「还原本色」", font=('Segoe UI', 9), fg="#888")
        self.status_label.grid(row=3, column=0, columnspan=3, pady=(15,0), sticky='w')

        # 存储当前结果
        self.current_hex = None

        # 绑定事件
        self.mixed_entry.bind('<KeyRelease>', self.update_preview)
        self.bg_entry.bind('<KeyRelease>', self.update_preview)
        self.mixed_entry.bind('<Return>', lambda e: self.restore())
        self.bg_entry.bind('<Return>', lambda e: self.restore())
        root.bind('<Control-Return>', lambda e: self.restore())

        # 初始预览
        self.update_preview()

    def update_preview(self, event=None):
        """更新颜色预览方块"""
        mixed = self.mixed_entry.get().strip()
        bg = self.bg_entry.get().strip()
        mixed_rgb = parse_hex_color(mixed)
        bg_rgb = parse_hex_color(bg)
        if mixed_rgb:
            self.mixed_preview.config(bg=to_hex(*mixed_rgb))
        else:
            self.mixed_preview.config(bg="#ffffff")
        if bg_rgb:
            self.bg_preview.config(bg=to_hex(*bg_rgb))
        else:
            self.bg_preview.config(bg="#ffffff")

    def restore(self):
        """执行还原"""
        mixed = self.mixed_entry.get().strip()
        bg = self.bg_entry.get().strip()

        # 解析并更新预览
        self.update_preview()

        # 验证输入
        if not mixed or not bg:
            messagebox.showerror("输入错误", "请填写两个颜色值")
            return

        result = restore_color(mixed, bg)

        if 'error' in result:
            messagebox.showerror("还原失败", result['error'])
            self.status_label.config(text="错误: " + result['error'], fg="red")
            return

        # 更新显示
        hex_code = to_hex(result['r'], result['g'], result['b'])
        self.current_hex = hex_code
        self.color_block.config(bg=hex_code)
        self.hex_label.config(text=hex_code)
        self.alpha_label.config(text=f"透明度 α: {result['alpha']:.3f}")
        sat_percent = result['saturation'] * 100
        self.sat_label.config(text=f"饱和度: {sat_percent:.1f}%")
        self.status_label.config(text="还原成功", fg="green")

    def swap(self):
        """交换混合色和背景色"""
        mixed = self.mixed_entry.get().strip()
        bg = self.bg_entry.get().strip()
        self.mixed_entry.delete(0, tk.END)
        self.mixed_entry.insert(0, bg)
        self.bg_entry.delete(0, tk.END)
        self.bg_entry.insert(0, mixed)
        self.update_preview()
        self.restore()

    def copy_hex(self):
        """复制当前本色十六进制到剪贴板"""
        if not self.current_hex:
            messagebox.showinfo("提示", "还没有还原结果")
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(self.current_hex)
        self.root.update()
        self.status_label.config(text="已复制到剪贴板", fg="blue")
        # 2秒后恢复状态
        self.root.after(2000, lambda: self.status_label.config(text="还原成功", fg="green"))

# ---------- 启动 ----------
if __name__ == "__main__":
    root = tk.Tk()
    app = ColorRestoreApp(root)
    root.mainloop()