import curses
import sys
import time




def main(stdscr):
    curses.raw()
    filename = sys.argv[1]
    try:
        with open(filename) as f:
            file = f.read()

            lines = file.splitlines()

    except FileNotFoundError:
        lines = [""]

    if not lines:
        lines = [""]

    cursor_y = 0
    cursor_x = 0

    scroll_y = 0

    undo_list = []
    last_action = None
    last_edit_time = 0.0
    group_timeout = 0.8
    redo_list = []

    def save_state(action,force=False):
        nonlocal last_action,last_edit_time

        now = time.monotonic()
        should_have = force or action != last_action or (now - last_edit_time) > group_timeout
        if should_have:
            undo_list.append((lines.copy(),cursor_y,cursor_x))
        redo_list.clear()
        
        last_action = action
        last_edit_time = now


    while True:
        height, width = stdscr.getmaxyx()

        if cursor_y < scroll_y:
            scroll_y = cursor_y
        elif cursor_y >= scroll_y + height:
            scroll_y = cursor_y - height + 1
        
        margin = len(str(len(lines))) + 2

        stdscr.clear()

        for i,line in enumerate(lines[scroll_y : scroll_y + height]):
            line_num = f"{scroll_y + i + 1:>{margin - 2}}  "
            stdscr.addstr(i,0,line_num)
            stdscr.addstr(i,margin,line[:max(0,width - margin - 1)])

        stdscr.move(cursor_y - scroll_y, min(cursor_x + margin, width - 1))

        stdscr.refresh()

        key = stdscr.getch()
        line = lines[cursor_y]
        if key == 17:
            break
        
        if key == curses.KEY_UP or key == curses.KEY_DOWN or key == curses.KEY_LEFT or key == curses.KEY_RIGHT:
            last_action = None
            if key == curses.KEY_UP and cursor_y > 0:
                cursor_y -= 1
                cursor_x = min(cursor_x, len(lines[cursor_y]))
                

            elif key == curses.KEY_DOWN and cursor_y < len(lines) - 1:
                cursor_y += 1
                cursor_x = min(cursor_x, len(lines[cursor_y]))

            elif key == curses.KEY_LEFT and cursor_x > 0:
                cursor_x -= 1

            elif key == curses.KEY_RIGHT and cursor_x < len(lines[cursor_y]):
                cursor_x += 1

        elif 32 <= key <= 126:
            save_state("type",force=(key == 32))
            line = lines[cursor_y]

            lines[cursor_y] = line[:cursor_x] + chr(key)+ line[cursor_x:]
            cursor_x += 1

        
        elif key in (10,13,curses.KEY_ENTER):
            save_state("enter")
            left,right = line[:cursor_x],line[cursor_x:]

            lines[cursor_y] = left
            lines.insert(cursor_y + 1,right)
            cursor_y += 1
            cursor_x = 0

        elif key in (curses.KEY_BACKSPACE,127,8):
            if cursor_x > 0:
                save_state("delete")
                lines[cursor_y] = line[:cursor_x - 1] + line[cursor_x:]
                cursor_x -= 1

            elif cursor_y >0:
                save_state("delete")
                prev_len = len(lines[cursor_y - 1])
                current = lines.pop(cursor_y)

                lines[cursor_y - 1] += current
                cursor_y -= 1
                cursor_x = prev_len

        elif key == 19:
            last_action = None
            with open(filename,"w") as f:
                f.write("\n".join(lines))


        elif key == 26:
            last_action = None
            if undo_list:
                redo_list.append((lines.copy(),cursor_y,cursor_x))
                lines,cursor_y,cursor_x = undo_list.pop()
        elif key == 25:
            last_action = None
            if redo_list:
                undo_list.append((lines.copy(),cursor_y,cursor_x))
                lines,cursor_y,cursor_x = redo_list.pop()


curses.wrapper(main)

