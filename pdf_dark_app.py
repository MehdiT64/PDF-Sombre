"""PDF sombre: drop PDFs on the window, get a *_dark.pdf next to each one.

GTK4 / libadwaita front-end for ~/.local/bin/pdf-dark.
"""
import os
import re
import sys

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk  # noqa: E402

if (Gtk.get_major_version(), Gtk.get_minor_version()) < (4, 10) or \
        (Adw.get_major_version(), Adw.get_minor_version()) < (1, 4):
    sys.exit("PDF sombre needs GTK >= 4.10 and libadwaita >= 1.4 "
             "(Ubuntu 24.04+, Fedora 39+).")

APP_ID = "io.local.PdfDark"
CONVERTER = os.path.expanduser("~/.local/bin/pdf-dark")

CSS = """
.dropzone {
  border: 2px dashed alpha(currentColor, 0.25);
  border-radius: 18px;
  padding: 36px 18px;
  transition: all 150ms ease;
}
.dropzone:hover { background: alpha(currentColor, 0.04); }
.dropzone.drag-over {
  border-color: @accent_color;
  background: alpha(@accent_color, 0.12);
}
.dropzone image { color: alpha(currentColor, 0.55); }
.dropzone.drag-over image { color: @accent_color; }
"""


class FileRow(Adw.ActionRow):
    def __init__(self, window, src: Gio.File):
        super().__init__()
        self.window = window
        self.src = src
        self.set_title(GLib.markup_escape_text(src.get_basename() or "?"))
        self.set_subtitle("Conversion…")

        if hasattr(Adw, "Spinner"):                   # libadwaita >= 1.6
            self.spinner = Adw.Spinner()
        else:
            self.spinner = Gtk.Spinner(spinning=True)
        self.add_suffix(self.spinner)

    def start(self):
        path = self.src.get_path()
        if not path or not path.lower().endswith(".pdf"):
            return self.fail("Ce n'est pas un fichier PDF")
        if path.lower().endswith("_dark.pdf"):
            return self.fail("Ce PDF est déjà en version sombre")
        proc = Gio.Subprocess.new(
            [CONVERTER, "--force", path],
            Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_MERGE,
        )
        proc.communicate_utf8_async(None, None, self.on_done, proc)

    def on_done(self, proc, result, _data):
        try:
            _ok, out, _err = proc.communicate_utf8_finish(result)
        except GLib.Error as e:
            return self.fail(e.message)
        out = out or ""
        match = re.search(r"^ok\s+(.+?)\s+\((\d+) pages", out, re.M)
        if not proc.get_successful() or not match:
            last = [l for l in out.strip().splitlines() if l.strip()]
            msg = last[-1] if last else "Échec de la conversion"
            return self.fail(re.sub(r"^FAIL\s+\S+:\s*", "", msg))
        self.succeed(Gio.File.new_for_path(match.group(1)), int(match.group(2)))

    def clear_suffix(self):
        self.remove(self.spinner)

    def succeed(self, dst: Gio.File, pages: int):
        self.clear_suffix()
        self.set_subtitle(f"Prêt · {pages} pages")
        self.set_tooltip_text(dst.get_path())
        icon = Gtk.Image.new_from_icon_name("object-select-symbolic")
        icon.add_css_class("success")
        self.add_prefix(icon)

        folder = Gtk.Button(icon_name="folder-open-symbolic", valign=Gtk.Align.CENTER,
                            tooltip_text="Afficher dans le dossier")
        folder.add_css_class("flat")
        folder.connect("clicked", lambda *_: Gtk.FileLauncher.new(dst)
                       .open_containing_folder(self.window, None, None))
        self.add_suffix(folder)

        open_btn = Gtk.Button(label="Ouvrir", valign=Gtk.Align.CENTER)
        open_btn.add_css_class("suggested-action")
        open_btn.connect("clicked", lambda *_: Gtk.FileLauncher.new(dst)
                         .launch(self.window, None, None))
        self.add_suffix(open_btn)
        self.set_activatable_widget(open_btn)

    def fail(self, message: str):
        self.clear_suffix()
        self.set_subtitle(GLib.markup_escape_text(message))
        icon = Gtk.Image.new_from_icon_name("dialog-error-symbolic")
        icon.add_css_class("error")
        self.add_prefix(icon)


