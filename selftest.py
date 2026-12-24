#!/usr/bin/env python3
"""checks for snakes: rules with no window, then the real window driven by key events.

run: python3 selftest.py          (rules only)
     python3 selftest.py --gui    (rules + window)
"""

import random
import sys
import unittest

from snake import COLS, ROWS, BASE_DELAY, MIN_DELAY, Game


class Rules(unittest.TestCase):
    def game(self, seed=1):
        return Game(rng=random.Random(seed))

    def test_start_state(self):
        g = self.game()
        cx, cy = COLS // 2, ROWS // 2
        self.assertEqual(g.snake, [(cx, cy), (cx - 1, cy), (cx - 2, cy)])
        self.assertEqual(g.direction, "right")
        self.assertEqual(g.score, 0)
        self.assertNotIn(g.food, g.snake)
        self.assertFalse(g.dead)

    def test_step_moves_head_right(self):
        g = self.game()
        head = g.snake[0]
        g.food = (0, 0)
        g.step()
        self.assertEqual(g.snake[0], (head[0] + 1, head[1]))
        self.assertEqual(len(g.snake), 3)

    def test_cannot_reverse_into_itself(self):
        g = self.game()
        g.turn("left")
        g.step()
        self.assertEqual(g.direction, "right")

    def test_turn_up_then_left_is_refused(self):
        g = self.game()
        g.food = (0, 0)
        g.turn("up")
        g.turn("left")  # opposite of the queued "up"
        g.step()
        self.assertEqual(g.direction, "up")

    def test_eating_grows_and_scores(self):
        g = self.game()
        hx, hy = g.snake[0]
        g.food = (hx + 1, hy)
        g.step()
        self.assertEqual(g.score, 1)
        self.assertEqual(len(g.snake), 4)
        self.assertEqual(g.snake[0], (hx + 1, hy))
        self.assertNotIn(g.food, g.snake)

    def test_wall_kills(self):
        g = self.game()
        g.food = (0, 0)
        for _ in range(COLS):
            g.step()
            if g.dead:
                break
        self.assertTrue(g.dead)
        self.assertFalse(g.won)
        self.assertEqual(g.snake[0][0], COLS - 1)

    def test_self_collision_kills(self):
        g = self.game()
        g.snake = [(5, 4), (5, 5), (4, 5), (3, 5), (3, 6), (3, 7), (4, 7)]
        g.direction = "down"
        g.pending = []
        g.food = (0, 0)
        g.step()
        self.assertTrue(g.dead)

    def test_following_own_tail_is_allowed(self):
        g = self.game()
        g.snake = [(4, 5), (4, 6), (5, 6), (5, 5), (5, 4), (4, 4), (3, 4), (3, 5)]
        g.direction = "left"
        g.pending = []
        g.food = (0, 0)
        g.step()
        self.assertFalse(g.dead)
        self.assertEqual(g.snake[0], (3, 5))

    def test_speed_rises_but_has_a_floor(self):
        g = self.game()
        self.assertEqual(g.delay, BASE_DELAY)
        g.score = 100
        self.assertEqual(g.delay, MIN_DELAY)

    def test_full_board_is_a_win(self):
        g = Game(cols=3, rows=2, rng=random.Random(0))
        g.snake = [(0, 0), (0, 1), (1, 1), (2, 1), (2, 0)]
        g.direction = "right"
        g.pending = []
        g.food = (1, 0)
        g.step()  # head (0,0) -> (1,0) = food; board now full
        self.assertTrue(g.won)
        self.assertTrue(g.dead)
        self.assertIsNone(g.food)


def run_gui_test():
    import tkinter as tk
    import snake as game_mod

    root = tk.Tk()
    app = game_mod.App(root)
    checks = {}

    def send(keysym):
        root.event_generate("<Key>", keysym=keysym)

    stage = {"n": 0}

    def poll():
        n = stage["n"]
        if n == 0:
            send("space")
            hx, hy = app.game.snake[0]
            app.game.food = (hx + 1, hy)  # straight ahead: the next tick eats it
            stage["n"] = 1
        elif n == 1:
            if app.state == "playing" and app.game.score >= 1:
                checks.setdefault("started with space and ate food", True)
            if app.state == "over":
                checks["score kept on game over"] = app.game.score >= 1
                stage["n"] = 2
                send("space")
        elif n == 2:
            checks["space restarts"] = app.state == "playing" and app.game.score == 0
            send("p")
            stage["n"] = 3
        elif n == 3:
            checks["p pauses"] = app.state == "paused"
            send("p")
            stage["n"] = 4
        elif n == 4:
            checks["p resumes"] = app.state == "playing"
            send("Up")
            stage["n"] = 5
        elif n == 5:
            checks["arrow key turns"] = app.game.direction == "up"
            root.after(30, root.destroy)
            return
        root.after(40, poll)

    root.after(300, poll)
    root.mainloop()

    ok = len(checks) == 6 and all(checks.values())
    for name, passed in checks.items():
        print(("PASS  " if passed else "FAIL  ") + name)
    missing = 6 - len(checks)
    if missing:
        print(f"FAIL  {missing} check(s) never ran")
    return ok


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Rules)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    ok = result.wasSuccessful()
    if "--gui" in sys.argv:
        ok = run_gui_test() and ok
    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)
