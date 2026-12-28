Attempting to perform the InitializeDefaultDrives operation on the 'FileSystem' provider failed.
from engine import *
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk
import ctypes, io, threading, queue, os, copy

ctypes.windll.user32.SetProcessDPIAware()
r = tk.Tk()
r.title("郴州广电  |  AI 工作室 · 视频转换器")
r.iconbitmap(str(ROOT / "app.ico"))
r.geometry(
    f"{min(1220, r.winfo_screenwidth() - 30)}x{min(810, r.winfo_screenheight() - 85)}"
)
r.minsize(940, 630)
bg = "#101828"
panel = "#19253a"
muted = "#b3c4da"
cyan = "#78eee0"
orange = "#ffac43"
r.configure(bg=bg)
r.option_add("*Font", ("Microsoft YaHei UI", -14))


def frame(parent, side="top", fill="x", expand=False, color=bg, **kw):
    f = tk.Frame(parent, bg=color)
    f.pack(side=side, fill=fill, expand=expand, **kw)
    return f


def label(f, t, color=muted, **kw):
    l = tk.Label(f, text=t, bg=f["bg"], fg=color, **kw)
    l.pack(side="left", padx=6)
    return l


def btn(f, t, fn, c="#283952", side="left"):
    b = tk.Button(
        f,
        text=t,
        command=fn,
        relief="flat",
        bg=c,
        fg=bg if c in (cyan, orange) else "white",
        activebackground="#abc5e8",
        cursor="hand2",
        padx=10,
        pady=5,
    )
    b.pack(side=side, padx=3, pady=3)
    return b


def combo(f, v, width):
    c = ttk.Combobox(f, values=v, state="readonly", width=width)
    c.current(0)
    c.pack(side="left", padx=6, ipady=4)
    return c


def clock(t):
    m, s = divmod(round(t * 1000), 60000)
    return f"{m // 60:02}:{m % 60:02}:{s / 1000:06.3f}"


items = []
index = -1
pos = 0
img = None
token = 0
busy = False
events = queue.Queue()
stop = threading.Event()


def cur():
    return items[index] if 0 <= index < len(items) else None


def redraw(*_):
    global rect, pic
    screen.delete("all")
    w, h = screen.winfo_width(), screen.winfo_height()
    rect = None
    if img is None:
        screen.create_image(w / 2, h / 2 - 22, image=brand)
        screen.create_text(
            w / 2,
            h / 2 + 83,
            text="点击添加视频，或一次选择多个文件" if not cur() else "正在读取画面…",
            fill=muted,
            font=("Microsoft YaHei UI", -14),
        )
        return
    scale = min(w / img.width, h / img.height)
    W, H = max(1, int(img.width * scale)), max(1, int(img.height * scale))
    x, y = (w - W) // 2, (h - H) // 2
    rect = x, y, W, H
    pic = ImageTk.PhotoImage(img.resize((W, H)))
    screen.create_image(x, y, image=pic, anchor="nw")
    i = cur()
    for key, c in [("crop", cyan), ("logo", orange)]:
        if i[key]:
            a, b, u, v = i[key]
            screen.create_rectangle(
                x + a * W / i["w"],
                y + b * H / i["h"],
                x + (a + u) * W / i["w"],
                y + (b + v) * H / i["h"],
                outline=c,
                width=2,
            )


def preview():
    global token
    token += 1
    key = token
    i = cur()
    redraw()
    if not i:
        return
    t = max(0, min(pos, i["t"] - 0.1))

    def work():
        try:
            data = read(
                "ffmpeg",
                "-ss",
                t,
                "-i",
                i["path"],
                "-map",
                "0:V:0",
                "-frames:v",
                1,
                "-vf",
                "scale=1000:600:force_original_aspect_ratio=decrease",
                "-f",
                "image2pipe",
                "-vcodec",
                "mjpeg",
                "-",
            )
            im = Image.open(io.BytesIO(data))
            im.load()
        except Exception:
            im = None
        events.put(("frame", (key, im)))

    threading.Thread(target=work, daemon=True).start()


def line():
    bar.delete("all")
    i = cur()
    if not i:
        return
    w = bar.winfo_width() - 20

    def X(t):
        return 10 + t / i["t"] * w

    bar.create_rectangle(10, 13, w + 10, 27, fill="#35455c", outline="")
    bar.create_rectangle(X(i["start"]), 13, X(i["end"]), 27, fill="#217e84", outline="")
    for t in [i["start"], i["end"]]:
        bar.create_rectangle(X(t) - 3, 8, X(t) + 3, 32, fill=cyan, outline="")
    bar.create_line(X(pos), 2, X(pos), 39, fill=orange, width=3)
    times.config(text=clock(pos) + "  /  " + clock(i["t"]))
    span.config(text="选段  " + clock(i["start"]) + " — " + clock(i["end"]))


