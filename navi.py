import json
import os
import tkinter as tk
from PIL import Image, ImageTk

# ============ 基本配置 ============
# 地图文件名（请把你的图片改名为这个或改成你自己的）
MAP_FILE = "image.jpg"
# 点坐标保存文件
POINTS_FILE = "point.json"


# ============ 1. 定义关键地点（相对坐标 0~1） ============
# 注意：这里用的是“相对坐标”，和图片分辨率无关，方便以后换图或微调
# 这些值是根据你那张图大致估出来的，后续可以用鼠标拾取再精修
POI_REL = {
    "足球场":  (0.195, 0.285),
    "专家公寓": (0.185, 0.495),
    "食堂":    (0.35, 0.550),
    "西电正门": (0.472, 0.405),

    "广大正门": (0.605, 0.425),
    "博算楼":  (0.615, 0.250),
    "博信楼":  (0.690, 0.190),
    "图书馆":  (0.750, 0.220),
    "宿舍":    (0.735, 0.090),
}


def rel_to_abs(rel_xy, width, height):
    """相对坐标 (0~1) -> 像素坐标"""
    rx, ry = rel_xy
    return int(rx * width), int(ry * height)


# ============ 2. 加载地图 ============

if not os.path.exists(MAP_FILE):
    raise FileNotFoundError(f"未找到地图文件 {MAP_FILE}，请确认和本脚本在同一目录。")

img = Image.open(MAP_FILE)
W, H = img.size

root = tk.Tk()
root.title("Step1：关键点命名与写入")

canvas = tk.Canvas(root, width=W, height=H)
canvas.pack()
photo = ImageTk.PhotoImage(img)
canvas.create_image(0, 0, anchor=tk.NW, image=photo)


# ============ 3. 把相对坐标转换为像素坐标并画出来 ============

poi_pixels = {}  # 记录各点的像素坐标，后面可以用来画线

R = 5  # 小圆点半径

for name, rel in POI_REL.items():
    x, y = rel_to_abs(rel, W, H)
    poi_pixels[name] = (x, y)

    # 画红色小圆点
    canvas.create_oval(
        x - R, y - R, x + R, y + R,
        fill="red", outline="white", width=2, tags="poi"
    )
    # 写文字标签（白字黑边更清晰，这里先简单写白字）
    canvas.create_text(
        x + 10, y,
        text=name,
        anchor="w",
        fill="white",
        font=("Microsoft YaHei", 10, "bold"),
        tags="poi"
    )


# ============ 4. 保存点坐标到 JSON 文件 ============

# 保存“相对坐标”，后续算法可以用它来重新计算像素位置
with open(POINTS_FILE, "w", encoding="utf-8") as f:
    json.dump(
        {
            "image_width": W,
            "image_height": H,
            "points_relative": POI_REL,
        },
        f,
        ensure_ascii=False,
        indent=2,
    )

info = tk.Label(
    root,
    text=f"已将 {len(POI_REL)} 个关键点写入 {POINTS_FILE}\n"
         f"下一步可以在此基础上设计路网和最短路径算法。",
    bg="#333333",
    fg="white",
    font=("Microsoft YaHei", 10),
)
info.pack(fill=tk.X)

root.mainloop()
