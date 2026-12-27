# Quick Capture

**[Download Windows x64 .exe](https://github.com/itsHaseebAkbar/quick-capture/releases/latest/download/Quick-Capture.exe)** · [Release notes and checksums](https://github.com/itsHaseebAkbar/quick-capture/releases)

**A private Windows inbox for the notes and links you want to come back to.** Save an idea, a reference, or a reminder without switching to a browser tab or signing in. Everything stays in a local JSON file on your computer.

## Download for Windows

Get **Quick-Capture.exe** from the [GitHub Releases page](https://github.com/itsHaseebAkbar/quick-capture/releases). Download the Windows x64 executable into a folder you can write to and double-click it. The packaged app contains the Python runtime and Tk; consumers do not need Python, VS Code, or a build step.

## What you can do

- Save a title with an optional HTTP(S) link and note.
- Preview and edit captures, move them to Trash, or restore them later.
- Press **Ctrl+Enter** in the editor to save, **Enter** on a selected capture to edit, and **Esc** to cancel an edit.
- Optionally share a local workspace with Writing Studio and Research Desk so they can reuse your captures.

Quick Capture does not fetch webpage content, monitor your clipboard, or sync between devices. Sharing a workspace is optional and local.

Try a sample capture: title **Read the field notes**, link **https://example.org/**, note **Check the methods section on page 4.**

## Storage and backups

The Windows executable stores data in **Quick Capture Data** beside the executable if the location is writable, or in **%LOCALAPPDATA%\Quick Capture** otherwise. Within that workspace parent, your captures are stored in writing-studio/captures.json, supporting the same optional shared-workspace format as Writing Studio.

For a manual backup, close Quick Capture and other apps using the same workspace, then copy that JSON file to a private location. Keep your data folder when replacing the executable. No existing workspace is loaded or copied automatically. Private data and local build artifacts are excluded from Git.

### Optional shared workspace

To use the same captures in Writing Studio or Research Desk, launch each application with the same explicit workspace parent path. For example, in PowerShell:

~~~powershell
& '.\Quick-Capture.exe' --workspace 'C:\Path\To\SharedWorkspace'
~~~

Do not pass the writing-studio child; the apps add that part of the path themselves.

If you previously ran the source version and want to preserve its data, use the original project's storage folder as the explicit workspace parent. The executable will not move it.

## Development and tests

The clean source structure is:

- app.pyw — the direct Windows application entry point.
- quick_capture/ — capture interface, records, durable persistence, and native widgets.
- assets/ — the application icon and licensed fonts.
- tests/ — automated native and isolated workspace checks.

Developers can build or modify the app using Python 3.13 x64 for Windows with Tcl/Tk installed. This is not needed for consumers of the executable.

~~~powershell
py -3.13 -m tkinter
py -3.13 -B app.pyw
py -3.13 -B -m unittest discover -s tests -v
~~~

Close the Tk test window before launching the app. Source mode uses storage/ beside app.pyw by default. Tests use synthetic temporary data inside the project and need a Windows desktop session with Tk available.

When filing a bug, include your Windows version, the steps to reproduce, and what you expected. Use sample captures and redact private links or notes. Small fixes and focused regression tests are welcome.

## License

Original application code and documentation are available under the [MIT License](LICENSE). Anyone may use, copy, modify, distribute, or sell the original code without asking permission, provided the copyright and license notices are retained in copies or substantial portions. Created by Haseeb Akbar.

Bundled fonts remain under their own licenses; see [assets/fonts](assets/fonts).

### Rebuild the executable (developers only)

Use a dedicated Windows x64 Python 3.13 environment with Tk. Run:

```powershell
py -3.13 -m pip install --require-hashes --only-binary=:all: -r requirements-build.txt
py -3.13 -B build_windows.py
```

The build produces `dist/Quick-Capture.exe`, a SHA-256 file and third-party notices. The tag-triggered release workflow tests the source and the exact executable before publishing. The executable is unsigned; check the publisher, release checksum and your security software before opening.