def select(n):
    global index, pos, img
    index = n
    img = None
    pos = cur()["start"] if cur() else 0
    ls.delete(0, "end")
    for k, i in enumerate(items):
        ls.insert("end", f" {k + 1:02}   " + Path(i["path"]).name)
    if cur():
        ls.selection_set(n)
        ls.see(n)
    info.config(
        text=f"{cur()['w']} × {cur()['h']}   ·   {len(items)} 条"
        if cur()
        else "暂无素材"
    )
    times.config(text="")
    span.config(text="")
    line()
    preview()


def add():
    if busy:
        return
    paths = filedialog.askopenfilenames(
        filetypes=[
            (
                "视频",
                "*.avi *.mp4 *.mkv *.flv *.mpg *.mpeg *.mov *.webm *.m4v *.ts *.mxf *.wmv *.m2ts *.aiv",
            ),
            ("所有文件", "*"),
        ]
    )
    if not paths:
        return
    lock(True)
    status.config(text="正在读取素材…")

    def work():
        ok = []
        bad = []
        for p in paths:
            try:
                ok.append(probe(p))
            except Exception:
                bad.append(Path(p).name)
        events.put(("add", (ok, bad)))

    threading.Thread(target=work, daemon=True).start()


def move(d):
    if not cur() or busy:
        return
    n = index + d
    if d == 0:
        items.pop(index)
        select(min(index, len(items) - 1))
    elif 0 <= n < len(items):
        items.insert(n, items.pop(index))
        select(n)


def seek(e):
    global pos
    if cur():
        pos = cur()["t"] * max(0, min(1, (e.x - 10) / max(1, bar.winfo_width() - 20)))
        line()


def mark(k):
    if not cur() or busy:
        return
    i = cur()
    if k == "reset":
        i.update(start=0, end=i["t"])
    elif (pos if k == "end" else i["end"]) - (
        pos if k == "start" else i["start"]
    ) < 0.04:
        return messagebox.showinfo("选段", "出点应晚于入点至少 0.04 秒")
    else:
        i[k] = pos
    line()


def down(e):
    global origin
    origin = None
    if not cur():
        add()
        return
    if rect and not busy:
        origin = (e.x, e.y)


def drag(e):
    if origin:
        screen.delete("drag")
        screen.create_rectangle(
            *origin, e.x, e.y, outline="white", dash=(4, 3), tags="drag"
        )


