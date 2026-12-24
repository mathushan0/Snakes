#!/usr/bin/env python3
"""snakes — a small, simple snake game.

arrows or wasd to steer, space to start / restart, p to pause.
"""

import random
import tkinter as tk
from tkinter import font as tkfont

COLS, ROWS = 20, 20
CELL = 28
HEADER = 88

BG = "#000000"
LINE = "#1a1a1a"
TEXT = "#ffffff"
DIM = "#6b7280"
ACCENT = "#ff4612"
SNAKE = "#d4d4d4"
SNAKE_HEAD = "#ffffff"

DIRS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
OPPOSITE = {"up": "down", "down": "up", "left": "right", "right": "left"}
KEYS = {
    "up": "up", "w": "up",
    "down": "down", "s": "down",
    "left": "left", "a": "left",
    "right": "right", "d": "right",
}

BASE_DELAY = 130  # ms per step at score 0
MIN_DELAY = 70
SPEEDUP = 4       # ms faster per food


class Game:
    """the rules only — no window, no tkinter, so it can be tested on its own."""

    def __init__(self, cols=COLS, rows=ROWS, rng=None):
        self.cols = cols
        self.rows = rows
        self.rng = rng or random.Random()
        self.reset()

    def reset(self):
        cx, cy = self.cols // 2, self.rows // 2
        self.snake = [(cx, cy), (cx - 1, cy), (cx - 2, cy)]
        self.direction = "right"
        self.pending = []   # queued turns, applied one per step (max two)
        self.score = 0
        self.dead = False
        self.won = False
        self.food = self._new_food()

    def _new_food(self):
        body = set(self.snake)
        free = [(x, y) for y in range(self.rows) for x in range(self.cols)
                if (x, y) not in body]
        return self.rng.choice(free) if free else None

    @property
    def delay(self):
        return max(MIN_DELAY, BASE_DELAY - self.score * SPEEDUP)

    def turn(self, direction):
        ref = self.pending[-1] if self.pending else self.direction
        if direction != ref and direction != OPPOSITE[ref] and len(self.pending) < 2:
            self.pending.append(direction)

    def step(self):
        if self.dead:
            return
        if self.pending:
            self.direction = self.pending.pop(0)
        dx, dy = DIRS[self.direction]
        hx, hy = self.snake[0]
        nx, ny = hx + dx, hy + dy
        if not (0 <= nx < self.cols and 0 <= ny < self.rows):
            self.dead = True
            return
        grow = (nx, ny) == self.food
        body = self.snake if grow else self.snake[:-1]  # the tail moves away this step
        if (nx, ny) in body:
            self.dead = True
            return
        self.snake.insert(0, (nx, ny))
        if grow:
            self.score += 1
            self.food = self._new_food()
            if self.food is None:
                self.dead = True
                self.won = True
        else:
            self.snake.pop()


