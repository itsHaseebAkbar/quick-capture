"""Quick Capture: a local inbox for links and notes."""
import tkinter as tk
from tkinter import messagebox, ttk

from hos.shell import AppSpec, button, caption, hover_rows
from hos.theme import BG, BORDER, BODY, FIELD, INK, INPUT_BORDER, MUTED, SELECT, SURFACE, WARNING
from .store import add_capture, load_captures, set_capture_deleted, update_capture


class Capture(tk.Frame):
    def __init__(self, parent, ctx):
        super().__init__(parent, bg=BG)
        self.ctx = ctx
        self.library = ctx.data.with_name('writing-studio')
        self.items = {}
        self.in_trash = False
        self.edit_id = None
        self.new_values = ('', '', '')

        content = tk.Frame(self, bg=BG, padx=25, pady=17)
        content.pack(fill='both', expand=True)
        caption(content, 'Quick Capture', 26, INK, bold=True).pack(anchor='w')
        caption(content, 'Save links and notes locally. Share a workspace with Writing Studio to use them in scripts.',
                10, MUTED, anchor='w', justify='left').pack(fill='x', pady=(3, 13))

        panels = tk.Frame(content, bg=BG)
        panels.pack(fill='both', expand=True)
        panels.grid_columnconfigure(0, weight=4, uniform='capture')
        panels.grid_columnconfigure(1, weight=5, uniform='capture')
        panels.grid_rowconfigure(0, weight=1)
        self.form = form = self._panel(panels)
        form.grid(row=0, column=0, sticky='nsew', padx=(0, 12))
        self.inbox = inbox = self._panel(panels)
        inbox.grid(row=0, column=1, sticky='nsew')

        self.form_title = caption(form, 'New capture', 16, INK, SURFACE, bold=True)
        self.form_title.pack(anchor='w')
        self.title_field = self._entry(form, 'Title', top=9)
        self.url_field = self._entry(form, 'Link (optional)')
        caption(form, 'Note (optional)', 10, INK, SURFACE).pack(anchor='w', pady=(8, 3))
        self.note_field = self._text(form, height=3)
        self.note_field.pack(fill='x')
        self.form_actions = tk.Frame(form, bg=SURFACE)
        self.form_actions.pack(fill='x', pady=(10, 0))
        self.save_button = button(self.form_actions, 'Save capture', self.save_capture, primary=True, text_only=True)
        self.save_button.pack(side='left')
        self.cancel_button = button(self.form_actions, 'Cancel', self.cancel_edit, text_only=True)
        self.feedback = caption(form, '', 9, MUTED, SURFACE, anchor='w', justify='left', wraplength=250)
        self.feedback.pack(fill='x', pady=(5, 0))
        form.bind('<Configure>', lambda e: self.feedback.configure(wraplength=max(100, e.width - 27)))
        for field in (self.title_field, self.url_field, self.note_field):
            field.bind('<Control-Return>', self._save_shortcut)
        for widget in (self.title_field, self.url_field, self.note_field, self.save_button, self.cancel_button):
            widget.bind('<Escape>', self._cancel_shortcut)

        header = tk.Frame(inbox, bg=SURFACE)
        header.pack(fill='x')
        self.inbox_title = caption(header, 'Saved captures', 16, INK, SURFACE, bold=True)
        self.inbox_title.pack(side='left')
        self.mode_button = button(header, 'View Trash', self.toggle_trash, text_only=True)
        self.mode_button.pack(side='right')
        self.count_label = caption(inbox, '', 9, MUTED, SURFACE)
        self.count_label.pack(anchor='w', pady=(2, 7))
        listing = tk.Frame(inbox, bg=SURFACE)
        listing.pack(fill='both', expand=True)
        self.listing = ttk.Treeview(listing, show='tree', selectmode='browse', height=4,
                                    style='Desk.Treeview', takefocus=True)
        self.listing.column('#0', stretch=True, width=160, minwidth=1)
        scroll = ttk.Scrollbar(listing, orient='vertical', command=self.listing.yview)
        self.listing.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right', fill='y')
        self.listing.pack(side='left', fill='both', expand=True)
        hover_rows(self.listing)
        self.listing.bind('<<TreeviewSelect>>', self.show_item)
        self.listing.bind('<Return>', self._edit_shortcut)
        self.listing.bind('<Escape>', self._cancel_shortcut)

        self.inbox_actions = tk.Frame(inbox, bg=SURFACE)
        self.inbox_actions.pack(fill='x', pady=(8, 0))
        self.edit_button = button(self.inbox_actions, 'Edit', self.begin_edit, text_only=True)
        self.delete_button = button(self.inbox_actions, 'Move to Trash', self.trash_item, text_only=True)
        self.restore_button = button(self.inbox_actions, 'Restore', self.restore_item, text_only=True)
        self.action_feedback = caption(inbox, '', 9, MUTED, SURFACE, anchor='w', justify='left', wraplength=250)
        self.action_feedback.pack(fill='x', pady=(5, 0))
        inbox.bind('<Configure>', lambda e: self.action_feedback.configure(wraplength=max(100, e.width - 27)))

        self.preview = self._text(inbox, height=3)
        self.preview.configure(state='disabled')
        self.preview.pack(fill='x', pady=(5, 0))
        self._render_mode()

    @staticmethod
    def _panel(parent):
        return tk.Frame(parent, bg=SURFACE, padx=12, pady=11,
                        highlightthickness=1, highlightbackground=BORDER)

    @staticmethod
    def _entry(parent, label, top=8):
        caption(parent, label, 10, INK, SURFACE).pack(anchor='w', pady=(top, 3))
        widget = ttk.Entry(parent)
        widget.pack(fill='x')
        return widget

    @staticmethod
    def _text(parent, *, height):
        widget = tk.Text(parent, height=height, wrap='word', bg=FIELD, fg=INK,
                         font=(BODY, 10), selectbackground=SELECT, selectforeground=INK,
                         insertbackground=INK, relief='flat', bd=0, padx=6, pady=4,
                         highlightthickness=1, highlightbackground=INPUT_BORDER,
                         highlightcolor=INK, takefocus=True)

        def focus(event, reverse=False):
            target = event.widget.tk_focusPrev() if reverse else event.widget.tk_focusNext()
            if target is not None:
                target.focus_set()
            return 'break'

        widget.bind('<Tab>', focus)
        widget.bind('<Shift-Tab>', lambda e: focus(e, True))
        widget.bind('<ISO_Left_Tab>', lambda e: focus(e, True))
        return widget

    def show_status(self):
        self.refresh()
        target = self.listing if self.in_trash else self.title_field
        target.focus_set()

    def _render_mode(self):
        for control in (self.edit_button, self.delete_button, self.restore_button):
            control.pack_forget()
        if self.in_trash:
            self.form.grid_remove()
            self.inbox.grid_configure(column=0, columnspan=2)
            self.inbox_title.configure(text='Trash')
            self.mode_button.configure(text='Back to captures')
            self.restore_button.pack(side='left')
        else:
            self.inbox.grid_configure(column=1, columnspan=1)
            self.form.grid()
            self.inbox_title.configure(text='Saved captures')
            self.mode_button.configure(text='View Trash')
            self.edit_button.pack(side='left', padx=(0, 6))
            self.delete_button.pack(side='left')
        self._refresh_actions()

    def _refresh_actions(self):
        selected = self._selected() is not None and self.edit_id is None
        self.edit_button.configure(state='normal' if selected and not self.in_trash else 'disabled')
        self.delete_button.configure(state='normal' if selected and not self.in_trash else 'disabled')
        self.restore_button.configure(state='normal' if selected and self.in_trash else 'disabled')
        self.mode_button.configure(state='normal' if self.edit_id is None else 'disabled')

    def toggle_trash(self):
        if self.edit_id is not None:
            return
        self.in_trash = not self.in_trash
        self.action_feedback.configure(text='')
        self._render_mode()
        self.refresh()
        self.mode_button.focus_set()

    def refresh(self, selected=None):
        if selected is None:
            selected = next(iter(self.listing.selection()), None)
        self.listing.delete(*self.listing.get_children())
        self.items = {}
        try:
            rows = [row for row in load_captures(self.library)
                    if row.get('deleted', False) == self.in_trash]
        except (OSError, ValueError) as exc:
            self.count_label.configure(text='Could not load captures', fg=WARNING)
            self._preview(str(exc))
            self._refresh_actions()
            self.ctx.status('Could not load Quick Capture', True)
            return False
        for row in reversed(rows):
            key = row['id']
            self.items[key] = row
            self.listing.insert('', 'end', iid=key, text=row['title'])
        count = len(rows)
        if self.in_trash:
            text = f'{count} in Trash' if count else 'Trash is empty'
        else:
            text = f'{count} saved' if count else 'Nothing saved yet'
        self.count_label.configure(text=text, fg=MUTED)
        if selected in self.items:
            self.listing.selection_set(selected)
            self.listing.focus(selected)
            self.listing.see(selected)
        elif self.items:
            self.listing.focus(next(iter(self.items)))
        self.show_item()
        self.ctx.status('Quick Capture / local only')
        return True

    def _preview(self, text):
        self.preview.configure(state='normal')
        self.preview.delete('1.0', 'end')
        self.preview.insert('1.0', text)
        self.preview.configure(state='disabled')

    def _selected(self):
        key = next(iter(self.listing.selection()), None)
        return self.items.get(key)

    def show_item(self, _event=None):
        row = self._selected()
        if row:
            self._preview('\n\n'.join(value for value in (row['url'], row['notes']) if value)
                          or 'This capture only has a title.')
        else:
            self._preview('Select a capture to read its link and note.' if self.items else '')
        self._refresh_actions()

    def _values(self):
        return self.title_field.get(), self.url_field.get(), self.note_field.get('1.0', 'end-1c')

    def _put_values(self, values):
        for field, value in zip((self.title_field, self.url_field), values):
            field.delete(0, 'end')
            field.insert(0, value)
        self.note_field.delete('1.0', 'end')
        self.note_field.insert('1.0', values[2])

    def _save_shortcut(self, _event):
        self.save_capture()
        return 'break'

    def _edit_shortcut(self, _event):
        if not self.in_trash:
            self.begin_edit()
            return 'break'

    def _cancel_shortcut(self, _event):
        if self.edit_id is not None:
            self.cancel_edit()
            return 'break'

    def begin_edit(self):
        row = self._selected()
        if row is None or self.in_trash or self.edit_id is not None:
            return
        self.new_values = self._values()
        self.edit_id = row['id']
        self._put_values((row['title'], row['url'], row['notes']))
        self.form_title.configure(text='Edit capture')
        self.save_button.configure(text='Save changes')
        self.cancel_button.pack(side='left', padx=(6, 0))
        self.feedback.configure(text='')
        self.action_feedback.configure(text='')
        self._refresh_actions()
        self.title_field.focus_set()

    def _end_edit(self):
        self.edit_id = None
        self._put_values(self.new_values)
        self.new_values = ('', '', '')
        self.form_title.configure(text='New capture')
        self.save_button.configure(text='Save capture')
        self.cancel_button.pack_forget()
        self._refresh_actions()

    def cancel_edit(self):
        if self.edit_id is None:
            return
        ident = self.edit_id
        self._end_edit()
        self.feedback.configure(text='')
        self.refresh(ident)
        self.listing.focus_set()

    def save_capture(self):
        if self.in_trash:
            return
        title, url, notes = self._values()
        if not title.strip():
            self.feedback.configure(text='Enter a title to save this capture.', fg=WARNING)
            self.title_field.focus_set()
            return
        ident = self.edit_id
        try:
            if ident is None:
                result = add_capture(self.library, title, url, notes)
            else:
                update_capture(self.library, ident, title, url, notes)
        except (OSError, ValueError) as exc:
            self.feedback.configure(text=str(exc), fg=WARNING)
            self.ctx.status('Capture not saved', True)
            return
        if ident is None:
            self._put_values(('', '', ''))
            self.feedback.configure(text='Saved locally.', fg=MUTED)
            self.refresh(result['id'])
            self.title_field.focus_set()
        else:
            self._end_edit()
            self.feedback.configure(text='')
            self.refresh(ident)
            self.action_feedback.configure(text='Changes saved locally.', fg=MUTED)
            self.listing.focus_set()

    def trash_item(self):
        row = self._selected()
        if row is None or self.in_trash or self.edit_id is not None:
            return
        if messagebox.askyesno('Move to Trash', f'Move "{row["title"]}" to Trash?\n\nYou can restore it later.',
                               parent=self, default=messagebox.NO):
            self._set_deleted(row, True)

    def restore_item(self):
        row = self._selected()
        if row is not None and self.in_trash:
            self._set_deleted(row, False)

    def _set_deleted(self, row, deleted):
        try:
            set_capture_deleted(self.library, row['id'], deleted=deleted)
        except (OSError, ValueError) as exc:
            self.action_feedback.configure(text=str(exc), fg=WARNING)
            self.ctx.status('Capture was not moved', True)
            return
        self.refresh()
        self.action_feedback.configure(text='Moved to Trash.' if deleted else 'Restored to saved captures.',
                                       fg=MUTED)
        if self.items:
            ident = next(iter(self.items))
            self.listing.selection_set(ident)
            self.listing.focus(ident)
            self.listing.focus_set()
        else:
            self.mode_button.focus_set()


APP = AppSpec('quick-capture', 'Quick Capture', 'Save links and notes for later.',
              'QC', Capture, 'notes')
