"""Direct Windows entry point for Quick Capture."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
import tkinter as tk
from tkinter import messagebox

from quick_capture.records import load_captures
from quick_capture.view import Capture
from quick_capture.widgets import Context, caption, configure
from quick_capture.theme import BG, MONO, MUTED, SURFACE, WARNING

SOURCE_ROOT = Path(__file__).resolve().parent
RESOURCE_ROOT = Path(getattr(sys, '_MEIPASS', SOURCE_ROOT))
TITLE = 'Quick Capture'


def default_workspace():
    """Use a separate writable app-data directory, never the extraction folder."""
    if not getattr(sys, 'frozen', False):
        return SOURCE_ROOT / 'storage'
    local = Path(sys.executable).resolve().parent / 'Quick Capture Data'
    try:
        # Probe the existing directory or its parent without creating a data
        # directory just to open the app.
        with tempfile.NamedTemporaryFile(dir=local if local.exists() else local.parent):
            pass
    except OSError:
        appdata = Path(os.environ.get('LOCALAPPDATA') or (Path.home() / 'AppData' / 'Local'))
        return appdata / 'Quick Capture'
    return local


def build_window(root, workspace):
    root.title(TITLE)
    root.iconbitmap(str(RESOURCE_ROOT / 'assets' / 'quick-capture.ico'))
    root.configure(bg=BG)
    root.geometry('1050x670')
    root.minsize(780, 540)
    configure(root)
    status_line = caption(root, 'Local workspace', 9, MUTED, SURFACE, family=MONO,
                          anchor='w', padx=18, pady=7)
    status_line.pack(fill='x', side='bottom')

    def status(text, error=False):
        status_line.configure(text=text, fg=WARNING if error else MUTED)

    app = Capture(root, Context(workspace / 'writing-studio', status))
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
    app.show_status()
    return app


def smoke_test(root, app, workspace):
    """Exercise the real desktop entry and persistence in a fresh test folder."""
    root.update()
    if root.title() != TITLE or not app.winfo_ismapped():
        raise RuntimeError('Quick Capture window was not displayed.')
    fonts = RESOURCE_ROOT / 'assets' / 'fonts'
    if not list(fonts.glob('*.ttf')) or not list(fonts.glob('*OFL.txt')):
        raise RuntimeError('Bundled font files or notices are missing.')
    storage = workspace / 'writing-studio'
    if load_captures(storage):
        raise RuntimeError('Smoke test requires a fresh workspace.')
    app._put_values(('Smoke test', 'https://example.org/', 'Synthetic note'))
    app.save_button.invoke()
    row, = load_captures(storage)
    ident = row['id']
    app.listing.selection_set(ident)
    app.begin_edit()
    app._put_values(('Edited test', '', 'Synthetic updated note'))
    app.save_button.invoke()
    app.listing.selection_set(ident)
    app._set_deleted(app._selected(), True)
    if not load_captures(storage)[0].get('deleted'):
        raise RuntimeError('Trash operation failed.')
    app.toggle_trash()
    app.listing.selection_set(ident)
    app.restore_item()
    row, = load_captures(storage)
    if row['id'] != ident or row['title'] != 'Edited test' or row.get('deleted'):
        raise RuntimeError('Restored capture did not match.')
    root.update()
    root.tk.call(root.protocol('WM_DELETE_WINDOW'))
    (workspace / 'smoke-result.json').write_text(
        json.dumps({'status': 'passed', 'app': TITLE, 'check': 'native GUI and save/edit/trash/restore'}),
        encoding='utf-8')


def main(argv=None):
    parser = argparse.ArgumentParser(description='Run Quick Capture.')
    parser.add_argument('--workspace', type=Path,
                        help='Explicit parent folder for local workspace data.')
    parser.add_argument('--smoke-test', action='store_true',
                        help='Run offline GUI checks in an explicitly supplied, empty workspace.')
    args = parser.parse_args(argv)
    if args.smoke_test and args.workspace is None:
        return 2
    workspace = (args.workspace or default_workspace()).expanduser().resolve()
    if args.smoke_test:
        if workspace.exists() and (not workspace.is_dir() or any(workspace.iterdir())):
            return 2
        workspace.mkdir(parents=True, exist_ok=True)
    root = None
    try:
        root = tk.Tk()
        app = build_window(root, workspace)
        if args.smoke_test:
            smoke_test(root, app, workspace)
        else:
            root.mainloop()
    except Exception as exc:
        if args.smoke_test:
            (workspace / 'smoke-error.txt').write_text(str(exc), encoding='utf-8')
        elif root is not None:
            root.withdraw()
            messagebox.showerror(TITLE, str(exc), parent=root)
        if root is not None:
            try:
                root.destroy()
            except tk.TclError:
                pass
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
