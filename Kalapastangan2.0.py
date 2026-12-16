import os
import time
import tkinter as tk
import pygame


AUDIO_FILE = "kalapastangan.wav"     
LYRIC_OFFSET = 0.0           
CHAR_TIME = 0.06            
RISE_HOLD = 0.5             
RISE_SPEED = 125
BOTTOM_SPAWN_OFFSET = 0
GAP = 40
FLIP_MS = 300               

BOX_W, BOX_H = 350, 300
FONT = ("Helvetica", 25, "bold")
BG_COLOR = "#fdfdf5"
FG_COLOR = "#111111"


LYRICS = [
    ([9.95, 11.45, 12.12], 13.56,
    "Mamamatay akong nakangiti"),
    ([14.27, 14.98, 15.74, 16.14, 17.26, 18.03], 18.62,
    "kapag ikaw ang nasa aking tabi"),
    ([18.7, 19.89, 20.97], 22.59,
    "Mabubuhay akong nagsisisi"),
    ([23.16, 23.73, 24.37, 25.03, 25.57, 26.18], 27.49,
    "Kapag isang araw hindi kita mapapangiti"),
    ([27.63, 29.12, 29.48, 29.84, 30.15], 31.46,
    "Kalapastangan ang di ka ibigin"),
    ([32.08, 33.55, 33.92, 34.26, 34.56], 35.98,
    "Kalokohan ang di ka isipin"),
    ([36.5, 36.74, 37.32, 38.04, 38.43, 39.16], 40.44,
    "Kung ang mundo ay biglang gugunawin"),
    ([40.92, 41.71, 42.09, 42.73, 43.24], 45.29,
    "Ikaw ang una kong hahanapin"),
]
# =========================================


def word_times(anchors, end, n_words):
    """Oras ng bawat salita. Kung pareho ang bilang ng salita at anchor, eksakto.
    Kung hindi, ipinapamahagi ang mga salita ayon sa ritmo ng video."""
    n = len(anchors)
    if n_words == n:
        return list(anchors)
    pts = list(anchors) + [end]
    out = []
    for j in range(n_words):
        p = j * n / n_words
        k = int(p)
        frac = p - k
        out.append(pts[k] + frac * (pts[k + 1] - pts[k]))
    return out


def text_at(words, times, elapsed):
    """Text na dapat nakikita sa oras na 'elapsed' (salita-por-salita, may type effect)."""
    shown = []
    for w, t in zip(words, times):
        if elapsed < t:
            break
        n = min(len(w), int((elapsed - t) / CHAR_TIME) + 1)
        shown.append(w[:n])
    return " ".join(shown)


# ihanda ang bawat linya: (oras ng simula, oras ng pagtatapos, mga salita, oras ng bawat salita)
LINES = []
for i, (anchors, end, text) in enumerate(LYRICS, 1):
    words = text.split()
    times = word_times(anchors, end, len(words))
    if len(words) != len(anchors) and not text.startswith("(i-paste"):
        print(f"Linya {i}: {len(words)} salita sa text pero {len(anchors)} sa timing "
              f"- ipapamahagi ayon sa ritmo.")
    LINES.append((times[0] if times else anchors[0], end, words, times))


class LyricCard:
    def __init__(self, parent, line, x, y):
        self.x = x
        self.y = float(y)
        self.start_t, self.end_t, self.words, self.times = line
        self.shown = None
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
        s = text_at(self.words, self.times, elapsed)
        if s != self.shown:
            self.shown = s
            try:
                self.label.config(text=s)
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
        # hindi aangat hangga't hindi pa tapos ang linya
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
        self.next_idx = 0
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

        while self.next_idx < len(LINES) and LINES[self.next_idx][0] <= elapsed:
            line = LINES[self.next_idx]
            x = self.random_safe_x()
            base_y = self.screen_h - BOX_H - BOTTOM_SPAWN_OFFSET
            if self.boxes:
                y = min(self.boxes[-1].y + BOX_H + GAP, base_y)
            else:
                y = base_y
            self.boxes.append(LyricCard(self.root, line, x, y))
            self.next_idx += 1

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

        if self.next_idx < len(LINES) or self.boxes:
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
        input("Ilagay ang song2.wav sa parehong folder ng script. Enter para lumabas...")
        raise SystemExit

    pygame.mixer.pre_init(44100, -16, 2, 512)   # maliit na buffer = mas mababang delay
    pygame.mixer.init()
    pygame.mixer.music.load(audio_path)

    root = tk.Tk()
    app = LyricFloatApp(root)
    root.mainloop()