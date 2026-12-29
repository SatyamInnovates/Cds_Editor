import curses
import sys


def main(stdscr):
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


    while True:
        stdscr.clear()
        curses.raw()
        for i,line in enumerate(lines):
            stdscr.addstr(i,0,line)
            
        stdscr.move(cursor_y,cursor_x)
        stdscr.refresh()

        key = stdscr.getch()
        if key == 17:
            break
        
        if key == curses.KEY_UP or key == curses.KEY_DOWN or key == curses.KEY_LEFT or key == curses.KEY_RIGHT:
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
            line = lines[cursor_y]

            lines[cursor_y] = line[:cursor_x] + chr(key)+ line[cursor_x:]
            cursor_x += 1

        


curses.wrapper(main)

