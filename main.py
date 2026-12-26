import ctypes
import random
import sys
import time
import tkinter as tk

TESTS = [
    ("Битые пиксели", 8),
    ("Градиенты", 2),
    ("Уровни чёрного и белого", 2),
    ("Гамма", 1),
    ("Равномерность и засветы", 5),
    ("Геометрия", 1),
    ("Чёткость", 2),
    ("Отклик и шлейфы", 3),
    ("Лечение зависших пикселей", 1),
]
COLORS = ["#000000", "#ffffff", "#ff0000", "#00ff00", "#0000ff", "#00ffff", "#ff00ff", "#ffff00"]


def gray(v):
    return f"#{v:02x}{v:02x}{v:02x}"


class Test:
    def __init__(self, root, index):
        self.index = index
        self.page = 0
        self.hint = True
        self.speed = 960
        self.job = None
        self.images = []
        self.movers = []
        self.flasher = None
        self.start = time.perf_counter()
        self.win = tk.Toplevel(root)
        self.win.geometry(f"+{root.winfo_x()}+{root.winfo_y()}")
        self.win.update_idletasks()
        self.win.attributes("-fullscreen", True)
        self.c = tk.Canvas(self.win, highlightthickness=0)
        self.c.pack(fill="both", expand=True)
        self.win.bind("<Key>", self.key)
        self.c.bind("<Button-1>", self.click)
        self.c.bind("<B1-Motion>", self.drag)
        self.c.bind("<Button-3>", lambda e: self.turn(-1))
        self.c.bind("<Configure>", lambda e: self.draw())
        self.win.focus_force()

    def key(self, e):
        if e.keysym == "Escape":
            self.stop()
            self.win.destroy()
        elif e.keysym in ("Right", "space"):
            self.turn(1)
        elif e.keysym == "Left":
            self.turn(-1)
        elif e.keysym in ("Up", "Down"):
            step = 240 if e.keysym == "Up" else -240
            self.speed = min(max(self.speed + step, 240), 3840)
            self.draw()
        elif e.keycode == 72:
            self.hint = not self.hint
            self.draw()

    def click(self, e):
        if self.flasher:
            self.drag(e)
        else:
            self.turn(1)

    def drag(self, e):
        if self.flasher:
            self.c.coords(self.flasher, e.x - 100, e.y - 100, e.x + 100, e.y + 100)

    def turn(self, delta):
        self.page = (self.page + delta) % TESTS[self.index][1]
        self.draw()

    def stop(self):
        if self.job:
            self.win.after_cancel(self.job)
            self.job = None

    def box(self, x0, y0, x1, y1, color):
        return self.c.create_rectangle(x0, y0, x1, y1, fill=color, width=0)

    def text(self, x, y, value, color, size=12):
        return self.c.create_text(x, y, text=value, fill=color, font=("Segoe UI", size), justify="center")

    def pattern(self, data, x, y, side):
        image = tk.PhotoImage(master=self.c, width=side, height=side)
        image.put(data, to=(0, 0, side, side))
        self.c.create_image(x, y, image=image, anchor="nw")
        self.images.append(image)

    def draw(self):
        self.stop()
        c = self.c
        w, h = c.winfo_width(), c.winfo_height()
        if w < 100 or h < 100:
            return
        c.delete("all")
        c.configure(bg="#000000")
        self.images = []
        self.movers = []
        self.flasher = None
        n, p = self.index, self.page
        note = ""
        if n == 0:
            c.configure(bg=COLORS[p])
            note = "Ищите точки другого цвета"
        elif n == 1:
            steps = 256 if p == 0 else 32
            for row, mask in enumerate(((1, 1, 1), (1, 0, 0), (0, 1, 0), (0, 0, 1))):
                for i in range(steps):
                    v = i * 255 // (steps - 1)
                    color = "#" + "".join(f"{v * k:02x}" for k in mask)
                    self.box(i * w // steps, row * h // 4, (i + 1) * w // steps, (row + 1) * h // 4, color)
            note = "Переходы должны быть ровными, без лишних оттенков"
        elif n == 2:
            c.configure(bg=gray(0 if p == 0 else 255))
            side = min(w // 9, h // 5)
            for i in range(16):
                v = (i + 1) * 2 if p == 0 else 253 - i * 2
                x = w // 2 + (i % 8 - 4) * side
                y = h // 2 + (i // 8 - 1) * side
                self.box(x + 6, y + 6, x + side - 6, y + side - 6, gray(v))
                self.text(x + side // 2, y + side, str(v), gray(110), 10)
            note = "В идеале различимы почти все квадраты"
        elif n == 3:
            side = min(w // 5, h // 3)
            y = h // 2 - side // 2
            for i, gamma in enumerate((1.8, 2.0, 2.2, 2.4)):
                x = w // 2 + (i - 2) * (side + 20) + 10
                self.pattern("{#000000} {#ffffff}", x, y, side)
                q = side // 4
                self.box(x + q, y + q, x + side - q, y + side - q, gray(round(255 * 0.5 ** (1 / gamma))))
                self.text(x + side // 2, y + side + 24, f"Гамма {gamma}", "#ffffff", 16)
            note = "Прищурьтесь: квадрат, слившийся с фоном, показывает гамму"
        elif n == 4:
            v = (0, 64, 128, 192, 255)[p]
            c.configure(bg=gray(v))
            note = "Ищите пятна и засветы по краям"
        elif n == 5:
            step = h // 12
            for x in range(w // 2 % step, w, step):
                c.create_line(x, 0, x, h, fill="#666666")
            for y in range(h // 2 % step, h, step):
                c.create_line(0, y, w, y, fill="#666666")
            r = h // 2 - 2
            c.create_oval(w // 2 - r, h // 2 - r, w // 2 + r, h // 2 + r, outline="#ffffff", width=2)
            c.create_rectangle(0, 0, w - 1, h - 1, outline="#ff0000")
            note = "Круг должен быть круглым, красная рамка видна со всех сторон"
        elif n == 6:
            fg, bg = ("#000000", "#ffffff") if p == 0 else ("#ffffff", "#000000")
            c.configure(bg=bg)
            for i, size in enumerate((7, 8, 9, 10, 12, 16, 22)):
                self.text(w // 2, h // 12 + i * h // 16, f"{size} пт: Проверка чёткости текста 0123456789", fg, size)
            side = min(w // 5, h // 4)
            data = ("{#000000 #ffffff}", "{#000000} {#ffffff}", "{#000000 #ffffff} {#ffffff #000000}")
            for i, item in enumerate(data):
                self.pattern(item, w // 2 + (i * 2 - 3) * side // 2 + (i - 1) * 20, h * 3 // 5, side)
            note = "Линии и шахматка должны быть без ряби и размытия"
        elif n == 7:
            c.configure(bg=gray((0, 128, 255)[p]))
            side = h // 9
            for i, color in enumerate(("#ffffff", "#ff0000", "#00ff00", "#000000")):
                y = (i * 2 + 1) * side
                self.movers.append((self.box(0, y, side, y + side, color), y, side))
            note = f"Смотрите на шлейфы. Скорость {self.speed} пикс/с (стрелки вверх и вниз)"
        else:
            self.flasher = self.box(w // 2 - 100, h // 2 - 100, w // 2 + 100, h // 2 + 100, "#ff0000")
            note = "Мигание! Перетащите квадрат на зависший пиксель на 10–20 минут"
        if self.hint:
            item = self.text(w // 2, h - 40, note + "\nКлик или →: дальше. ←: назад. H: подсказка. Esc: выход", "#ffffff")
            back = self.box(*c.bbox(item), "#202020")
            c.tag_raise(item, back)
        if self.movers or self.flasher:
            self.animate()

    def animate(self):
        if self.flasher:
            self.c.itemconfigure(self.flasher, fill=random.choice(COLORS[1:5]))
        else:
            passed = time.perf_counter() - self.start
            for item, y, side in self.movers:
                x = passed * self.speed % (self.c.winfo_width() + side) - side
                self.c.coords(item, x, y, x + side, y + side)
        self.job = self.win.after(16 if self.flasher else 4, self.animate)


def main():
    windows = sys.platform == "win32"
    if windows:
        ctypes.windll.user32.SetProcessDPIAware()
        ctypes.windll.winmm.timeBeginPeriod(1)
    root = tk.Tk()
    root.title("Диагностика экрана")
    root.resizable(False, False)
    info = f"Основной монитор: {root.winfo_screenwidth()} × {root.winfo_screenheight()}"
    if windows:
        dc = ctypes.windll.user32.GetDC(0)
        info += f", {ctypes.windll.gdi32.GetDeviceCaps(dc, 116)} Гц"
        ctypes.windll.user32.ReleaseDC(0, dc)
    tk.Label(root, text=info, font=("Segoe UI", 11)).pack(padx=20, pady=10)
    for index, (name, _) in enumerate(TESTS):
        tk.Button(root, text=name, width=32, command=lambda i=index: Test(root, i)).pack(padx=20, pady=2)
    tk.Label(root, text="Для второго монитора перетащите окно на него").pack(padx=20, pady=10)
    root.mainloop()


if __name__ == "__main__":
    main()