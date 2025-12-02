import json
import os
import math
import tkinter as tk
from PIL import Image, ImageTk

# ========= 基本配置 =========
MAP_FILE = "image.jpg"
POINTS_FILE = "point.json"


# ========= 工具函数 =========
def rel_to_abs(rel_xy, width, height):
    rx, ry = rel_xy
    return int(rx * width), int(ry * height)


def distance_xy(p1, p2):
    x1, y1 = p1
    x2, y2 = p2
    return math.hypot(x2 - x1, y2 - y1)


# ========= 1. 读入图片和 point.json =========
if not os.path.exists(MAP_FILE):
    raise FileNotFoundError(f"未找到地图文件 {MAP_FILE}，请确认和本脚本在同一目录。")

if not os.path.exists(POINTS_FILE):
    raise FileNotFoundError(f"未找到 {POINTS_FILE}，请先完成 step1 + step2 生成它。")

with open(POINTS_FILE, "r", encoding="utf-8") as f:
    data = json.load(f)

poi_rel = data.get("points_relative", {})
hidden_points_data = data.get("hidden_points", [])  # [{"id": "H1", "rel": [rx,ry]}, ...]

# ========= 2. 加载地图 =========
img = Image.open(MAP_FILE)
W, H = img.size

root = tk.Tk()
root.title("Step3：路网隐形点导航（隐形点已隐藏）")

left = tk.Frame(root)
left.pack(side=tk.LEFT)
right = tk.Frame(root)
right.pack(side=tk.RIGHT, fill=tk.Y)

canvas = tk.Canvas(left, width=W, height=H)
canvas.pack()
photo = ImageTk.PhotoImage(img)
canvas.create_image(0, 0, anchor=tk.NW, image=photo)

# ========= 3. 构造坐标字典 =========
# 大地点像素坐标
poi_pixels = {name: rel_to_abs(rel, W, H) for name, rel in poi_rel.items()}

# 隐形点像素坐标（不画出来，只用于路径）
hidden_order = []    # ["H1","H2",...]
hidden_pixels = {}   # "H1" -> (x,y)

for item in hidden_points_data:
    hid = item["id"]
    rx, ry = item["rel"]
    hidden_order.append(hid)
    hidden_pixels[hid] = rel_to_abs((rx, ry), W, H)

# 所有用于算距离的点：大地点 + 隐形点
locations = {}
locations.update(poi_pixels)
locations.update(hidden_pixels)


# ========= 4. 画大地点（红点） =========
def draw_pois():
    canvas.delete("poi")
    # 什么都不画，让大点也“隐形”


# ========= 5. 路径组装逻辑（核心） =========
def nearest_hidden(point_name):
    """找到离某个大地点最近的隐形点 ID（H1/H2/...）"""
    if not hidden_order:
        return None
    px, py = locations[point_name]
    best_id = None
    best_d = None
    for hid in hidden_order:
        hx, hy = hidden_pixels[hid]
        d = (hx - px) ** 2 + (hy - py) ** 2
        if best_d is None or d < best_d:
            best_d = d
            best_id = hid
    return best_id


def assemble_route(start, end):

    if start == end:
        return [start], 0.0

    if not hidden_order:
        # 没有隐形点，直接连线
        return [start, end], distance_xy(locations[start], locations[end])

    hs = nearest_hidden(start)
    he = nearest_hidden(end)
    if hs is None or he is None:
        return [start, end], distance_xy(locations[start], locations[end])

    i = hidden_order.index(hs)
    j = hidden_order.index(he)

    if i <= j:
        segment = hidden_order[i:j + 1]
    else:
        # 反向走
        segment = list(reversed(hidden_order[j:i + 1]))

    # 组装完整节点序列：start -> segment -> end
    nodes = [start] + segment + [end]

    # 去掉连续重复节点（理论上不会重复，这里防御一下）
    clean_nodes = [nodes[0]]
    for n in nodes[1:]:
        if n != clean_nodes[-1]:
            clean_nodes.append(n)

    # 计算总距离
    total = 0.0
    for k in range(len(clean_nodes) - 1):
        p1 = locations[clean_nodes[k]]
        p2 = locations[clean_nodes[k + 1]]
        total += distance_xy(p1, p2)

    return clean_nodes, total


def draw_route(nodes, color="red"):
    canvas.delete("route", "start_end")
    # 画线
    for i in range(len(nodes) - 1):
        x1, y1 = locations[nodes[i]]
        x2, y2 = locations[nodes[i + 1]]
        canvas.create_line(
            x1, y1, x2, y2,
            fill=color, width=3, tags="route"
        )
    # 起点/终点圈
    sx, sy = locations[nodes[0]]
    ex, ey = locations[nodes[-1]]
    canvas.create_oval(sx - 9, sy - 9, sx + 9, sy + 9,
                       outline="#00c853", width=3, tags="start_end")
    canvas.create_oval(ex - 9, ey - 9, ex + 9, ey + 9,
                       outline="#ff1744", width=3, tags="start_end")


# ========= 6. 右侧导航 UI =========
poi_names = list(poi_rel.keys())
start_var = tk.StringVar(value=poi_names[0])
end_var = tk.StringVar(value=poi_names[1])

tk.Label(right, text="选择起点:").pack(pady=(10, 0))
tk.OptionMenu(right, start_var, *poi_names).pack()

tk.Label(right, text="选择终点:").pack(pady=(10, 0))
tk.OptionMenu(right, end_var, *poi_names).pack()

result_label = tk.Label(right, text="", justify="left", anchor="w")
result_label.pack(pady=10)


def on_show_route():
    s = start_var.get()
    e = end_var.get()
    if s not in locations or e not in locations:
        result_label.config(text="起点或终点不在已知地点中")
        return
    nodes, dist = assemble_route(s, e)
    draw_route(nodes)
    result_label.config(
        text=f"从 {s} 到 {e} 的路径：\n"
             f"{' -> '.join(nodes)}\n"
             f"总长度（像素距离）：{dist:.2f}"
    )


def on_clear_route():
    canvas.delete("route", "start_end")
    result_label.config(text="")


tk.Button(right, text="显示路线", command=on_show_route).pack(pady=4)
tk.Button(right, text="清除路线", command=on_clear_route).pack(pady=4)

# ========= 启动 =========
draw_pois()
root.mainloop()
