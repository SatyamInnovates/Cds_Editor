import customtkinter as ctk
import os
import subprocess
from tkinter import TclError , filedialog,Canvas,Menu,messagebox
import sys
from engine import Editor
from idlelib.colorizer import ColorDelegator
from idlelib.percolator import Percolator
import shutil


ed = Editor(sys.argv[1] if len(sys.argv) > 1 else "Untitled.txt")
save_job = None
font_size = 14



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

background = "#17191f"
panel = "#20232b"
raised = "#292d37"
muted = "#929aaa"
text_color = "#e3e7ee"

app.configure(fg_color=background)

toolbar = ctk.CTkFrame(app, height=46, corner_radius=0, fg_color=panel)
toolbar.pack(side="top", fill="x")
toolbar.pack_propagate(False)
ctk.CTkLabel(toolbar, text="CDS EDITOR", font=("Segoe UI", 13, "bold"), text_color=text_color).pack(side="left", padx=18)
ctk.CTkButton(toolbar, text="▶ Run", width=86, height=30, corner_radius=6, fg_color="#3478d4", hover_color="#2865b7", font=("Segoe UI", 12, "bold"), command=lambda: run_file()).pack(side="right", padx=12)

status = ctk.CTkLabel(app, text="", anchor="w", padx=12, height=30, fg_color=panel, text_color=muted, font=("Segoe UI", 11))
status.pack(side="bottom", fill="x")

output_panel = ctk.CTkFrame(app, height=190, corner_radius=0, fg_color=panel)
output_header = ctk.CTkFrame(output_panel, height=36, fg_color="transparent")
output_header.pack(fill="x", padx=12)
output_header.pack_propagate(False)
ctk.CTkLabel(output_header, text="OUTPUT", font=("Segoe UI", 10, "bold"), text_color=muted).pack(side="left")
ctk.CTkButton(output_header, text="×", width=28, height=26, corner_radius=5, fg_color="transparent", hover_color=raised, text_color=muted, command=lambda: toggle_output()).pack(side="right", pady=4)
output_text = ctk.CTkTextbox(output_panel, height=145, corner_radius=6, border_width=0, fg_color=background, text_color=text_color, font=("Consolas", 12), wrap="word")
output_text.pack(fill="both", expand=True, padx=10, pady=(0, 10))
output_text.configure(state="disabled")

sidebar = ctk.CTkFrame(app, width=220, corner_radius=0, fg_color=panel)
sidebar.pack(side="left", fill="y")
sidebar.pack_propagate(False)

header = ctk.CTkFrame(sidebar, height=42, fg_color="transparent")
header.pack(fill="x")
header.pack_propagate(False)

ctk.CTkLabel(header, text="EXPLORER", anchor="w", font=("Segoe UI", 11, "bold"), text_color=muted).pack(side="left", padx=14)


ctk.CTkButton(header,text="🔄",width=28,height=28,corner_radius=2,fg_color="transparent",hover_color=raised,text_color=text_color, font=("Segoe UI", 17), command=lambda: refresh_explorer()).pack(side="right", padx=6)
ctk.CTkButton(header, text="+", width=28, height=28, corner_radius=6, fg_color="transparent", hover_color=raised, text_color=text_color, font=("Segoe UI", 17), command=lambda: create_file()).pack(side="right", padx=8)
ctk.CTkButton(header,text="📂",width=28,height=28,corner_radius=4,fg_color="transparent",hover_color=raised,text_color=text_color, font=("Segoe UI", 17), command=lambda: open_folder()).pack(side="right", padx=6)

file_list = ctk.CTkScrollableFrame(sidebar, corner_radius=0, fg_color="transparent", scrollbar_button_color=raised, scrollbar_button_hover_color="#3a404d")
file_list.pack(fill="both", expand=True)


divider = ctk.CTkFrame(app, width=1, corner_radius=0, fg_color="#343844", cursor="sb_h_double_arrow")
divider.pack(side="left", fill="y")

def resize_sidebar(event):
    new_w = event.x_root - sidebar.winfo_rootx()
    new_width =  max(100,min(new_w , 400))
    sidebar.configure(width=new_width)

     
divider.bind("<B1-Motion>",resize_sidebar)   

editor_area = ctk.CTkFrame(app,corner_radius=0,fg_color=background)
editor_area.pack(fill="both",expand=True)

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

    i = editor._textbox.index("@0,0")

    while True:
        dline = editor._textbox.dlineinfo(i)
        if dline is None:
            break

        y = dline[1] + editor._textbox.winfo_y()

        linenum = i.split(".")[0]
        x = int(line_numbers.cget("width")) - 8
        line_numbers.create_text(x, y, anchor="ne", text=linenum, fill=muted, font=editor._textbox.cget("font"))

        i = editor._textbox.index(f"{i}+1line")


def on_scroll(*args):
    editor._y_scrollbar.set(*args)
    update_line_numbers()

editor._textbox.configure(yscrollcommand=on_scroll)
editor.bind("<Configure>",lambda e: update_line_numbers())

def toggle_output():
    if output_panel.winfo_manager():
        output_panel.pack_forget()
    else:
        output_panel.pack(side="bottom", fill="x")


def run_file():
    sync()
    ed.save()
    update_status()
    if not output_panel.winfo_manager():
        toggle_output()
    path = os.path.abspath(ed.filename)
    try:
        result = subprocess.run([sys.executable, path], cwd=os.path.dirname(path), capture_output=True, text=True, errors="replace")
        output = result.stdout + ("\n" if result.stdout and result.stderr and not result.stdout.endswith("\n") else "") + result.stderr
        if not output:
            output = f"Process finished with exit code {result.returncode}."
    except OSError as error:
        output = str(error)
    output_text.configure(state="normal")
    output_text.delete("1.0", "end")
    output_text.insert("1.0", output)
    output_text.configure(state="disabled")


def output_shortcut(event):
    toggle_output()
    return "break"


app.bind("<Control-grave>", output_shortcut)

cd = ColorDelegator()
for tag in cd.tagdefs.values():
    if tag:
        tag["background"] = ""



cd.tagdefs["DEFINITION"]["foreground"] = "#61afef"
Percolator(editor._textbox).insertfilter(cd)


def update_status():
    star = "*" if ed.dirty else ""
    status.configure(text=f"{ed.filename}{star}  |  Ln {ed.cursor_y + 1}, Col {ed.cursor_x + 1}")


def position(index):
    row, col = map(int, editor.index(index).split("."))
    return row - 1, col



def sync(event=None):
    modified = editor.edit_modified()
    if modified:
        update_line_numbers()
        schedule_autosave()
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
        highlight_current_line()
    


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
    update_line_numbers()
    highlight_current_line()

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
    render()
    load_files()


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
    # Control shortcuts can have a printable event.char (for example Ctrl+=).
    # Leave those events to their shortcut bindings instead of inserting them.
    if not (event.state & 0x4) and len(event.char) == 1 and event.char.isprintable():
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



















render()
load_files()
editor.focus_set()
app.mainloop()
