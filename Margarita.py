import os
import time
import tkinter as tk
import pygame


AUDIO_FILE = "Margarita.wav"     
LYRIC_OFFSET = 0.0          
RISE_HOLD = 0.4              
RISE_SPEED = 125
BOTTOM_SPAWN_OFFSET = 0
GAP = 40
FLIP_MS = 300                

BOX_W, BOX_H = 350, 300
FONT = ("Helvetica", 25, "bold")
BG_COLOR = "#fdfdf5"
FG_COLOR = "#111111"



LYRICS = [
   
    (0.75, 4.4, "sa'kin lang to babagsak di pe-pwede sa inyo",
    [(0.75, 0.06), (1.0, 0.12), (1.2, 0.18), (1.4, 0.24), (1.6, 0.3), (1.8, 0.3), (2.0, 0.37), (2.2, 0.43), (2.4, 0.46), (2.6, 0.51), (2.8, 0.54), (3.0, 0.54), (3.2, 0.59), (3.4, 0.68), (3.6, 0.68), (3.8, 0.83), (4.0, 0.86), (4.2, 0.89), (4.4, 1.0)]),

    (5.1, 9.3, "tawagin mo 'kong balagbag, tito mo at señor",
    [(5.1, 0.1), (5.3, 0.15), (5.5, 0.18), (5.9, 0.18), (6.1, 0.26), (6.3, 0.26), (6.5, 0.39), (6.7, 0.46), (6.9, 0.46), (7.1, 0.54), (7.3, 0.64), (7.7, 0.64), (7.9, 0.73), (8.3, 0.81), (8.5, 0.81), (8.7, 0.85), (8.9, 0.87), (9.1, 0.98), (9.3, 1.0)]),

    (10.1, 14.4, 'kung sa amin babangga, wag ka na mangtatangka',
    [(10.1, 0.08), (10.2, 0.12), (10.4, 0.14), (10.6, 0.26), (11.0, 0.26), (11.2, 0.35), (11.4, 0.35), (11.6, 0.42), (11.8, 0.45), (12.2, 0.48), (12.4, 0.48), (12.6, 0.58), (12.8, 0.61), (13.0, 0.64), (13.2, 0.7), (13.4, 0.82), (13.6, 0.86), (13.8, 0.93), (14.0, 0.96), (14.2, 0.96), (14.4, 1.0)]),
  
    (15.1, 19.6, 'kung tetesting ka kay margarita etong sayo makinig ka',
    [(15.1, 0.05), (15.2, 0.09), (15.4, 0.12), (15.6, 0.16), (15.8, 0.19), (16.0, 0.27), (16.2, 0.3), (16.4, 0.33), (16.6, 0.41), (16.8, 0.57), (17.0, 0.59), (17.2, 0.61), (17.8, 0.61), (18.0, 0.69), (18.2, 0.74), (18.4, 0.74), (18.6, 0.82), (18.8, 0.84), (19.4, 0.84), (19.6, 1.0)]),
   
    (20.5, 24.0, "t#ngina mo, t#ngina ka t#ngina n'yong lahat",
    [(20.5, 1.0)]),
]
# =========================================



def visible_chars(text, elapsed, keys):
    """Ilang letra ang dapat nakikita sa oras na 'elapsed' (sumusunod sa audio clock)."""
    if elapsed < keys[0][0]:
        return 0
    frac = keys[-1][1]
    for (t0, f0), (t1, f1) in zip(keys, keys[1:]):
        if elapsed < t1:
            frac = f0 + (f1 - f0) * (elapsed - t0) / (t1 - t0)
            break
    return max(1, min(len(text), int(frac * len(text) + 0.999)))


class LyricCard:
    def __init__(self, parent, text, x, y, start, end, keys):
        self.x = x
        self.y = float(y)
        self.full_text = text
        self.start_t = start
        self.end_t = end
        self.keys = keys
        self.shown = -1
        self.flip_state = False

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
        n = visible_chars(self.full_text, elapsed, self.keys)
        if n != self.shown:
            self.shown = n
            try:
                self.label.config(text=self.full_text[:n])
            except tk.TclError:
                pass

    def flip(self):
        try:
            if self.flip_state:
                self.win.config(bg="white")
                self.label.config(bg="white", fg="black")
            else:
                self.win.config(bg="black")
                self.label.config(bg="black", fg="white")
            self.flip_state = not self.flip_state
        except tk.TclError:
            pass

    def rise(self, dy, elapsed):
        # hindi aangat hangga't hindi pa tapos ang lyrics
        if elapsed < self.end_t + RISE_HOLD:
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
        self.next_lyric_idx = 0
        self.boxes = []
        self.current_side = "left"
        self.finished = False
        self.start()

    def random_safe_x(self):
        center_x = self.screen_w // 2
        spacing = BOX_W + 60
        left_x = center_x - spacing
        right_x = center_x + 60
        if self.current_side == "left":
            self.current_side = "right"
            return left_x
        else:
            self.current_side = "left"
            return right_x

    def song_time(self):
        # oras mula sa mismong audio, kaya hindi nahuhuli kahit may delay ang pag-play
        pos = pygame.mixer.music.get_pos()
        if pos < 0:
            return time.perf_counter() - self.wall_start
        return pos / 1000.0

    def start(self):
        self.root.withdraw()
        pygame.mixer.music.play()
        self.wall_start = time.perf_counter()
        self.last_frame = self.wall_start
        self.tick()
        self.flip_all()

    def flip_all(self):
        if self.finished:
            return
        for box in self.boxes:
            box.flip()
        self.root.after(FLIP_MS, self.flip_all)

    def tick(self):
        now = time.perf_counter()
        dt = now - self.last_frame
        self.last_frame = now
        elapsed = self.song_time() - LYRIC_OFFSET

        while (self.next_lyric_idx < len(LYRICS) and
               LYRICS[self.next_lyric_idx][0] <= elapsed):
            idx = self.next_lyric_idx
            t, end, text, keys = LYRICS[idx]
            x = self.random_safe_x()
            base_y = self.screen_h - BOX_H - BOTTOM_SPAWN_OFFSET
            if self.boxes:
                y = min(self.boxes[-1].y + BOX_H + GAP, base_y)
            else:
                y = base_y
            self.boxes.append(LyricCard(self.root, text, x, y, t, end, keys))
            self.next_lyric_idx += 1

        dy = RISE_SPEED * dt
        for box in self.boxes:
            box.update_text(elapsed)
            box.rise(dy, elapsed)

        still_visible = []
        for box in self.boxes:
            if box.is_offscreen():
                try:
                    box.win.destroy()
                except tk.TclError:
                    pass
            else:
                still_visible.append(box)
        self.boxes = still_visible

        if self.next_lyric_idx < len(LYRICS) or self.boxes:
            self.root.after(10, self.tick)
        else:
            self.finished = True
            pygame.mixer.music.stop()
            self.root.destroy()


if __name__ == "__main__":
    base = os.path.dirname(os.path.abspath(__file__))
    audio_path = os.path.join(base, AUDIO_FILE)
    if not os.path.exists(audio_path):
        print("Hindi makita ang audio:", audio_path)
        input("Ilagay ang weng.wav sa parehong folder ng script. Enter para lumabas...")
        raise SystemExit

    pygame.mixer.pre_init(44100, -16, 2, 512)   # maliit na buffer = mas mababang delay
    pygame.mixer.init()
    pygame.mixer.music.load(audio_path)

    root = tk.Tk()
    app = LyricFloatApp(root)
    root.mainloop()