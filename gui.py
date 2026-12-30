import customtkinter as ctk
import os
from tkinter import TclError , filedialog,messagebox
import sys
from engine import Editor


ed = Editor(sys.argv[1] if len(sys.argv) > 1 else "Untitled.txt")

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

app = ctk.CTk()
app.title("Cds_Editor")
app.geometry("900x600")


toolbar = ctk.CTkFrame(app,height=40,corner_radius=0)
toolbar.pack(side="top" , fill="x")

status = ctk.CTkLabel(app,text="",anchor="w",padx=10)
status.pack(side="bottom",fill="x")


sidebar = ctk.CTkFrame(app,width=150,corner_radius=0,fg_color="#20242f")
sidebar.pack(side="left",fill="y")
sidebar.pack_propagate(False)
ctk.CTkLabel(sidebar,text="EXPLORER",anchor="w").pack(fill="x",padx=10,pady=8)

file_list = ctk.CTkScrollableFrame(sidebar, corner_radius=0, fg_color="transparent")


file_list.pack(fill="both", expand=True)


divider = ctk.CTkFrame(app,width=5,corner_radius=0,fg_color="#2b2d31",cursor="sb_h_double_arrow") 
divider.pack(side="left",fill="y")

def resize_sidebar(event):
    new_w = event.x_root - sidebar.winfo_rootx()
    new_width =  max(100,min(new_w , 400))
    sidebar.configure(width=new_width)

     
divider.bind("<B1-Motion>",resize_sidebar)   

editor = ctk.CTkTextbox(app,font=("Consolas",14),corner_radius=0)
editor.pack(fill="both",expand=True)


def update_status():
    star = "*" if ed.dirty else ""
    status.configure(text=f"{ed.filename}{star}  |  Ln {ed.cursor_y + 1}, Col {ed.cursor_x + 1}")


def position(index):
    row, col = map(int, editor.index(index).split("."))
    return row - 1, col


def sync(event=None):
    modified = editor.edit_modified()
    if modified:
        ed.save_state("edit", force=True)
        ed.lines = editor.get("1.0", "end-1c").split("\n")
        editor.edit_modified(False)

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


current_folder = os.path.dirname(os.path.abspath(ed.filename))
expanded_folders = set()

def open_file(path):
    global ed

    try:
        ed = Editor(path)
    except (OSError,UnicodeDecodeError):
        return
    render()


def toggle_folder(path):
    if path in expanded_folders:
        expanded_folders.remove(path)
    else:
        expanded_folders.add(path)
    load_files()


def load_files():
    for w in file_list.winfo_children():
        w.destroy()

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
                ctk.CTkButton(
                    file_list,
                    text=f"{'▾' if expanded else '▸'} {name}",
                    anchor="w",
                    fg_color="transparent",
                    hover_color="#2b2d31",
                    command=lambda p=path: toggle_folder(p)
                ).pack(fill="x", padx=padding, pady=1)
                if expanded:
                    add_entries(path, depth + 1)
            elif os.path.isfile(path):
                ctk.CTkButton(
                    file_list,
                    text=name,
                    anchor="w",
                    fg_color="transparent",
                    hover_color="#2b2d31",
                    command=lambda p=path: open_file(p)
                ).pack(fill="x", padx=padding, pady=1)

    add_entries(current_folder)



def run(fn, *args):
    sync()
    fn(*args)
    render()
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


editor.bind("<Control-s>", lambda e: run(ed.save))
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
editor.bind("<Tab>", lambda e: run(ed.insert_tab))


def on_key(event):
    if len(event.char) == 1 and event.char.isprintable():
        return run(ed.insert_char, event.char)
    app.after_idle(sync)


editor.bind("<Key>", on_key)
editor.bind("<Button-1>", lambda e: app.after_idle(sync))
editor.bind("<ButtonRelease-1>", sync)
editor.bind("<<Selection>>", sync)
editor.bind("<<Modified>>", sync)

render()
load_files()
editor.focus_set()
app.mainloop()
