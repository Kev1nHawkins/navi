import json
import os
import math
import tkinter as tk
from PIL import Image, ImageTk

# ========= 基本配置 =========
MAP_FILE = "image.jpg"      # 地图图片
POINTS_FILE = "point.json"  # 第一步生成的点坐标文件


# ========= 一些工具函数 =========
def rel_to_abs(rel_xy, width, height):
    """相对坐标 (0~1) -> 像素坐标"""
    rx, ry = rel_xy
    return int(rx * width), int(ry * height)


def abs_to_rel(x, y, width, height):
    """像素坐标 -> 相对坐标 (0~1)"""
    return round(x / width, 6), round(y / height, 6)


def distance(p1, p2, locations):
    x1, y1 = locations[p1]
    x2, y2 = locations[p2]
    return math.hypot(x2 - x1, y2 - y1)


# ========= 1. 读入图片和 point.json =========
if not os.path.exists(MAP_FILE):
    raise FileNotFoundError(f"未找到地图文件 {MAP_FILE}，请确认和本脚本在同一目录。")

if not os.path.exists(POINTS_FILE):
    raise FileNotFoundError(f"未找到 {POINTS_FILE}，请先运行你 Step1 的脚本生成它。")

with open(POINTS_FILE, "r", encoding="utf-8") as f:
    data = json.load(f)

poi_rel = data.get("points_relative", {})
hidden_rel_list = data.get("hidden_points", [])  # 可能不存在，第一次为空列表

# 加载地图
img = Image.open(MAP_FILE)
W, H = img.size

root = tk.Tk()
root.title("Step2：路网隐形点 + 简单导航")

left = tk.Frame(root)
left.pack(side=tk.LEFT)
right = tk.Frame(root)
right.pack(side=tk.RIGHT, fill=tk.Y)

canvas = tk.Canvas(left, width=W, height=H)
canvas.pack()
photo = ImageTk.PhotoImage(img)
canvas.create_image(0, 0, anchor=tk.NW, image=photo)

# ========= 2. 构造坐标字典 =========
# 大地点：足球场/图书馆 等
poi_pixels = {name: rel_to_abs(rel, W, H) for name, rel in poi_rel.items()}

# 隐形点：H1/H2/...，按 hidden_points 列表顺序
hidden_order = []          # ["H1","H2",...]
hidden_rel = {}            # "H1" -> (rx,ry)
hidden_pixels = {}         # "H1" -> (x,y)

for item in hidden_rel_list:
    hid = item["id"]
    rx, ry = item["rel"]
    hidden_order.append(hid)
    hidden_rel[hid] = (rx, ry)
    hidden_pixels[hid] = rel_to_abs((rx, ry), W, H)

# 所有用于画线/算距离的点：大地点 + 隐形点
locations = {}
locations.update(poi_pixels)
locations.update(hidden_pixels)


# ========= 3. 画点 =========
def draw_all_points():
    canvas.delete("poi")
    R = 5

    # 大地点：红点 + 文本
    for name, (x, y) in poi_pixels.items():
        canvas.create_oval(
            x - R, y - R, x + R, y + R,
            fill="red", outline="white", width=2, tags="poi"
        )
        canvas.create_text(
            x + 10, y,
            text=name,
            anchor="w",
            fill="white",
            font=("Microsoft YaHei", 10, "bold"),
            tags="poi"
        )

    # 隐形点：小蓝点 + ID（为了你编辑方便，可以之后改成不显示）
    for hid in hidden_order:
        x, y = hidden_pixels[hid]
        canvas.create_oval(
            x - 3, y - 3, x + 3, y + 3,
            fill="#00bcd4", outline="white", width=1, tags="poi"
        )
        canvas.create_text(
            x + 8, y - 8,
            text=hid,
            anchor="w",
            fill="#00bcd4",
            font=("Microsoft YaHei", 8),
            tags="poi"
        )


# ========= 4. 路径组装逻辑 =========
def assemble_route(start, end):
    """
    目前的策略非常简单：
    - 不管起点终点是谁，路径都按：
      [起点] -> H1 -> H2 -> ... -> Hn -> [终点]
    - 这样你只要按顺序把隐形点放在“合法道路”上，
      整条折线就会沿着你画的路走。
    - 以后如果你想：
        只在跨区时使用隐形点 / 为每条路网单独指定点序，
      都是改这里就行。
    """
    if start == end:
        return [start], 0.0

    route_nodes = [start] + hidden_order + [end]

    # 去掉连续重复节点（以防万一）
    clean_nodes = [route_nodes[0]]
    for n in route_nodes[1:]:
        if n != clean_nodes[-1]:
            clean_nodes.append(n)

    total = 0.0
    for i in range(len(clean_nodes) - 1):
        total += distance(clean_nodes[i], clean_nodes[i + 1], locations)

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


# ========= 5. 右侧导航 UI =========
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


# ========= 6. 隐形点编辑功能 =========
tk.Label(right, text="—— 路网隐形点编辑 ——").pack(pady=(15, 4))

add_mode = tk.BooleanVar(value=False)


def toggle_add_mode():
    add_mode.set(not add_mode.get())
    if add_mode.get():
        btn_add_hidden.config(text="添加隐形点：开启（点击地图放点）")
    else:
        btn_add_hidden.config(text="添加隐形点：关闭")


def on_canvas_click(event):
    if not add_mode.get():
        return
    # 创建新隐形点 ID
    hid = f"H{len(hidden_order) + 1}"
    hidden_order.append(hid)

    # 记录相对坐标 & 像素坐标
    rx, ry = abs_to_rel(event.x, event.y, W, H)
    hidden_rel[hid] = (rx, ry)
    hidden_pixels[hid] = (event.x, event.y)
    locations[hid] = (event.x, event.y)

    draw_all_points()

    result_label.config(
        text=f"已添加隐形点 {hid} 于像素({event.x}, {event.y})，相对坐标({rx}, {ry})"
    )


def save_hidden_points():
    """把隐形点写回 point.json"""
    hidden_list = [
        {"id": hid, "rel": list(hidden_rel[hid])}
        for hid in hidden_order
    ]
    data_out = {
        "image_width": W,
        "image_height": H,
        "points_relative": poi_rel,
        "hidden_points": hidden_list,
    }
    with open(POINTS_FILE, "w", encoding="utf-8") as f:
        json.dump(data_out, f, ensure_ascii=False, indent=2)

    result_label.config(
        text=f"已将 {len(hidden_order)} 个隐形点保存到 {POINTS_FILE}"
    )


btn_add_hidden = tk.Button(right, text="添加隐形点：关闭", command=toggle_add_mode)
btn_add_hidden.pack(pady=4)

tk.Button(right, text="保存隐形点到 point.json", command=save_hidden_points).pack(pady=4)

canvas.bind("<Button-1>", on_canvas_click)

# 初始绘制
draw_all_points()

root.mainloop()

