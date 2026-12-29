import time


class Editor:
    def __init__(self, filename):
        self.filename = filename
        try:
            with open(filename) as f:
                self.lines = f.read().splitlines()
        except FileNotFoundError:
            self.lines = [""]

        if not self.lines:
            self.lines = [""]

        self.cursor_y = 0
        self.cursor_x = 0

        self.undo_list = []
        self.redo_list = []
        self.last_action = None
        self.last_edit_time = 0.0
        self.group_timeout = 0.8

    def save_state(self, action, force=False):
        now = time.monotonic()
        should_save = (
            force
            or action != self.last_action
            or (now - self.last_edit_time) > self.group_timeout
        )
        if should_save:
            self.undo_list.append(
                (self.lines.copy(), self.cursor_y, self.cursor_x)
            )
        self.redo_list.clear()

        self.last_action = action
        self.last_edit_time = now

    def move_up(self):
        self.last_action = None
        if self.cursor_y > 0:
            self.cursor_y -= 1
            self.cursor_x = min(self.cursor_x, len(self.lines[self.cursor_y]))

    def move_down(self):
        self.last_action = None
        if self.cursor_y < len(self.lines) - 1:
            self.cursor_y += 1
            self.cursor_x = min(self.cursor_x, len(self.lines[self.cursor_y]))

    def move_left(self):
        self.last_action = None
        if self.cursor_x > 0:
            self.cursor_x -= 1

    def move_right(self):
        self.last_action = None
        if self.cursor_x < len(self.lines[self.cursor_y]):
            self.cursor_x += 1

    def insert_char(self, ch):
        self.save_state("type", force=(ch == " "))
        line = self.lines[self.cursor_y]
        self.lines[self.cursor_y] = (
            line[:self.cursor_x] + ch + line[self.cursor_x:]
        )
        self.cursor_x += 1

    def newline(self):
        self.save_state("enter")
        line = self.lines[self.cursor_y]
        left, right = line[:self.cursor_x], line[self.cursor_x:]
        self.lines[self.cursor_y] = left
        self.lines.insert(self.cursor_y + 1, right)
        self.cursor_y += 1
        self.cursor_x = 0

    def backspace(self):
        line = self.lines[self.cursor_y]
        if self.cursor_x > 0:
            self.save_state("delete")
            self.lines[self.cursor_y] = (
                line[:self.cursor_x - 1] + line[self.cursor_x:]
            )
            self.cursor_x -= 1
        elif self.cursor_y > 0:
            self.save_state("delete")
            prev_len = len(self.lines[self.cursor_y - 1])
            current = self.lines.pop(self.cursor_y)
            self.lines[self.cursor_y - 1] += current
            self.cursor_y -= 1
            self.cursor_x = prev_len

    def save(self):
        self.last_action = None
        with open(self.filename, "w") as f:
            f.write("\n".join(self.lines))

    def undo(self):
        self.last_action = None
        if self.undo_list:
            self.redo_list.append(
                (self.lines.copy(), self.cursor_y, self.cursor_x)
            )
            self.lines, self.cursor_y, self.cursor_x = self.undo_list.pop()

    def redo(self):
        self.last_action = None
        if self.redo_list:
            self.undo_list.append(
                (self.lines.copy(), self.cursor_y, self.cursor_x)
            )
            self.lines, self.cursor_y, self.cursor_x = self.redo_list.pop()