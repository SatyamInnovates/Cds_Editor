import customtkinter as ctk
import os
import subprocess
import re
import shlex
from tkinter import TclError, filedialog, Canvas, Menu, messagebox, BooleanVar, font as tkfont
import sys
from engine import Editor
import shutil
import threading
import queue
import pty



ed = Editor(sys.argv[1] if len(sys.argv) > 1 else "Untitled.txt")
save_job = None
font_size = 14


pid,fd = pty.fork()

if pid == 0:
    os.environ["TERM"] = "xterm-256color"
    os.environ["PYTHON_BASIC_REPL"] = "1"
    os.execvp("bash",["bash"])


if not ed.filename:
    current_file = "Untitled.txt"

else:
    current_file = ed.filename



ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

app = ctk.CTk()
app.title("Cds Editor")
app.geometry("1000x650")
app.minsize(720, 440)
show_guides_var = BooleanVar(master=app, value=True)
show_whitespace_var = BooleanVar(master=app, value=False)

background = "#17191f"
panel = "#20232b"
raised = "#292d37"
muted = "#929aaa"
text_color = "#e3e7ee"
guide_color = "#343844"
space_color = "#343844"
tab_color = "#46516a"
accent_color = "#3478d4"
theme_name = "Dark"
tab_width = 4
show_guides = True
show_whitespace = False
folded_lines = set()
fold_blocks_map = {}

app.configure(fg_color=background)

toolbar = ctk.CTkFrame(app, height=46, corner_radius=0, fg_color=panel)
toolbar.pack(side="top", fill="x")
toolbar.pack_propagate(False)
title_label = ctk.CTkLabel(toolbar, text="CDS EDITOR", font=("Segoe UI", 13, "bold"), text_color=text_color)
title_label.pack(side="left", padx=18)
breadcrumb = ctk.CTkLabel(toolbar, text="", anchor="w", font=("Segoe UI", 11), text_color=muted)
breadcrumb.pack(side="left", fill="x", expand=True, padx=10)
settings_button = ctk.CTkButton(toolbar, text="Settings", width=76, height=30, corner_radius=6, fg_color="transparent", hover_color=raised, text_color=text_color, command=lambda: open_settings())
settings_button.pack(side="right", padx=(4, 8))
view_button = ctk.CTkButton(toolbar, text="View", width=60, height=30, corner_radius=6, fg_color="transparent", hover_color=raised, text_color=text_color, command=lambda: show_view_menu())
view_button.pack(side="right", padx=4)
run_button = ctk.CTkButton(toolbar, text="▶ Run", width=86, height=30, corner_radius=6, fg_color=accent_color, hover_color="#2865b7", font=("Segoe UI", 12, "bold"), command=lambda: run_file())
run_button.pack(side="right", padx=8)

status = ctk.CTkLabel(app, text="", anchor="w", padx=12, height=30, fg_color=panel, text_color=muted, font=("Segoe UI", 11))
status.pack(side="bottom", fill="x")

output_panel = ctk.CTkFrame(app, corner_radius=0, fg_color=panel)
output_panel.pack_propagate(False)
output_divider = ctk.CTkFrame(output_panel,height=5,corner_radius=0,fg_color="#343844",cursor="sb_v_double_arrow")
output_divider.pack(side="top",fill="x")
output_header = ctk.CTkFrame(output_panel, height=36, fg_color="transparent")
output_header.pack(fill="x", padx=12)
output_header.pack_propagate(False)
output_title = ctk.CTkLabel(output_header, text="TERMINAL", font=("Segoe UI", 10, "bold"), text_color=muted)
output_title.pack(side="left")
output_close_button = ctk.CTkButton(output_header, text="×", width=28, height=26, corner_radius=5, fg_color="transparent", hover_color=raised, text_color=muted, command=lambda: toggle_output())
output_close_button.pack(side="right", pady=4)
output_text = ctk.CTkTextbox(output_panel, height=145, corner_radius=6, border_width=0, fg_color=background, text_color=text_color, font=("Nerd Font", 12), wrap="word")
output_text.pack(fill="both", expand=True, padx=10, pady=(0, 10))


sidebar = ctk.CTkFrame(app, width=220, corner_radius=0, fg_color=panel)
sidebar.pack(side="left", fill="y")
sidebar.pack_propagate(False)

header = ctk.CTkFrame(sidebar, height=42, fg_color="transparent")
header.pack(fill="x")
header.pack_propagate(False)

explorer_title = ctk.CTkLabel(header, text="EXPLORER", anchor="w", font=("Segoe UI", 11, "bold"), text_color=muted)
explorer_title.pack(side="left", padx=14)
refresh_button = ctk.CTkButton(header, text="🔄", width=28, height=28, corner_radius=2, fg_color="transparent", hover_color=raised, text_color=text_color, font=("Segoe UI", 17), command=lambda: refresh_explorer())
refresh_button.pack(side="right", padx=6)
new_file_button = ctk.CTkButton(header, text="+", width=28, height=28, corner_radius=6, fg_color="transparent", hover_color=raised, text_color=text_color, font=("Segoe UI", 17), command=lambda: create_file())
new_file_button.pack(side="right", padx=8)
open_folder_button = ctk.CTkButton(header, text="📂", width=28, height=28, corner_radius=4, fg_color="transparent", hover_color=raised, text_color=text_color, font=("Segoe UI", 17), command=lambda: open_folder())
open_folder_button.pack(side="right", padx=6)

