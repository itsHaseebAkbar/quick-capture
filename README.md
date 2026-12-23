# Quick Capture

**An offline inbox for the notes and links you want to come back to.** Save an idea, a reference, or a reminder without switching to a browser tab or signing in. Everything stays in a local JSON file on your computer.

## What you can do

- Save a title with an optional HTTP(S) link and note.
- Preview and edit captures, move them to Trash, or restore them later.
- Press **Ctrl+Enter** in the editor to save, **Enter** on a selected capture to edit, and **Esc** to cancel an edit.
- Optionally share a local workspace with Writing Studio and Research Desk so they can reuse your captures.

Quick Capture does not fetch webpage content, monitor your clipboard, or sync between devices. Sharing a workspace is optional and local.

## Quick start on Windows

1. Clone this repository or download its source and extract it.
2. Install **Python 3.13 for Windows**, including Tcl/Tk and the Python launcher, if you do not already have it. This repository does not include a Python runtime.
3. From PowerShell in the project folder, verify your Python installation and run the app:

~~~powershell
py -3.13 -m tkinter
py -3.13 -B app.pyw
~~~

Close the small Tk test window before running the second command. You can also double-click **Quick Capture.cmd** after installing Python. No `pip install` step is needed.

Try a sample capture: title **Read the field notes**, link **https://example.org/**, note **Check the methods section on page 4.**

## Storage and backups

By default, the app writes to `storage/writing-studio/captures.json` beside the application. For a manual backup, close Quick Capture and other apps using the same workspace, then copy that file to a private backup folder. Local storage and the optional portable runtime are excluded from Git. No existing workspace is loaded or copied automatically.

### Use alongside the other desktop apps

Launch Quick Capture, Writing Studio, and Research Desk with the same **explicit workspace parent folder**, not the `writing-studio` child folder. For example:

~~~powershell
py -3.13 -B app.pyw --workspace 'C:\Path\To\SharedWorkspace'
~~~

Quick Capture will use `<workspace>/writing-studio/captures.json`, which can be included in a Writing Studio workspace backup. Leave off the flag to keep each project’s default storage separate.

## Tests and issues

~~~powershell
py -3.13 -B -m unittest discover -s tests -v
~~~

The tests use temporary sample data inside the project. The desktop smoke test needs a Windows session with Tk available. When filing a bug, include your Windows and Python versions, the steps to reproduce, and what you expected. Use sample captures and redact private links or notes. Small fixes and focused regression tests are welcome.

## License and credit

Original concept by Haseeb Akbar. The application code is distributed under the [MIT License](LICENSE). Retain its copyright and permission notice when redistributing the code. If you build on Quick Capture, a link back is appreciated.

Bundled fonts retain their own licenses; see the notices in [assets/fonts](assets/fonts).
