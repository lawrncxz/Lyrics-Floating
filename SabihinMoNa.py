import os
import time
import tkinter as tk
import pygame


AUDIO_FILE = "sabihin.wav"  
AUDIO_OFFSET = 0.0           
RISE_DELAY = 2.5             
RISE_SPEED = 90             
CHAR_TIME = 0.06             


LYRICS = [
    [(0.10, "Sana'y"), (0.85, "maniwala"), (2.70, "ka")],
    [(5.80, "Sabihin"), (6.50, "mo"), (6.75, "na")],
    [(8.65, "Kung"), (8.90, "anong"), (9.35, "gusto"), (9.95, "mo")],
    [(12.35, "Kahit"), (12.60, "ano'y"), (13.25, "gagawin"),
     (14.85, "para"), (15.65, "lang"), (17.00, "sa'yo")],
    [(18.70, "Sabihin"), (19.50, "mo"), (20.00, "na")],
    [(22.20, "Kung"), (22.45, "papa'no"), (23.75, "mo"),
     (27.05, "mapapatawad", 2.5)],
]

BOX_W, BOX_H = 359, 300
FONT = ("Helvetica", 25, "bold")
BG_COLOR = "#fdfdf5"
FG_COLOR = "#111111"
BOTTOM_SPAWN_OFFSET = 150
STACK_SPACING = 20


def text_at(words, elapsed):
    """Ibalik ang text na dapat nakikita sa oras na 'elapsed' (salita-por-salita, may type effect)."""
    shown = []
    for item in words:
        t, word = item[0], item[1]
        dur = item[2] if len(item) > 2 else CHAR_TIME * len(word)
        if elapsed < t:
            break
        frac = min(1.0, (elapsed - t) / dur) if dur > 0 else 1.0
        n = max(1, min(len(word), int(frac * len(word) + 0.999)))
        shown.append(word[:n])
    return " ".join(shown)


class LyricCard:
    def __init__(self, parent, words, x, y):
        self.x = x
        self.y = float(y)
        self.words = words
        self.born = time.perf_counter()

        self.win = tk.Toplevel(parent)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.configure(bg=BG_COLOR)
        self.win.geometry(f"{BOX_W}x{BOX_H}+{int(x)}+{int(y)}")
        self.win.resizable(False, False)

        self.label = tk.Label(
            self.win,
            text="",
            font=FONT,
            bg=BG_COLOR,
            fg=FG_COLOR,
            wraplength=BOX_W - 25,
            justify="center",
        )
        self.label.pack(expand=True, fill="both", padx=15, pady=15)

    def update_text(self, elapsed):
        try:
            self.label.config(text=text_at(self.words, elapsed))
        except tk.TclError:
            pass

    def rise(self, dy):
        if time.perf_counter() - self.born < RISE_DELAY:
            return
        self.y -= dy
        try:
            self.win.geometry(f"{BOX_W}x{BOX_H}+{int(self.x)}+{int(self.y)}")
        except tk.TclError:
            pass

    def is_offscreen(self):
        return self.y + BOX_H < -50


class LyricFloatApp:
    def __init__(self, root):
        self.root = root
        self.screen_w = root.winfo_screenwidth()
        self.screen_h = root.winfo_screenheight()
        self.next_idx = 0
        self.boxes = []
        self.current_side = "left"
        self.started = False
        self.show_start_window()

    # ---------- Start window ----------
    def show_start_window(self):
        self.root.title("Lyrics")
        self.root.geometry("320x160")
        self.root.attributes("-topmost", True)
        tk.Label(
            self.root,
            text="Tap the ENTER\nto release song\n(Sabihin Mo na ft.Yeng Constantino)",
            font=("Helvetica", 14),
            justify="center",
        ).pack(expand=True, fill="both", padx=10, pady=10)
        self.root.bind("<Return>", self.on_enter)
        self.root.bind("<KP_Enter>", self.on_enter)
        self.root.bind("<Escape>", lambda e: self.quit())
        self.root.focus_force()

    def quit(self):
        pygame.mixer.music.stop()
        self.root.destroy()

    def on_enter(self, event=None):
        if self.started:
            return
        self.started = True
        self.root.unbind("<Return>")
        self.root.unbind("<KP_Enter>")
        self.root.withdraw()
        pygame.mixer.music.play()           # sabay ang kanta at lyrics
        self.start_time = time.perf_counter()
        self.last_frame = self.start_time
        self.tick()

    # ---------- Animation ----------
    def next_x(self):
        center_x = self.screen_w // 2
        left_x = center_x - (BOX_W + 60)
        right_x = center_x + 60
        if self.current_side == "left":
            self.current_side = "right"
            return left_x
        self.current_side = "left"
        return right_x

    def spawn_y(self, x):
        base_y = self.screen_h - BOX_H - BOTTOM_SPAWN_OFFSET
        same_side = [b.y for b in self.boxes if b.x == x]
        if not same_side:
            return base_y
        return max(base_y, max(same_side) + BOX_H + STACK_SPACING)

    def tick(self):
        now = time.perf_counter()
        elapsed = now - self.start_time - AUDIO_OFFSET
        dt = now - self.last_frame
        self.last_frame = now

        # maglabas ng bagong card kapag dumating na ang unang salita ng linya
        while self.next_idx < len(LYRICS) and LYRICS[self.next_idx][0][0] <= elapsed:
            words = LYRICS[self.next_idx]
            x = self.next_x()
            y = self.spawn_y(x)
            self.boxes.append(LyricCard(self.root, words, x, y))
            self.next_idx += 1

        dy = RISE_SPEED * dt
        for box in self.boxes:
            box.update_text(elapsed)
            box.rise(dy)

        alive = []
        for box in self.boxes:
            if box.is_offscreen():
                try:
                    box.win.destroy()
                except tk.TclError:
                    pass
            else:
                alive.append(box)
        self.boxes = alive

        if self.next_idx < len(LYRICS) or self.boxes:
            self.root.after(16, self.tick)
        else:
            self.quit()


if __name__ == "__main__":
    base = os.path.dirname(os.path.abspath(__file__))
    audio_path = os.path.join(base, AUDIO_FILE)
    if not os.path.exists(audio_path):
        print("Hindi makita ang audio:", audio_path)
        input("Ilagay ang sabihin.wav sa parehong folder ng script. Enter para lumabas...")
        raise SystemExit

    pygame.mixer.init()
    pygame.mixer.music.load(audio_path)

    root = tk.Tk()
    app = LyricFloatApp(root)
    root.mainloop()