file_list = ctk.CTkScrollableFrame(sidebar, corner_radius=0, fg_color="transparent", scrollbar_button_color=raised, scrollbar_button_hover_color="#3a404d")
file_list.pack(fill="both", expand=True)






divider = ctk.CTkFrame(app, width=1, corner_radius=0, fg_color="#343844", cursor="sb_h_double_arrow")
divider.pack(side="left", fill="y")

def resize_sidebar(event):
    new_w = event.x_root - sidebar.winfo_rootx()
    new_width =  max(100,min(new_w , 400))
    sidebar.configure(width=new_width)

def resize_output(event):
    new_h = status.winfo_rooty() - event.y_root
    new_height =  max(100,min(new_h , app.winfo_height() - 120))
    output_panel.configure(height=new_height)


output_divider.bind("<B1-Motion>",resize_output)


     
divider.bind("<B1-Motion>",resize_sidebar)   

editor_area = ctk.CTkFrame(app,corner_radius=0,fg_color=background)
editor_area.pack(fill="both",expand=True)

open_tabs = {}

tab_bar = ctk.CTkFrame(editor_area,height=34,fg_color=background,corner_radius=0)
tab_bar.pack(fill="x",side="top")
tab_bar.pack_propagate(False)


line_numbers = Canvas(editor_area,width=48,bg=background,highlightthickness=0)
line_numbers.pack(side="left",fill="y")


editor = ctk.CTkTextbox(editor_area, font=("monospace", font_size), corner_radius=0, border_width=0, fg_color=background, text_color=text_color, scrollbar_button_color=raised, scrollbar_button_hover_color="#3a404d")
editor.pack(side="left", fill="both", expand=True)
editor.tag_config("current_line", background="#252934")
editor._textbox.tag_lower("current_line")



def highlight_current_line():
    editor.tag_remove("current_line", "1.0", "end")
    editor.tag_add("current_line", "insert linestart", "insert lineend+1c")



def change_font(step):
    global font_size

    font_size =  max(5,min(font_size + step, 40))
    editor.configure(font=("monospace",font_size))
    line_numbers.configure(width=max(48,font_size * 3 + 6))
    set_tab_width(tab_width)

    app.after_idle(update_line_numbers)
    return "break"

    
def reset_font(event=None):
    global font_size
    font_size = 14
    return change_font(0)


def zoom_shortcut(event):
    key = event.keysym.lower()
    if key in {"equal", "plus", "kp_add"}:
        return change_font(2)
    if key in {"minus", "kp_subtract"}:
        return change_font(-2)
    if key in {"0", "kp_0"}:
        return reset_font()


app.bind_all("<Control-KeyPress>", zoom_shortcut, add="+")


def zoom_with_wheel(event):
    if event.delta > 0:
        change_font(2)
    elif event.delta < 0:
        change_font(-2)
    return "break"


editor.bind("<Control-MouseWheel>", zoom_with_wheel)
editor.bind("<Control-Button-4>", lambda e: change_font(2))
editor.bind("<Control-Button-5>", lambda e: change_font(-2))
    


def update_line_numbers():
    line_numbers.delete("all")
    content_lines = editor.get("1.0", "end-1c").split("\n")
    first = int(editor._textbox.index("@0,0").split(".")[0])
    last = int(editor._textbox.index(f"@0,{editor._textbox.winfo_height()}").split(".")[0]) + 2
    width = int(line_numbers.cget("width"))

    for row in range(first, min(last, len(content_lines) + 1)):
        dline = editor._textbox.dlineinfo(f"{row}.0")
        if dline is None:
            continue
        y = dline[1] + editor._textbox.winfo_y()
        line = content_lines[row - 1]
        indent = line[:len(line) - len(line.lstrip(" \t"))].replace("\t", " " * tab_width)
        depth = len(indent) // max(1, tab_width)
        if show_guides:
            for level in range(1, min(depth, 5) + 1):
                x = 7 + (level - 1) * 5
                line_numbers.create_line(x, y, x, y + dline[3], fill=guide_color)
        if row in fold_blocks_map:
            symbol = "▸" if row in folded_lines else "▾"
            line_numbers.create_text(5, y, anchor="nw", text=symbol, fill=accent_color, font=editor._textbox.cget("font"))
        line_numbers.create_text(width - 8, y, anchor="ne", text=str(row), fill=muted, font=editor._textbox.cget("font"))


def line_number_click(event):
    row = int(editor._textbox.index(f"@0,{event.y}").split(".")[0])
    toggle_fold(row)
    return "break"


line_numbers.bind("<Button-1>", line_number_click)


def on_scroll(*args):
    editor._y_scrollbar.set(*args)
    update_line_numbers()