class Window(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="PDF sombre",
                         default_width=480, default_height=560)

        header = Adw.HeaderBar()
        clear = Gtk.Button(icon_name="edit-clear-all-symbolic", tooltip_text="Vider la liste")
        clear.connect("clicked", self.on_clear)
        header.pack_end(clear)

        # Drop zone
        icon = Gtk.Image.new_from_icon_name("document-open-symbolic")
        icon.set_pixel_size(56)
        title = Gtk.Label(label="Glisse tes PDF ici")
        title.add_css_class("title-2")
        hint = Gtk.Label(label="ou clique pour en choisir")
        hint.add_css_class("dim-label")
        self.zone = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.zone.add_css_class("dropzone")
        for w in (icon, title, hint):
            self.zone.append(w)
        self.zone.set_cursor(Gdk.Cursor.new_from_name("pointer", None))

        click = Gtk.GestureClick()
        click.connect("released", self.on_pick)
        self.zone.add_controller(click)

        # Results
        self.list = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        self.list.add_css_class("boxed-list")
        self.list.set_visible(False)

        note = Gtk.Label(label="Le PDF sombre est enregistré à côté de l'original "
                               "(nom_dark.pdf).", wrap=True, justify=Gtk.Justification.CENTER)
        note.add_css_class("caption")
        note.add_css_class("dim-label")

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18,
                      margin_top=12, margin_bottom=18, margin_start=18, margin_end=18)
        box.append(self.zone)
        box.append(self.list)
        box.append(note)

        clamp = Adw.Clamp(maximum_size=560, child=box)
        scroller = Gtk.ScrolledWindow(child=clamp, vexpand=True,
                                      hscrollbar_policy=Gtk.PolicyType.NEVER)
        view = Adw.ToolbarView(content=scroller)
        view.add_top_bar(header)
        self.set_content(view)

        # Drag and drop on the whole window
        drop = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY)
        drop.connect("enter", lambda *_: self.zone.add_css_class("drag-over") or Gdk.DragAction.COPY)
        drop.connect("leave", lambda *_: self.zone.remove_css_class("drag-over"))
        drop.connect("drop", self.on_drop)
        self.add_controller(drop)

    def convert(self, files):
        for f in files:
            row = FileRow(self, f)
            self.list.prepend(row)
            row.start()
        self.list.set_visible(self.list.get_first_child() is not None)

    def on_drop(self, _target, value, _x, _y):
        self.zone.remove_css_class("drag-over")
        self.convert(value.get_files())
        return True

    def on_pick(self, *_):
        pdf = Gtk.FileFilter(name="Documents PDF")
        pdf.add_mime_type("application/pdf")
        pdf.add_suffix("pdf")
        filters = Gio.ListStore.new(Gtk.FileFilter)
        filters.append(pdf)
        dialog = Gtk.FileDialog(title="Choisir des PDF", filters=filters, default_filter=pdf)
        dialog.open_multiple(self, None, self.on_picked)

    def on_picked(self, dialog, result):
        try:
            files = dialog.open_multiple_finish(result)
        except GLib.Error:
            return                                     # cancelled
        self.convert([files.get_item(i) for i in range(files.get_n_items())])

    def on_clear(self, *_):
        while (child := self.list.get_first_child()) is not None:
            self.list.remove(child)
        self.list.set_visible(False)


class App(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.HANDLES_OPEN)

    def do_startup(self):
        Adw.Application.do_startup(self)
        Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.FORCE_DARK)
        css = Gtk.CssProvider()
        if hasattr(css, "load_from_string"):           # GTK >= 4.12
            css.load_from_string(CSS)
        else:
            css.load_from_data(CSS, -1)
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    def window(self):
        win = self.get_active_window() or Window(self)
        win.present()
        return win

    def do_activate(self):
        self.window()

    def do_open(self, files, _n, _hint):
        self.window().convert(files)


if __name__ == "__main__":
    sys.exit(App().run(sys.argv))
