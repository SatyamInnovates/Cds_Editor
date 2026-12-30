import curses
import sys
from engine import Editor
import time



def prompt_find(stdscr,height,width,prefix="Find: "):
    query = ""
    prefix = "Find: "
    max_len = max(0,width - 1)

    while True:
        stdscr.move(height - 1,0)
        stdscr.clrtoeol()
        stdscr.addstr(height - 1,0,(prefix + query)[:max_len])

        cursor_x = min(len(prefix) + len(query),max_len)
        stdscr.move(height - 1,cursor_x)
        stdscr.refresh()

        key = stdscr.getch()
        if key in (10,13,curses.KEY_ENTER):
            return query

        elif key == 27:
            return None
        elif key in (curses.KEY_BACKSPACE,127,8):
            query = query[:-1]
        elif 32 <= key <= 126:
            query += chr(key)

    



def main(stdscr):
    curses.raw()

    curses.mousemask(curses.ALL_MOUSE_EVENTS | curses.REPORT_MOUSE_POSITION)
    sys.stdout.write("\033[?1002h"); sys.stdout.flush()
    curses.mouseinterval(0)


    if hasattr(curses, "set_escdelay"):
        curses.set_escdelay(25)

    filename = sys.argv[1]
    scroll_y = 0
    editor = Editor(filename)
    dragging = False
    last_click_time = 0.0
    last_click_pos = None

    try:
        while True:
            stdscr.clear()
            height, width = stdscr.getmaxyx()
            text_height = max(1,height - 1)

            if editor.cursor_y < scroll_y:
                scroll_y = editor.cursor_y
            elif editor.cursor_y >= scroll_y + text_height:
                scroll_y = editor.cursor_y - text_height + 1
            
            margin = len(str(len(editor.lines))) + 2
            stdscr.clear()


            sel = editor._get_selected_range()

            for i,line in enumerate(editor.lines[scroll_y : scroll_y + text_height]):
                file_row = scroll_y + i
                line_num = f"{file_row + 1:>{margin - 2}}  "
                if margin < width:
                    max_w = max(0,width - margin - 1)
                    stdscr.addstr(i,0,line_num)
                    stdscr.addstr(i,margin,line[:max_w])

                    for row,col in editor.search_matches:
                        if row == file_row and col < max_w:
                            end = min(col + len(editor.search_query),max_w)
                            stdscr.addstr(i,margin + col,line[col:end],curses.A_REVERSE)
                    if sel:
                        (sy,sx),(ey,ex) = sel
                        if sy <= file_row <= ey:
                            c1 = min(sx if file_row == sy else 0,max_w)
                            c2 = min(ex if file_row == ey else len(line),max_w)
                            if c2 > c1:
                                stdscr.addstr(i,margin + c1,line[c1:c2],curses.A_REVERSE)

            star = "*" if editor.dirty else ""
            status = f"{editor.filename}{star}"

            if editor.search_query:
                if editor.search_matches:
                    status += f" | Match {editor.search_index + 1}/{len(editor.search_matches)}"
                else:
                    status += " | No matches"
            stdscr.addstr(height - 1,0,status[:max(0,width - 1)])

            stdscr.move(editor.cursor_y - scroll_y, min(editor.cursor_x + margin, width - 1))

            stdscr.refresh()

            key = stdscr.getch()


            
            if key == 17:
                if not editor.dirty:
                    break

                stdscr.move(height - 1,0)
                stdscr.clrtoeol()
                stdscr.addstr(height - 1,0,"Unsaved! Quit? (y/n)"[:max(0,width - 1)]) 
                stdscr.refresh()
                if stdscr.getch() in (ord("y") , ord("Y")):
                    break           

            if key == curses.KEY_UP:
                editor.sel_anchor = None
                editor.move_up()
            elif key == curses.KEY_DOWN:
                editor.sel_anchor = None
                editor.move_down()
            elif key == curses.KEY_LEFT:
                editor.sel_anchor = None
                editor.move_left()
            elif key == curses.KEY_RIGHT:
                editor.sel_anchor = None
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
                query = prompt_find(stdscr,height,width)
                if query is not None:
                    editor.search(query)
            elif key == 14:
                editor.next_match()
            elif key == 16:
                editor.prev_match()
            elif key == 27:
                editor.clear_search()

            elif key == curses.KEY_DC:
                editor.delete()

            elif key == (curses.KEY_HOME):
                editor.move_home()

            elif key == curses.KEY_END:
                editor.move_end()

            elif key == 9:
                editor.insert_tab()

            elif key == 1:
                name = prompt_find(stdscr,height,width,"Save As: ")
                if name:
                    editor.save_as(name)

            elif key in (curses.KEY_SLEFT, curses.KEY_SRIGHT, curses.KEY_SR, curses.KEY_SF):
                if editor.sel_anchor is None:
                    editor.sel_anchor = (editor.cursor_y, editor.cursor_x)
                if key == curses.KEY_SLEFT:
                    editor.move_left()
                elif key == curses.KEY_SRIGHT:
                    editor.move_right()
                elif key == curses.KEY_SR:
                    editor.move_up()
                elif key == curses.KEY_SF:
                    editor.move_down()
            elif key == 3:
                editor.copy()
            elif key == 24:
                editor.cut()
            elif key == 22:
                editor.paste()

            elif key == curses.KEY_MOUSE:
                try:
                    _ , mx , my, _ , bstate = curses.getmouse() 

                except curses.error:
                    continue

                if bstate & curses.BUTTON4_PRESSED:
                    if dragging:
                        editor.cursor_y,editor.cursor_x = row,col
                    dragging = False
                    scroll_y = max(0, scroll_y - 3)
                    editor.cursor_y = min(editor.cursor_y, scroll_y + text_height - 1)
                    editor.cursor_x = min(editor.cursor_x, len(editor.lines[editor.cursor_y]))
                elif bstate & getattr(curses, "BUTTON5_PRESSED", 0):
                    scroll_y = min(max(0, len(editor.lines) - text_height), scroll_y + 3)
                    editor.cursor_y = max(editor.cursor_y, scroll_y)
                    editor.cursor_x = min(editor.cursor_x, len(editor.lines[editor.cursor_y]))

                elif 0 <= my < text_height:

                    row = min(my + scroll_y,len(editor.lines) - 1)
                    col = max(0,min(mx -  margin,len(editor.lines[row])))
                    if bstate & curses.BUTTON1_PRESSED:
                        now = time.monotonic()
                        if now - last_click_time < 0.4 and (row,col) == last_click_pos:
                            start = end = col
                            while start > 0 and (line[start - 1].isalnum() or line[start - 1] == "_"): start -= 1
                            while end < len(line) and (line[end].isalnum() or line[end] == "_"): end += 1
                            dragging = False
                            last_click_time = 0
                            editor.sel_anchor = (row,start)
                            editor.cursor_y,editor.cursor_x = row , end
                            last_click_time = 0.0
                        else:
                            last_click_time , last_click_pos,dragging = now , (row,col), True
                            editor.cursor_y , editor.cursor_x, editor.sel_anchor = row , col , (row , col)
                        dragging = True
                        editor.cursor_y , editor.cursor_x = row ,col
                        editor.sel_anchor = (row,col)
                        

                    elif bstate & curses.BUTTON1_RELEASED:
                        if dragging == True:
                            editor.cursor_y , editor.cursor_x  = row , col

                    elif dragging and (bstate & curses.REPORT_MOUSE_POSITION):
                        editor.cursor_y,editor.cursor_x = row , col

    finally:
        sys.stdout.write("\033[?1002l"); sys.stdout.flush()


curses.wrapper(main)