editor._textbox.configure(yscrollcommand=on_scroll)
editor.bind("<Configure>",lambda e: update_line_numbers())

def toggle_output():
    if output_panel.winfo_manager():
        output_panel.pack_forget()
    else:
        output_panel.pack(side="bottom", fill="x",before=editor_area)


def run_file():
    sync()
    ed.save()
    update_status()
    if not output_panel.winfo_manager():
        toggle_output()
    path = os.path.abspath(ed.filename)
    folder = os.path.dirname(path)
    python = "python3" if getattr(sys, "frozen", False) else sys.executable
    command = f"cd {shlex.quote(folder)} && {shlex.quote(python)} {shlex.quote(path)}"
    send_shell_command(command)


def output_shortcut(event):
    toggle_output()
    return "break"


app.bind("<Control-grave>", output_shortcut)


language_map = {
    ".py": "python", ".pyw": "python", ".js": "javascript", ".jsx": "javascript",
    ".ts": "javascript", ".tsx": "javascript", ".java": "c", ".c": "c", ".h": "c",
    ".cpp": "c", ".hpp": "c", ".cs": "c", ".go": "c", ".rs": "c", ".php": "c",
    ".html": "html", ".htm": "html", ".xml": "html", ".css": "css", ".scss": "css",
    ".json": "json", ".yaml": "python", ".yml": "python", ".sh": "python", ".rb": "python",
    ".sql": "c", ".lua": "c", ".kt": "c", ".swift": "c"
}

language_keywords = {
    "python": "and as assert async await break class continue def del elif else except finally for from global if import in is lambda nonlocal not or pass raise return try while with yield True False None",
    "javascript": "async await break case catch class const continue debugger default delete do else export extends finally for from function if import in instanceof let new of return static super switch this throw try typeof var void while with yield true false null undefined",
    "c": "auto bool break case char class const continue default do double else enum extern false float for if int long namespace new private protected public return short signed sizeof static struct switch template this throw true try typedef typename union unsigned using virtual void volatile while",
    "css": "important",
    "json": "true false null"
}

syntax_colors = {
    "syntax_keyword": "#c678dd",
    "syntax_string": "#98c379",
    "syntax_comment": "#7f8794",
    "syntax_number": "#d19a66",
    "syntax_definition": "#61afef",
    "syntax_tag": "#e06c75",
    "syntax_attribute": "#d19a66"
}

for tag_name, tag_color in syntax_colors.items():
    editor.tag_config(tag_name, foreground=tag_color)
editor.tag_config("folded", elide=True)
editor.tag_config("whitespace_space", background=space_color)
editor.tag_config("whitespace_tab", background=tab_color, underline=True)


def highlight_syntax():
    content = editor.get("1.0", "end-1c")
    for tag_name in syntax_colors:
        editor.tag_remove(tag_name, "1.0", "end")

    language = language_map.get(os.path.splitext(ed.filename)[1].lower())
    if language is None:
        return

    if language == "python":
        comment_pattern = r"#[^\n]*"
    elif language == "html":
        comment_pattern = r"<!--[\s\S]*?-->"
    else:
        comment_pattern = r"//[^\n]*|/\*[\s\S]*?\*/"

    string_pattern = r"\"\"\"[\s\S]*?\"\"\"|'''[\s\S]*?'''|\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`"

    def mark(pattern, tag_name, group=0):
        for match in re.finditer(pattern, content, re.MULTILINE):
            start, end = match.span(group)
            if end > start:
                editor.tag_add(tag_name, f"1.0+{start}c", f"1.0+{end}c")

    words = language_keywords.get(language, "").split()
    if words:
        pattern = r"\b(?:" + "|".join(re.escape(word) for word in words) + r")\b"
        mark(pattern, "syntax_keyword")
    mark(r"\b\d+(?:\.\d+)?\b", "syntax_number")
    mark(r"\b(?:def|class|function|fn|struct|enum|interface)\s+([A-Za-z_$][\w$]*)", "syntax_definition", 1)
    mark(string_pattern, "syntax_string")
    mark(comment_pattern, "syntax_comment")

    if language == "html":
        mark(r"</?\s*[A-Za-z][\w:-]*", "syntax_tag")
        mark(r"\b[A-Za-z_:][\w:.-]*(?=\s*=)", "syntax_attribute")
    if language == "css":
        mark(r"[A-Za-z_-][\w-]*(?=\s*:)", "syntax_attribute")
    if language == "json":
        mark(r"\"(?:\\.|[^\"\\])*\"(?=\s*:)", "syntax_definition")


def update_whitespace():
    editor.tag_remove("whitespace_space", "1.0", "end")
    editor.tag_remove("whitespace_tab", "1.0", "end")
    if not show_whitespace:
        return
    content = editor.get("1.0", "end-1c")
    for match in re.finditer(r" +", content):
        editor.tag_add("whitespace_space", f"1.0+{match.start()}c", f"1.0+{match.end()}c")
    for match in re.finditer(r"\t+", content):
        editor.tag_add("whitespace_tab", f"1.0+{match.start()}c", f"1.0+{match.end()}c")


