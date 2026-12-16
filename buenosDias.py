import os
import time
import tkinter as tk
import pygame


AUDIO_FILE = "buenos.wav"     
LYRIC_OFFSET = 0.0           
SUNG_FRACTION = 0.85        
RISE_HOLD = 0.5              
RISE_SPEED = 125
BOTTOM_SPAWN_OFFSET = 0
GAP = 40
FLIP_MS = 150                

BOX_W, BOX_H = 350, 300
FONT = ("Helvetica", 25, "bold")
BG_COLOR = "#fdfdf5"
FG_COLOR = "#111111"


LYRICS = [
    (1.30,  "Buenos dias mi amor, por favor"),
    (4.78,  "Soy el unico senor, tomador"),
    (8.53,  "'Di p-pwede kung kanino lang, basta"),
    (12.28, "'Di porke me regla, 'di p-pwede kasta"),
    (16.03, "Buenos dias mi amor, por favor"),
    (19.78, "Soy el unico senor, tomador"),
    (23.53, "'Di p-pwede kung kanino lang, basta"),
    (27.28, "'Di porke me regla, 'di p-pwede kasta"),
   
]
# =========================================


def visible_chars(text, elapsed, start, sung_dur):
    """Ilang letra ang dapat nakikita sa oras na 'elapsed' (sumusunod sa audio clock)."""
    if elapsed < start:
        return 0
    if sung_dur <= 0:
        return len(text)
    progress = min(1.0, (elapsed - start) / sung_dur)
    return max(1, int(progress * len(text) + 0.999))


class LyricCard:
    def __init__(self, parent, text, x, y, start, sung_dur):
        self.x = x
        self.y = float(y)
        self.full_text = text
        self.start_t = start
        self.sung_dur = sung_dur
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
        n = visible_chars(self.full_text, elapsed, self.start_t, self.sung_dur)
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
        if elapsed < self.start_t + self.sung_dur + RISE_HOLD:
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

    def sung_duration(self, idx):
        t = LYRICS[idx][0]
        gap = (LYRICS[idx + 1][0] - t) if idx + 1 < len(LYRICS) else 3.0
        return gap * SUNG_FRACTION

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
            t, text = LYRICS[idx]
            x = self.random_safe_x()
            base_y = self.screen_h - BOX_H - BOTTOM_SPAWN_OFFSET
            if self.boxes:
                y = min(self.boxes[-1].y + BOX_H + GAP, base_y)
            else:
                y = base_y
            self.boxes.append(LyricCard(self.root, text, x, y, t, self.sung_duration(idx)))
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
    if not LYRICS:
        print("Walang laman ang LYRICS. I-paste ang 8 linya mo sa bahaging may 'DITO ANG PASTE'.")
        input("Enter para lumabas...")
        raise SystemExit

    base = os.path.dirname(os.path.abspath(__file__))
    audio_path = os.path.join(base, AUDIO_FILE)
    if not os.path.exists(audio_path):
        print("Hindi makita ang audio:", audio_path)
        input("Ilagay ang sound.wav sa parehong folder ng script. Enter para lumabas...")
        raise SystemExit

    pygame.mixer.pre_init(44100, -16, 2, 512)   # maliit na buffer = mas mababang delay
    pygame.mixer.init()
    pygame.mixer.music.load(audio_path)

    root = tk.Tk()
    app = LyricFloatApp(root)
    root.mainloop()
