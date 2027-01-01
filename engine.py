import time

                                
class Editor:
    def __init__(self, filename):
        self.filename = filename
        try:
            with open(filename) as f:
                self.lines = f.read().split("\n")
        except FileNotFoundError:
            self.lines = [""]

        self.saved_lines = self.lines.copy()
        self.cursor_y = 0
        self.cursor_x = 0

        self.undo_list = []
        self.redo_list = []
        self.last_action = None
        self.last_edit_time = 0.0
        self.group_timeout = 0.8
        self.search_query = ""
        self.search_matches = []
        self.search_index = -1
        self.dirty = False
        self.clipboard = ""
        self.sel_anchor = None



    def save_state(self, action, force=False):
        self.clear_search()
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
        self.dirty = True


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
        if not self._delete_selection():
            self.save_state("type", force=(ch == " "))
        line = self.lines[self.cursor_y]
        self.lines[self.cursor_y] = (
            line[:self.cursor_x] + ch + line[self.cursor_x:]
        )
        self.cursor_x += 1

    def newline(self):
        if not self._delete_selection():
            self.save_state("newline")
        line = self.lines[self.cursor_y]
        before = line[:self.cursor_x]
        after = line[self.cursor_x:]
        indent = before[:len(before) - len(before.lstrip(" \t"))]
        self.lines[self.cursor_y] = before
        self.lines.insert(self.cursor_y + 1, indent + after)
        self.cursor_y += 1
        self.cursor_x = len(indent)

    def backspace(self):
        if self._delete_selection():
            return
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
        self.saved_lines = self.lines.copy()
        self.dirty = False


    def save_as(self,new_filename):
        self.filename = new_filename
        self.save()


    def undo(self):
        self.last_action = None
        
        if self.undo_list:
            self.sel_anchor = None
            self.clear_search()
            self.redo_list.append(
                (self.lines.copy(), self.cursor_y, self.cursor_x)
            )
            self.lines, self.cursor_y, self.cursor_x = self.undo_list.pop()
            self.dirty = self.lines != self.saved_lines

    def redo(self):
        self.last_action = None
        if self.redo_list:
            self.sel_anchor = None
            self.clear_search()
            self.undo_list.append(
                (self.lines.copy(), self.cursor_y, self.cursor_x)
            )
            self.lines, self.cursor_y, self.cursor_x = self.redo_list.pop()
            self.dirty = self.lines != self.saved_lines

    def clear_search(self):
        self.search_query = ""
        self.search_matches = []
        self.search_index = -1

    def _jump_to_match(self):
        self.cursor_y,self.cursor_x = self.search_matches[self.search_index]
        self.last_action = None


    def search(self,query):
        if not query:
            self.clear_search()
            return

        self.search_query = query
        self.search_matches = []
        l_query = query.lower()

        for row,line in enumerate(self.lines):
            start = 0
            line_h = line.lower()

            while True:
                col = line_h.find(l_query,start)
                if col == -1:
                    break

                self.search_matches.append((row,col))
                start = col + len(l_query)

        if not self.search_matches:
            self.search_index = -1
            return

        self.search_index = 0
        for i,match in enumerate(self.search_matches):
            if match >= (self.cursor_y,self.cursor_x):
                self.search_index = i
                break
        self._jump_to_match()


    def next_match(self):
        if not self.search_matches:
            return

        self.search_index = (self.search_index + 1) % len(self.search_matches)
        self._jump_to_match()

    def prev_match(self):
        if not self.search_matches:
            return 

        self.search_index = (self.search_index - 1) % len(self.search_matches)
        self._jump_to_match()


    def delete(self):
        if self._delete_selection():
            return
        line = self.lines[self.cursor_y]
        if self.cursor_x < len(line):
            self.save_state("delete")
            self.lines[self.cursor_y] = line[:self.cursor_x] + line[self.cursor_x + 1:]
        elif self.cursor_y < len(self.lines) - 1:
            self.save_state("delete")
            self.lines[self.cursor_y] = line + self.lines.pop(self.cursor_y + 1)

    def move_home(self):
        self.cursor_x = 0
        self.last_action = None

    def move_end(self):
        self.cursor_x = len(self.lines[self.cursor_y])
        self.last_action = None

    def insert_tab(self,size=4):
        if not self._delete_selection():
            self.save_state("insert")
        spaces = " " * size 

        line = self.lines[self.cursor_y]
        self.lines[self.cursor_y] = line[:self.cursor_x] + spaces + line[self.cursor_x:]
        self.cursor_x += size



    def _get_selected_range(self):
        if self.sel_anchor is None:
            return None

        cursor = (self.cursor_y , self.cursor_x)
        
        if self.sel_anchor  == cursor:
            return None

        if self.sel_anchor < cursor:
            return self.sel_anchor,cursor
        return cursor,self.sel_anchor


    def _delete_selection(self):
        sel = self._get_selected_range()

        if sel is None:
            self.sel_anchor = None
            return False

        self.save_state("selection", force=True)
        (sy, sx), (ey, ex) = sel
        before = self.lines[sy][:sx]
        after = self.lines[ey][ex:]
        self.lines[sy : ey + 1] = [before + after]
        self.cursor_y = sy
        self.cursor_x = sx
        self.sel_anchor = None
        return True



    def copy(self):
        sel = self._get_selected_range()
        if sel is None:
            return

        (sy,sx),(ey,ex) = sel

        parts = self.lines[sy:ey + 1]
        parts[-1] = parts[-1][:ex]
        parts[0] = parts[0][sx:]
        self.clipboard = "\n".join(parts)

    def cut(self):
        if self._get_selected_range() is None:
            return
        self.copy()
        self._delete_selection()


    def paste(self):
        if not self.clipboard:
            return

        if not self._delete_selection():
            self.save_state("paste", force=True)

        line = self.lines[self.cursor_y]
        before = line[:self.cursor_x]
        after = line[self.cursor_x:]

        chunks = self.clipboard.split("\n")
        chunks[0] = before + chunks[0]
        chunks[-1] = chunks[-1] + after 

        self.lines[self.cursor_y:self.cursor_y + 1] = chunks
        self.cursor_y += len(chunks) - 1
        self.cursor_x = len(chunks[-1]) - len(after)