def find_fold_blocks():
    lines = editor.get("1.0", "end-1c").split("\n")
    extension = os.path.splitext(ed.filename)[1].lower()
    blocks = {}

    if extension in {".py", ".pyw", ".yaml", ".yml", ".sh"}:
        for row, line in enumerate(lines, 1):
            if not line.rstrip().endswith(":"):
                continue
            indent = len(line) - len(line.lstrip(" \t"))
            end = row
            for next_row in range(row + 1, len(lines) + 1):
                next_line = lines[next_row - 1]
                if not next_line.strip():
                    continue
                next_indent = len(next_line) - len(next_line.lstrip(" \t"))
                if next_indent <= indent:
                    break
                end = next_row
            if end > row:
                blocks[row] = end
        return blocks

    if extension in {".html", ".htm", ".xml"}:
        stack = []
        void_tags = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
        for row, line in enumerate(lines, 1):
            for match in re.finditer(r"</?\s*([A-Za-z][\w:-]*)[^>]*>", line):
                name = match.group(1).lower()
                token = match.group(0)
                if token.startswith("</"):
                    for index in range(len(stack) - 1, -1, -1):
                        if stack[index][0] == name:
                            start = stack[index][1]
                            del stack[index:]
                            if row > start:
                                blocks[start] = row
                            break
                elif name not in void_tags and not token.rstrip().endswith("/>"):
                    stack.append((name, row))
        return blocks

    stack = []
    for row, line in enumerate(lines, 1):
        clean = re.sub(r"\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`|//.*|/\*.*?\*/", "", line)
        for char in clean:
            if char == "{":
                stack.append(row)
            elif char == "}" and stack:
                start = stack.pop()
                if row > start:
                    blocks[start] = row
    return blocks


def update_fold_blocks():
    global fold_blocks_map
    fold_blocks_map = find_fold_blocks()
    folded_lines.intersection_update(fold_blocks_map)
    editor.tag_remove("folded", "1.0", "end")
    line_count = int(editor.index("end-1c").split(".")[0])
    for start, end in fold_blocks_map.items():
        if start not in folded_lines:
            continue
        first = f"{start + 1}.0"
        last = f"{end + 1}.0" if end < line_count else "end"
        editor.tag_add("folded", first, last)
    app.after_idle(update_line_numbers)


def update_code_view():
    highlight_syntax()
    update_whitespace()
    update_fold_blocks()
    update_line_numbers()


def toggle_fold(row):
    if row not in fold_blocks_map:
        return
    if row in folded_lines:
        folded_lines.remove(row)
    else:
        folded_lines.add(row)
    update_fold_blocks()
    update_line_numbers()


def fold_all():
    folded_lines.update(fold_blocks_map)
    update_fold_blocks()
    update_line_numbers()


def unfold_all():
    folded_lines.clear()
    update_fold_blocks()
    update_line_numbers()


def update_breadcrumbs():
    try:
        path = os.path.relpath(ed.filename, current_folder)
    except (NameError, ValueError):
        path = os.path.basename(ed.filename)
    context = ""
    for line in ed.lines[:ed.cursor_y + 1]:
        match = re.match(r"\s*(?:class|def|function|fn|struct|interface)\s+([A-Za-z_$][\w$]*)", line)
        if match:
            context = match.group(1)
    breadcrumb.configure(text=f"{path}  ›  {context}" if context else path)


def update_status():
    star = "*" if ed.dirty else ""
    status.configure(text=f"{ed.filename}{star}  |  Ln {ed.cursor_y + 1}, Col {ed.cursor_x + 1}")
    update_breadcrumbs()


def position(index):
    row, col = map(int, editor.index(index).split("."))
    return row - 1, col



def sync(event=None):
    modified = editor.edit_modified()
    if modified:
        schedule_autosave()
        ed.save_state("edit", force=True)
        ed.lines = editor.get("1.0", "end-1c").split("\n")
        editor.edit_modified(False)
        app.after_idle(update_code_view)

    cursor = position("insert")
    ed.sel_anchor = None
    if editor.tag_ranges("sel"):
        start = position("sel.first")
        end = min(position("sel.last"), position("end-1c"))
        if cursor == start:
            ed.sel_anchor = end
        else:
            ed.sel_anchor, cursor = start, end
    if modified or cursor != (ed.cursor_y, ed.cursor_x):
        ed.last_action = None
        ed.cursor_y, ed.cursor_x = cursor
        update_status()
        highlight_current_line()
    

shell_queue = queue.Queue()




output_text.mark_set("input_start", "end-1c")    
output_text.mark_gravity("input_start", "left")