class App:
    def __init__(self, root):
        self.root = root
        self.game = Game()
        self.state = "ready"  # ready | playing | paused | over
        self.best = 0
        self.after_id = None

        root.title("snakes")
        root.configure(bg=BG)
        root.resizable(False, False)

        self.w = COLS * CELL
        self.h = HEADER + ROWS * CELL
        self.canvas = tk.Canvas(root, width=self.w, height=self.h, bg=BG,
                                highlightthickness=0, bd=0)
        self.canvas.pack()

        self.f_title = tkfont.Font(family="Helvetica Neue", size=-68)
        self.f_body = tkfont.Font(family="Helvetica Neue", size=-24)
        self.f_small = tkfont.Font(family="Helvetica Neue", size=-20)

        root.bind_all("<Key>", self.on_key)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.center()
        root.focus_force()
        self.draw()

    def center(self):
        self.root.update_idletasks()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = max(0, (sw - self.w) // 2)
        y = max(0, (sh - self.h) // 3)
        self.root.geometry(f"{self.w}x{self.h}+{x}+{y}")

    # ---- input -------------------------------------------------------------

    def on_key(self, event):
        key = event.keysym.lower()
        if key in KEYS:
            direction = KEYS[key]
            if self.state == "ready":
                self.start(direction)
            elif self.state == "playing":
                self.game.turn(direction)
        elif key == "space":
            if self.state in ("ready", "over"):
                self.start()
            elif self.state == "playing":
                self.pause()
            elif self.state == "paused":
                self.resume()
        elif key == "p":
            if self.state == "playing":
                self.pause()
            elif self.state == "paused":
                self.resume()
        elif key == "r":
            self.start()
        elif key == "escape":
            self.close()

    # ---- flow --------------------------------------------------------------

    def start(self, direction=None):
        self.cancel()
        self.game.reset()
        if direction:
            self.game.turn(direction)
        self.state = "playing"
        self.draw()
        self.schedule()

    def pause(self):
        if self.state == "playing":
            self.cancel()
            self.state = "paused"
            self.draw()

    def resume(self):
        if self.state == "paused":
            self.state = "playing"
            self.draw()
            self.schedule()

    def schedule(self):
        self.after_id = self.root.after(self.game.delay, self.tick)

    def cancel(self):
        if self.after_id is not None:
            self.root.after_cancel(self.after_id)
            self.after_id = None

    def tick(self):
        self.after_id = None
        self.game.step()
        if self.game.dead:
            self.state = "over"
            self.best = max(self.best, self.game.score)
        self.draw()
        if self.state == "playing":
            self.schedule()

    def close(self):
        self.cancel()
        self.root.destroy()

    # ---- drawing -----------------------------------------------------------

    def box(self, x, y, inset):
        return (x * CELL + inset, HEADER + y * CELL + inset,
                (x + 1) * CELL - inset, HEADER + (y + 1) * CELL - inset)

    def draw(self):
        c = self.canvas
        c.delete("all")

        c.create_text(24, 44, text="snakes", anchor="w", fill=TEXT, font=self.f_body)
        c.create_text(self.w - 24, 44, anchor="e", fill=DIM, font=self.f_small,
                      text=f"score {self.game.score}   best {self.best}")
        c.create_line(0, HEADER, self.w, HEADER, fill=LINE)

        for i in range(1, COLS):
            c.create_line(i * CELL, HEADER, i * CELL, self.h, fill=LINE)
        for j in range(1, ROWS):
            c.create_line(0, HEADER + j * CELL, self.w, HEADER + j * CELL, fill=LINE)

        if self.game.food is not None:
            fx, fy = self.game.food
            c.create_oval(*self.box(fx, fy, 6), fill=ACCENT, outline="")

        for i, (x, y) in enumerate(self.game.snake):
            c.create_rectangle(*self.box(x, y, 3), outline="",
                               fill=SNAKE_HEAD if i == 0 else SNAKE)

        if self.state == "ready":
            self.panel("snakes", "arrow keys or wasd to steer", "press space to start")
        elif self.state == "paused":
            self.panel("paused", "press p or space to resume")
        elif self.state == "over":
            title = "you win" if self.game.won else "game over"
            self.panel(title, f"score {self.game.score}   best {self.best}",
                       "press space to play again")

    def panel(self, *lines):
        c = self.canvas
        styles = []
        for i, line in enumerate(lines):
            if i == 0:
                styles.append((line, self.f_title, TEXT, 84))
            elif i == len(lines) - 1:
                styles.append((line, self.f_body, TEXT, 44))
            else:
                styles.append((line, self.f_body, DIM, 40))
        ph = sum(s[3] for s in styles) + 56
        pw = 460
        x0 = (self.w - pw) // 2
        y0 = HEADER + (ROWS * CELL - ph) // 2
        c.create_rectangle(x0, y0, x0 + pw, y0 + ph, fill=BG, outline=LINE)
        y = y0 + 28
        for text, font, fill, height in styles:
            c.create_text(self.w // 2, y + height // 2, text=text, fill=fill, font=font)
            y += height


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