def up(e):
    global origin
    if not origin or not rect:
        return
    x, y, W, H = rect
    i = cur()
    a, b = origin
    origin = None
    screen.delete("drag")
    k = "crop" if box.current() == 0 else "logo"
    m = int(k == "logo")

    def bounds(l, u, z, w, n):
        return [
            max(m, min(n - m, int((t - z) * n / w) // 2 * 2)) for t in sorted([l, u])
        ]

    l, u = bounds(a, e.x, x, W, i["w"])
    t, v = bounds(b, e.y, y, H, i["h"])
    if u - l >= 8 and v - t >= 8:
        i[k] = (l, t, u - l, v - t)
        redraw()


def clear(k):
    if cur() and not busy:
        cur()[k] = None
        redraw()


def folder():
    p = filedialog.askdirectory()
    if p:
        out.set(p)


def lock(on):
    global busy
    busy = on
    go.config(state="disabled" if on else "normal")


def start():
    if not items:
        return add()
    m = mode.get()
    e = fmt.get()
    p = out.get().strip()
    if not p:
        return folder()
    if m == "合并视频" and len(items) < 2:
        return messagebox.showinfo("合并视频", "请至少添加两个视频")
    lock(True)
    stop.clear()
    cancel.config(state="normal")
    status.config(text="正在导出…")
    progress["value"] = 0
    batch = copy.deepcopy(items)

    def work():
        try:
            export(batch, m, e, p, stop, lambda v: events.put(("progress", v)))
            events.put(("done", p))
        except InterruptedError:
            events.put(("cancel", None))
        except Exception as ex:
            events.put(("error", str(ex)))

    threading.Thread(target=work, daemon=True).start()


def poll():
    global img
    while not events.empty():
        k, v = events.get()
        if k == "frame":
            if v[0] == token:
                img = v[1]
                redraw()
                if img is None:
                    screen.delete("all")
                    screen.create_text(
                        screen.winfo_width() / 2,
                        80,
                        text="无法读取此帧，请移动时间线",
                        fill=orange,
                    )
        elif k == "progress":
            progress["value"] = 100 * v
            status.config(text=f"正在导出  {v:.0%}")
        else:
            lock(False)
            cancel.config(state="disabled")
            if k == "add":
                n = len(items)
                items.extend(v[0])
                select(n if v[0] else index)
                status.config(text="就绪")
                if v[1]:
                    messagebox.showwarning("无法读取", "、".join(v[1]))
            elif k == "done":
                status.config(text="导出完成")
                messagebox.showinfo("导出完成", "文件已保存至\n" + v)
            elif k == "cancel":
                status.config(text="已停止，保留已完成文件")
            else:
                status.config(text="导出失败")
                messagebox.showerror("导出失败", v)
    r.after(80, poll)


def close():
    if busy:
        stop.set()
        status.config(text="正在停止，请稍后关闭")
        return
    r.destroy()


r.protocol("WM_DELETE_WINDOW", close)
brand = ImageTk.PhotoImage(Image.open(ROOT / "brand.jpg").resize((164, 164)))
head = frame(r, padx=14, pady=10)
label(head, "AI  STUDIO", cyan, font=("Arial", -21, "bold"))
label(head, "视频转换器", "white", font=("Microsoft YaHei UI", -20, "bold"))
label(head, "  /  郴州广电")
btn(head, "＋  添加视频", add, cyan, "right")
foot = frame(r, "bottom", padx=12, pady=7)
label(
    foot,
    "开发者：郴州市广播电视台AI工作室     © 郴州市广播电视台",
    font=("Microsoft YaHei UI", -12),
)
status = label(foot, "就绪", cyan)
progress = ttk.Progressbar(foot)
progress.pack(side="right", fill="x", expand=True, padx=12)
bottom = frame(r, "bottom", color=panel, padx=10, pady=6)
label(bottom, "任务")
mode = combo(bottom, ["批量转换", "合并视频", "音画分离"], 10)
label(bottom, "格式")
fmt = combo(bottom, formats, 7)
go = btn(bottom, "  开始导出  ", start, orange, "right")
cancel = btn(bottom, "停止", stop.set, side="right")
cancel.config(state="disabled")
dest = frame(r, "bottom", color=panel, padx=10, pady=4)
label(dest, "保存到")
out = tk.StringVar(value=str(Path.home() / "Videos" / "广电转码"))
btn(
    dest,
    "打开目录",
    lambda: os.startfile(out.get()) if Path(out.get()).is_dir() else folder(),
    side="right",
)
btn(dest, "选择目录", folder, side="right")
tk.Entry(
    dest, textvariable=out, bg=bg, fg="white", insertbackground="white", relief="flat"
).pack(fill="x", expand=True, padx=8, ipady=6)
body = frame(r, fill="both", expand=True, padx=15, pady=6)
left = frame(body, "left", "y", color=panel)
top = frame(left, color=panel, pady=9)
label(top, "素材队列", "white")
info = label(top, "暂无素材")
acts = frame(left, "bottom", color=panel)
btn(acts, "上移", lambda: move(-1))
btn(acts, "下移", lambda: move(1))
btn(acts, "移除", lambda: move(0))
scroll = ttk.Scrollbar(left, orient="horizontal")
scroll.pack(side="bottom", fill="x")
ls = tk.Listbox(
    left,
    width=25,
    height=3,
    bg=panel,
    fg="white",
    selectbackground="#22586b",
    highlightthickness=0,
    relief="flat",
    exportselection=False,
    xscrollcommand=scroll.set,
)
ls.pack(fill="both", expand=True)
scroll.config(command=ls.xview)
ls.bind(
    "<<ListboxSelect>>",
    lambda e: select(ls.curselection()[0])
    if ls.curselection() and ls.curselection()[0] != index
    else None,
)
right = frame(body, "left", "both", True, padx=(12, 0))
tools = frame(right)
box = combo(tools, ["框选裁剪", "框选去水印"], 12)
btn(tools, "清除裁剪", lambda: clear("crop"))
btn(tools, "清除水印框", lambda: clear("logo"))
label(tools, "在原画面拖框 · 导出时生效")
controls = frame(right, "bottom")
btn(controls, "设入点", lambda: mark("start"))
btn(controls, "设出点", lambda: mark("end"))
btn(controls, "全片", lambda: mark("reset"))
span = label(controls, "", cyan)
bar = tk.Canvas(right, height=41, bg=bg, highlightthickness=0, cursor="hand2")
bar.pack(side="bottom", fill="x")
bar.bind("<Configure>", lambda e: line())
bar.bind("<Button-1>", seek)
bar.bind("<B1-Motion>", seek)
bar.bind("<ButtonRelease-1>", lambda e: preview())
tm = frame(right, "bottom")
times = label(tm, "", orange)
label(tm, "拖动时间线定位，松开查看画面")
screen = tk.Canvas(
    right, bg="#091c59", height=10, width=10, highlightthickness=0, cursor="crosshair"
)
screen.pack(fill="both", expand=True, pady=5)
origin = None
screen.bind("<Configure>", redraw)
screen.bind("<Button-1>", down)
screen.bind("<B1-Motion>", drag)
screen.bind("<ButtonRelease-1>", up)
poll()
if "--test" in sys.argv:
    items.append(probe(sys.argv[-1]))
    select(0)
    r.after(1800, r.destroy)
r.mainloop()
