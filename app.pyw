"""Start Quick Capture directly as a standalone desktop application."""
import argparse
from pathlib import Path
import tkinter as tk
from tkinter import messagebox

from apps.capture.app import APP
from hos.icons import bitmap
from hos.shell import Context, caption, configure
from hos.theme import ACCENT, BG, MONO, MUTED, SURFACE, WARNING

BASE = Path(__file__).resolve().parent


def build_window(root, workspace):
    root.title(APP.title)
    root.iconphoto(True, bitmap(root, APP.icon, 48, ACCENT), bitmap(root, APP.icon, 24, ACCENT))
    root.configure(bg=BG)
    root.geometry('1050x670')
    root.minsize(780, 540)
    configure(root)
    status_line = caption(root, 'Local workspace', 9, MUTED, SURFACE, family=MONO,
                          anchor='w', padx=18, pady=7)
    status_line.pack(fill='x', side='bottom')

    def status(text, error=False):
        status_line.configure(text=text, fg=WARNING if error else MUTED)

    app = APP.factory(root, Context(workspace / APP.id, status, lambda: None))
    app.pack(fill='both', expand=True)

    def close():
        can_close = getattr(app, 'can_close', None)
        if can_close and not can_close():
            return
        on_close = getattr(app, 'on_close', None)
        if on_close:
            on_close()
        root.destroy()

    root.protocol('WM_DELETE_WINDOW', close)
    if show_status := getattr(app, 'show_status', None):
        show_status()
    return app


def main(argv=None):
    parser = argparse.ArgumentParser(description='Run Quick Capture.')
    parser.add_argument('--workspace', type=Path, default=BASE / 'storage',
                        help='Explicit workspace parent folder, default: local storage.')
    args = parser.parse_args(argv)
    root = tk.Tk()
    try:
        build_window(root, args.workspace.expanduser().resolve())
    except Exception as exc:
        root.withdraw()
        try:
            messagebox.showerror(APP.title, str(exc), parent=root)
        finally:
            root.destroy()
        return 1
    root.mainloop()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
