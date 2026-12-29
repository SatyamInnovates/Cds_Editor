import curses
import sys
from engine import Editor


def main(stdscr):
    curses.raw()
    filename = sys.argv[1]

    scroll_y = 0

    editor = Editor(filename)

    message = ""
    while True:
        height, width = stdscr.getmaxyx()

        text_height = height - 1

        if editor.cursor_y < scroll_y:
            scroll_y = editor.cursor_y
        elif editor.cursor_y >= scroll_y + text_height:
            scroll_y = editor.cursor_y - text_height + 1
        
        margin = len(str(len(editor.lines))) + 2

        stdscr.clear()



        for i,line in enumerate(editor.lines[scroll_y : scroll_y + text_height]):
            line_num = f"{scroll_y + i + 1:>{margin - 2}}  "
            stdscr.addstr(i,0,line_num)
            stdscr.addstr(i,margin,line[:max(0,width - margin - 1)])

        if message:
            stdscr.addstr(height - 1,0,message[:width - 1])
        stdscr.move(editor.cursor_y - scroll_y, min(editor.cursor_x + margin, width - 1))

        stdscr.refresh()

        key = stdscr.getch()

        
        if key == 17:
            break

        
        if key == curses.KEY_UP:
            editor.move_up()
        elif key == curses.KEY_DOWN:
            editor.move_down()
        elif key == curses.KEY_LEFT:
            editor.move_left()
        elif key == curses.KEY_RIGHT:
            editor.move_right()



        elif 32 <= key <= 126:
            editor.insert_char(chr(key))
        
        elif key in (10,13,curses.KEY_ENTER):
            editor.newline()


        elif key in (curses.KEY_BACKSPACE,127,8):
            editor.backspace()

        elif key == 19:
            editor.save()

        elif key == 26:
            editor.undo()
        elif key == 25:
            editor.redo()

        elif key == 6:
            message = "Ctrs+F pressed!"    


curses.wrapper(main)