ANSI = re.compile(r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b\[[0-?]*[ -/]*[@-~]|\r|\x07")

def read_shell():                       
    while True:
        try:
            data =os.read(fd,1024)
        except OSError:
            break
        if not data:
            break


        shell_queue.put(data.decode(errors="replace"))



def show_shell_output():
    while not shell_queue.empty():
        incoming = ANSI.sub("", shell_queue.get())
        typed = output_text.get("input_start", "end-1c")
        output_text.delete("input_start", "end-1c")
        output_text.insert("input_start", incoming)
        output_text.mark_set("input_start", f"input_start+{len(incoming)}c")
        output_text.insert("end-1c", typed)
        output_text.mark_set("insert", "end-1c")
        output_text.see("end")
    app.after(100, show_shell_output)


def send_shell_command(command):
    os.write(fd,(command + "\n").encode())



def on_enter(event):
    command = output_text.get("input_start", "end-1c")
    output_text.delete("input_start", "end-1c")  
    send_shell_command(command)
    return "break"


def on_ctrl_c(event):
    if output_text.tag_ranges("sel"):
        return                          
    os.write(fd, b"\x03")              
    output_text.delete("input_start", "end-1c")
    return "break"


output_text.bind("<Control-c>",on_ctrl_c)


def on_backspace(event):
    if output_text.compare("insert", "<=", "input_start"):
        return "break"           


def keep_shell_input(event):
    if event.keysym in ("Control_L","Control_R","Shift_L","Shift_R"):
        return

    if event.state & 0x4 and event.keysym.lower() == "c":
        return
    

    if output_text.compare("insert", "<", "input_start"):
        output_text.tag_remove("sel", "1.0", "end")
        output_text.mark_set("insert", "end-1c")


output_text.bind("<Return>", on_enter)
output_text.bind("<BackSpace>", on_backspace)
output_text.bind("<Key>", keep_shell_input, add="+")




threading.Thread(target=read_shell, daemon=True).start()
toggle_output()
show_shell_output()



def render():
    text = "\n".join(ed.lines)
    if editor.get("1.0", "end-1c") != text:
        editor.delete("1.0", "end")
        editor.insert("1.0", text)
        editor.edit_modified(False)
    if ed.sel_anchor is None:
        editor.tag_remove("sel", "1.0", "end")
    editor.mark_set("insert", f"{ed.cursor_y + 1}.{ed.cursor_x}")
    editor.see("insert")
    update_status()
    update_code_view()
    highlight_current_line()


def highlight_active_tab():
    for path,btn in open_tabs.items():
        if path == current_file:
            btn.configure(fg_color="#252934",text_color="white")
        else:
            btn.configure(fg_color="#17191f",text_color="#8a91a0")


def add_tab(path):
    if not path:
        return

    if path not in open_tabs:
        name = os.path.basename(path)
        btn = ctk.CTkButton(
            tab_bar,
            text=name,
            width=0,
            height=28,
            corner_radius=4,
            fg_color=background,
            hover_color=raised,
            command=lambda p=path: open_file(p),
        )
        btn.pack(side="left",padx=(4,0),pady=3)
        open_tabs[path] = btn

    highlight_active_tab()

    
current_folder = os.path.dirname(os.path.abspath(ed.filename))
expanded_folders = set()

def open_file(path):
    global ed

    if save_job is not None:
        app.after_cancel(save_job)
        do_autosave()

    try:
        ed = Editor(path)
    except (OSError,UnicodeDecodeError):
        return
    folded_lines.clear()
    render()
    load_files()
    add_tab(ed.filename)



def refresh_editor(event=None):
    global ed,save_job

    sync()
    path = ed.filename

    if not os.path.isfile(path):
        update_code_view()
        load_files()
        return "break"


    if ed.dirty or save_job is not None:
        ok = messagebox.askyesno(
            "Reload File",
            f"{os.path.basename(path)} has unsaved changes. Reload from disk anyway?"
        )
        if not ok:
            return "break"
        if save_job is not None:
            app.after_cancel(save_job)
            save_job = None

    old_y,old_x = ed.cursor_y,ed.cursor_x


    try:
        ed = Editor(path)
    except (OSError, UnicodeDecodeError) as e:
        messagebox.showerror("Error", f"Could not reload file: {e}")
        return "break"

    if ed.lines:
        ed.cursor_y = min(old_y, len(ed.lines) - 1)
        ed.cursor_x = min(old_x, len(ed.lines[ed.cursor_y]))

    folded_lines.clear()
    render()
    load_files()
    return "break"



refresh_editor_button = ctk.CTkButton(toolbar, text="↻", width=34, height=30, corner_radius=6,fg_color="transparent", hover_color=raised, text_color=text_color,font=("Segoe UI", 15), command=lambda: refresh_editor())
refresh_editor_button.pack(side="right", padx=4)



def toggle_folder(path):
    if path in expanded_folders:
        expanded_folders.remove(path)
    else:
        expanded_folders.add(path)
    load_files()


active_menu = None


def close_menu(event=None):
    global active_menu

    if active_menu is not None:
        active_menu.unpost()
        active_menu = None


def on_click_outside(event):
    if active_menu is not None and event.widget != active_menu:
        close_menu()

app.bind_all("<Button-1>", on_click_outside, add="+")
app.bind_all("<Escape>", close_menu, add="+")


def show_menu(event, path):
    global active_menu
    close_menu()

    menu = Menu(app, tearoff=0)
    menu.add_command(label="Rename", command=lambda: rename_item(path))
    menu.add_command(label="Delete", command=lambda: delete_item(path))
    active_menu = menu
    try:
        menu.tk_popup(event.x_root, event.y_root)
    finally:
        menu.grab_release()

    return "break"


def bind_right_click(btn, path):
    for widget in (btn, getattr(btn, "_canvas", None), getattr(btn, "_text_label", None)):
        if widget is not None:
            widget.bind("<Button-3>", lambda e, p=path: show_menu(e, p))


def load_files():
    for w in file_list.winfo_children():
        w.destroy()

    active_path = os.path.normcase(os.path.abspath(ed.filename))
    def add_entries(folder, depth=0):
        try:
            names = os.listdir(folder)
        except OSError:
            return

        names.sort(key=lambda name: (not os.path.isdir(os.path.join(folder, name)), name.casefold()))
        for name in names:
            path = os.path.join(folder, name)
            padding = (4 + depth * 14, 4)

            if os.path.isdir(path):
                expanded = path in expanded_folders
                btn = ctk.CTkButton(
                    file_list,
                    text=f"{'▾' if expanded else '▸'} {name}",
                    anchor="w",
                    fg_color="transparent",
                    hover_color=raised,
                    text_color=text_color,
                    font=("Segoe UI", 12),
                    height=28,
                    corner_radius=5,
                    command=lambda p=path: toggle_folder(p)
                )
                btn.pack(fill="x", padx=padding, pady=1)
                bind_right_click(btn,path)
                if expanded:
                    add_entries(path, depth + 1)

            elif os.path.isfile(path):
                is_active = os.path.normcase(os.path.abspath(path)) == active_path
                btn = ctk.CTkButton(
                    file_list,
                    text=name,
                    anchor="w",
                    fg_color=raised if is_active else "transparent",
                    hover_color=raised,
                    text_color=text_color if is_active else "#b9c1ce",
                    font=("Segoe UI", 12, "bold") if is_active else ("Segoe UI", 12),
                    height=28,
                    corner_radius=5,
                    command=lambda p=path: open_file(p)
                )
                btn.pack(fill="x", padx=padding, pady=1)

                bind_right_click(btn, path)

    add_entries(current_folder)



themes = {
    "Dark": {
        "background": "#17191f", "panel": "#20232b", "raised": "#292d37", "muted": "#929aaa",
        "text": "#e3e7ee", "guide": "#343844", "space": "#343844", "tab": "#46516a", "accent": "#3478d4"
    },
    "Light": {
        "background": "#f5f6f8", "panel": "#e5e8ed", "raised": "#d5dae2", "muted": "#626b78",
        "text": "#20242b", "guide": "#c5ccd6", "space": "#d9dee6", "tab": "#c3d5ed", "accent": "#2768b2"
    },
    "Midnight": {
        "background": "#111827", "panel": "#1b2638", "raised": "#27364d", "muted": "#93a4bd",
        "text": "#e5edf7", "guide": "#30415b", "space": "#30415b", "tab": "#3b5274", "accent": "#5488d8"
    }
}


def apply_theme(name):
    global theme_name, background, panel, raised, muted, text_color
    global guide_color, space_color, tab_color, accent_color
    theme_name = name
    colors = themes[name]
    background = colors["background"]
    panel = colors["panel"]
    raised = colors["raised"]
    muted = colors["muted"]
    text_color = colors["text"]
    guide_color = colors["guide"]
    space_color = colors["space"]
    tab_color = colors["tab"]
    accent_color = colors["accent"]
    ctk.set_appearance_mode("light" if name == "Light" else "dark")
    app.configure(fg_color=background)
    toolbar.configure(fg_color=panel)
    status.configure(fg_color=panel, text_color=muted)
    output_panel.configure(fg_color=panel)
    sidebar.configure(fg_color=panel)
    file_list.configure(scrollbar_button_color=raised, scrollbar_button_hover_color=raised)
    editor_area.configure(fg_color=background)
    line_numbers.configure(bg=background)
    divider.configure(fg_color=raised)
    output_divider.configure(fg_color=raised)


    editor.configure(fg_color=background, text_color=text_color, scrollbar_button_color=raised, scrollbar_button_hover_color=raised)
    editor._textbox.configure(insertbackground=text_color)
    output_text.configure(fg_color=background, text_color=text_color)
    title_label.configure(text_color=text_color)
    breadcrumb.configure(text_color=muted)
    explorer_title.configure(text_color=muted)
    refresh_button.configure(text_color=text_color, hover_color=raised)
    new_file_button.configure(text_color=text_color, hover_color=raised)
    open_folder_button.configure(text_color=text_color, hover_color=raised)
    settings_button.configure(text_color=text_color, hover_color=raised)
    view_button.configure(text_color=text_color, hover_color=raised)
    run_button.configure(fg_color=accent_color, hover_color=raised)
    output_title.configure(text_color=muted)
    output_close_button.configure(text_color=muted, hover_color=raised)
    editor.tag_config("current_line", background=raised)
    editor.tag_config("whitespace_space", background=space_color)
    editor.tag_config("whitespace_tab", background=tab_color, underline=True)
    editor.tag_config("syntax_keyword", foreground="#c678dd" if name != "Light" else "#8b3fb0")
    editor.tag_config("syntax_string", foreground="#98c379" if name != "Light" else "#327a38")
    editor.tag_config("syntax_comment", foreground=muted)
    editor.tag_config("syntax_number", foreground="#d19a66" if name != "Light" else "#a85d19")
    editor.tag_config("syntax_definition", foreground=accent_color)
    editor.tag_config("syntax_tag", foreground="#e06c75" if name != "Light" else "#b73543")
    editor.tag_config("syntax_attribute", foreground="#d19a66" if name != "Light" else "#a85d19")
    if "settings_window" in globals() and settings_window.winfo_exists():
        settings_window.configure(fg_color=panel)
    load_files()
    update_code_view()


def set_font_size(value):
    global font_size
    font_size = max(5, min(int(value), 40))
    editor.configure(font=("monospace", font_size))
    line_numbers.configure(width=max(48, font_size * 3 + 6))
    set_tab_width(tab_width)
    update_line_numbers()


def set_tab_width(value):
    global tab_width
    tab_width = int(value)
    space_width = tkfont.Font(root=app, font=editor._textbox.cget("font")).measure(" ")
    editor._textbox.configure(tabs=(space_width * tab_width,))
    update_line_numbers()


def open_settings():
    global settings_window
    if "settings_window" in globals() and settings_window.winfo_exists():
        settings_window.lift()
        return
    settings_window = ctk.CTkToplevel(app)
    settings_window.title("Editor Settings")
    settings_window.geometry("300x245")
    settings_window.resizable(False, False)
    settings_window.configure(fg_color=panel)
    ctk.CTkLabel(settings_window, text="Theme", anchor="w").pack(fill="x", padx=20, pady=(18, 4))
    theme_menu = ctk.CTkOptionMenu(settings_window, values=list(themes), command=apply_theme)
    theme_menu.set(theme_name)
    theme_menu.pack(fill="x", padx=20)
    ctk.CTkLabel(settings_window, text="Font size", anchor="w").pack(fill="x", padx=20, pady=(12, 4))
    font_menu = ctk.CTkOptionMenu(settings_window, values=[str(size) for size in range(8, 41, 2)], command=set_font_size)
    font_menu.set(str(max(8, min(40, font_size - font_size % 2))))
    font_menu.pack(fill="x", padx=20)
    ctk.CTkLabel(settings_window, text="Tab width", anchor="w").pack(fill="x", padx=20, pady=(12, 4))
    tab_menu = ctk.CTkOptionMenu(settings_window, values=["2", "4", "8"], command=set_tab_width)
    tab_menu.set(str(tab_width))
    tab_menu.pack(fill="x", padx=20)


def show_view_menu():
    menu = Menu(app, tearoff=0)
    menu.add_checkbutton(label="Indent guides", variable=show_guides_var, command=toggle_guides)
    menu.add_checkbutton(label="Show whitespace", variable=show_whitespace_var, command=toggle_whitespace)
    menu.add_separator()
    menu.add_command(label="Go to Line  Ctrl+G", command=go_to_line)
    menu.add_separator()
    menu.add_command(label="Fold all", command=fold_all)
    menu.add_command(label="Unfold all", command=unfold_all)
    try:
        menu.tk_popup(view_button.winfo_rootx(), view_button.winfo_rooty() + view_button.winfo_height())
    finally:
        menu.grab_release()


def toggle_guides():
    global show_guides
    show_guides = show_guides_var.get()
    update_line_numbers()


def toggle_whitespace():
    global show_whitespace
    show_whitespace = show_whitespace_var.get()
    update_whitespace()


def create_file():
    new_file = ctk.CTkInputDialog(text="File name:",title='New File').get_input()

    if not new_file or not new_file.strip():
        return
    
    path = os.path.join(current_folder,new_file.strip())

    if not os.path.exists(path):
        open(path,"w").close()


    load_files()
    open_file(path)



def create_folder():
    new_folder = ctk.CTkInputDialog(text="Folder name:",title="New folder").get_input()

    if not new_folder or not new_folder.strip():
        return

    path = os.path.join(current_folder,new_folder.strip())

    if os.path.exists(path):
        messagebox.showerror("error","That name already exists")
        return

    try:
        os.makedirs(path)
    except OSError as e:
        messagebox.showerror("Error",f"Cound not create folder :( {e}")
        return

    load_files()


def open_folder():
    global current_folder
    folder_path = filedialog.askdirectory()

    if not folder_path:
        return

    

    current_folder = folder_path
    expanded_folders.clear()

    load_files()

    

def refresh_explorer():

    load_files()



def rename_item(path):
    current_name = os.path.basename(path)
    new_name = ctk.CTkInputDialog(text="New Name:",title="Rename").get_input()

    if current_name == new_name:
        return

    if  not new_name or not new_name.strip():
        return

    
    new_path = os.path.join(os.path.dirname(path),new_name)

    if os.path.exists(new_path):
        messagebox.showerror("error","Path already exists")
        return

    

    if save_job is not None:
        app.after_cancel(save_job)
        do_autosave()

    try:
        os.rename(path, new_path)
    except OSError as e:
        messagebox.showerror("Error", f"Could not rename: {e}")
        return

    if os.path.abspath(ed.filename) == os.path.abspath(path):
        ed.filename = os.path.abspath(new_path)
        update_status()

    load_files() 



def delete_item(path):
    global ed ,save_job
    delete_path = os.path.basename(path)
    mes = messagebox.askyesno("Confirm",f"Are you sure? You wanna delete {delete_path}")

    if not mes:
        return

    is_active = os.path.normcase(os.path.abspath(path)) == os.path.normcase(os.path.abspath(ed.filename))
    
    if is_active and save_job is not None:
        app.after_cancel(save_job)
        save_job = None

    if os.path.normcase(os.path.abspath(path)) == ed.filename and save_job is not None:
        app.after_cancel(save_job)
        save_job = None

    try:
        if os.path.isdir(path):
            shutil.rmtree(path)
        else:
            os.remove(path)
    except OSError as e:
        messagebox.showerror("error",f"Can't delete that :( {e}")
        return


    if is_active:
        ed = Editor("Untitled.txt")
        render()

    expanded_folders.discard(path)
    load_files()
    














def run(fn, *args):
    sync()
    fn(*args)
    render()
    if ed.dirty:
        schedule_autosave()
    return "break"


def copy(cut=False):
    if editor.tag_ranges("sel"):
        run(ed.cut if cut else ed.copy)
        app.clipboard_clear()
        app.clipboard_append(ed.clipboard)
    return "break"


def paste(event):
    try:
        ed.clipboard = app.clipboard_get().replace("\r\n", "\n")
    except TclError:
        return "break"
    return run(ed.paste)


def select_all(event):
    editor.tag_add("sel", "1.0", "end-1c")
    editor.mark_set("insert", "end-1c")
    sync()
    return "break"


def go_to_line(event=None):
    value = ctk.CTkInputDialog(text="Line number:", title="Go to Line").get_input()
    if value is None:
        return "break"
    try:
        row = int(value)
    except ValueError:
        return "break"
    line_count = int(editor.index("end-1c").split(".")[0])
    if row < 1 or row > line_count:
        return "break"
    for start, end in fold_blocks_map.items():
        if start < row <= end:
            folded_lines.discard(start)
    update_fold_blocks()
    editor.mark_set("insert", f"{row}.0")
    editor.see("insert")
    editor.focus_set()
    sync()
    return "break"


editor.bind("<Control-s>", lambda e: run(ed.save))
editor.bind("<Control-g>", go_to_line)
editor.bind("<<Undo>>", lambda e: run(ed.undo))
editor.bind("<<Redo>>", lambda e: run(ed.redo))
editor.bind("<Control-y>", lambda e: run(ed.redo))
editor.bind("<Control-a>", select_all)
editor.bind("<<SelectAll>>", select_all)
editor.bind("<<Copy>>", lambda e: copy())
editor.bind("<<Cut>>", lambda e: copy(cut=True))
editor.bind("<<Paste>>", paste)
editor.bind("<Return>", lambda e: run(ed.newline))
editor.bind("<BackSpace>", lambda e: run(ed.backspace))
editor.bind("<Delete>", lambda e: run(ed.delete))
editor.bind("<Tab>", lambda e: run(ed.insert_tab, tab_width))

PAIRS = {
    "(":")",
    "{":"}",
    "[":"]",
    '"' :'"',
    "'":"'"
}



def insert_pair(ch):
    ed.insert_char(ch)
    ed.insert_char(PAIRS[ch])
    ed.cursor_x -= 1






def on_key(event):
    if not (event.state & 0x4) and len(event.char) == 1 and event.char.isprintable():
        if event.char in PAIRS:
            return run(insert_pair,event.char)
        return run(ed.insert_char, event.char)
    app.after_idle(sync)


def editor_zoom_shortcut(event):
    result = zoom_shortcut(event)
    if result is not None:
        return result
    return on_key(event)


editor.bind("<Control-KeyPress>", editor_zoom_shortcut, add="+")
editor.bind("<Key>", on_key)
editor.bind("<Button-1>", lambda e: app.after_idle(sync))
editor.bind("<ButtonRelease-1>", sync)
editor.bind("<<Selection>>", sync)
editor.bind("<<Modified>>", sync)


def do_autosave():
    global save_job
    save_job = None
    sync()
    if ed.dirty:
        ed.save()
        update_status()



def schedule_autosave():
    global save_job
    if save_job is not None:
        app.after_cancel(save_job)


    save_job = app.after(1000,do_autosave)


def on_close():
    global save_job
    sync()
    if save_job is not None:
        app.after_cancel(save_job)
        save_job = None
    if ed.dirty:
        try:
            ed.save()
        except (OSError, UnicodeError) as e:
            messagebox.showerror("Save failed", str(e))
            return
    app.destroy()


app.protocol("WM_DELETE_WINDOW", on_close)
render()
load_files()
editor.focus_set()
app.mainloop()
