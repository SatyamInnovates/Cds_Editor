# Cds Editor

Cds_Editor is a lighweight , VS Code-inspired code editor build from scratch in Python.

<img width="1903" height="986" alt="image" src="https://github.com/user-attachments/assets/02eb0ee9-892b-4942-9540-08c066da9d9e" />


## What is it?

> Cds Editor is a desktop code editor with a custom text-editing engine (engine.py) and a modern GUI (gui.py). It includes the core features you need for everyday coding:

> - Syntax Highlighting for Python, JavaScript, C/C++, HTML, CSS, JSON, and more
> - File Explorer with a resizable sidebar, folder tree, and right-click rename/delete
> - Editor Tabs for switching between open files
> - Advanced Terminal
> - Code Folding & Line Numbers with indent guides and whitespace visualization
> - Themes & Settings (Dark, Light, and Midnight themes, font zoom, and tab width)
> - Autosave and keyboard shortcuts (Ctrl+S, Ctrl+G, Ctrl+Z/Y, Ctrl+ `)

## Why i made it

We all have been using editors everytime so i wanna see how editors really work internally.

## Tech Stack

- Python 3
- CustomTkinter & Tkinter (GUI and layout)
- Standard Library (ptk, threading, queue, os, re, shlex, shutil)

## Where to install?

Go the github release : https://github.com/SatyamInnovates/Cds_Editor/releases/tag/v1.0.0

download the CDS-Editor-linux-x86_64.tar.gz file and extract it

then run the Executable file

## How to Run Locally

Clone the repository

```bash
git clone git@github.com:SatyamInnovates/Cds_Editor.git
cd Cds_Editor
```

Install dependencies

```bash
pip install ir requirements.txt
```

Run the editor

```bash
python gui.py
```

### ___ Use terminal mode too ___

```bash
python main.py "path_of_the_file"
```

**Note:** When you open a folder from editor be sure to open the folder while choosing , just choosing the folder won't open it
