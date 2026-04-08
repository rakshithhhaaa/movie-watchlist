#!/usr/bin/env python3
"""
Howdy Manager – GTK4/libadwaita GUI for Howdy face authentication.
Requires: python3-gi, gir1.2-gtk-4.0, gir1.2-adw-1
"""

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, Gio, GLib, Gdk

import os, subprocess, configparser, threading, shutil

CONFIG_PATH = "/lib/security/howdy/config.ini"
SNAPSHOTS_DIR = "/lib/security/howdy/snapshots"
PAM_DIR = "/etc/pam.d"
PAM_LINE = "auth sufficient pam_python.so /lib/security/howdy/pam.py\n"
PAM_SERVICES = ["sudo", "login", "su", "gdm-password", "polkit-1", "kde", "lightdm", "sddm"]
APP_ID = "io.github.howdy.manager"

# ── Helpers ────────────────────────────────────────────────────────────────

def run_pkexec(*args):
    """Run a command with pkexec (polkit elevation)."""
    try:
        result = subprocess.run(
            ["pkexec"] + list(args),
            capture_output=True, text=True, timeout=30
        )
        return result.returncode == 0, result.stdout, result.stderr
    except Exception as e:
        return False, "", str(e)

def read_config():
    cfg = configparser.ConfigParser()
    try:
        raw = subprocess.run(
            ["pkexec", "cat", CONFIG_PATH],
            capture_output=True, text=True, timeout=10
        )
        cfg.read_string(raw.stdout)
    except Exception:
        pass
    return cfg

def write_config(cfg):
    import tempfile
    with tempfile.NamedTemporaryFile("w", suffix=".ini", delete=False) as f:
        cfg.write(f)
        tmp = f.name
    ok, _, err = run_pkexec("cp", tmp, CONFIG_PATH)
    os.unlink(tmp)
    return ok, err

def list_models(user=None):
    if user is None:
        user = os.environ.get("SUDO_USER") or os.environ.get("USER") or "root"
    ok, out, err = run_pkexec("howdy", "-U", user, "list")
    if not ok:
        return []
    lines = []
    for line in out.splitlines():
        line = line.strip()
        if line and not line.startswith("No face") and not line.startswith("Saved"):
            lines.append(line)
    return lines

def pam_has_howdy(service):
    path = os.path.join(PAM_DIR, service)
    if not os.path.exists(path):
        return False
    try:
        content = open(path).read()
        return "howdy" in content and not content.split("howdy")[0].rstrip().endswith("#")
    except Exception:
        return False

# ── CSS ────────────────────────────────────────────────────────────────────

CSS = b"""
.page-title { font-size: 18px; font-weight: 700; }
.section-label {
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 1px;
    text-transform: uppercase;
    color: alpha(@foreground_color, 0.55);
    padding: 4px 6px 2px;
}
.monospace { font-family: monospace; font-size: 12px; }
.terminal-box {
    background-color: #0e1117;
    color: #3dffa0;
    font-family: monospace;
    font-size: 12px;
    border-radius: 8px;
    padding: 10px;
}
.log-success { color: #3dffa0; }
.log-warn    { color: #f0a832; }
.log-error   { color: #ff5f6d; }
.log-info    { color: #5b9cf6; }
.status-active   { color: #3dffa0; font-weight: 700; }
.status-inactive { color: #ff5f6d; font-weight: 700; }
"""

# ── Main Window ────────────────────────────────────────────────────────────

class HowdyManager(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Howdy Manager")
        self.set_default_size(1000, 680)
        self.cfg = read_config()

        provider = Gtk.CssProvider()
        provider.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        # ── Split pane layout ──────────────────────────────────────────────
        self.split = Adw.NavigationSplitView()
        self.split.set_sidebar_width_fraction(0.22)

        # Sidebar
        sidebar_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        sidebar_box.set_size_request(200, -1)

        sidebar_scroll = Gtk.ScrolledWindow()
        sidebar_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        sidebar_scroll.set_vexpand(True)
        sidebar_scroll.set_child(sidebar_box)

        sidebar_page = Adw.NavigationPage(title="Howdy Manager")
        sidebar_header = Adw.HeaderBar()
        sidebar_header.set_show_end_title_buttons(False)
        sidebar_content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        sidebar_content.append(sidebar_header)
        sidebar_content.append(sidebar_scroll)
        sidebar_page.set_child(sidebar_content)
        self.split.set_sidebar(sidebar_page)

        # Content area
        self.content_stack = Gtk.Stack()
        self.content_stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self.content_stack.set_transition_duration(150)

        content_nav_page = Adw.NavigationPage(title="")
        self.content_header = Adw.HeaderBar()
        self.content_header.set_hexpand(True)
        content_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        content_box.append(self.content_header)
        content_box.append(self.content_stack)
        content_nav_page.set_child(content_box)
        self.split.set_content(content_nav_page)

        self.set_content(self.split)

        # Status badge in header
        self.status_label = Gtk.Label(label="● Active")
        self.status_label.add_css_class("status-active")
        self.content_header.pack_end(self.status_label)

        # Save button in header
        self.save_btn = Gtk.Button(label="Save")
        self.save_btn.add_css_class("suggested-action")
        self.save_btn.connect("clicked", self.on_save)
        self.save_btn.set_sensitive(False)
        self.content_header.pack_end(self.save_btn)

        # ── Build sidebar nav ──────────────────────────────────────────────
        self.nav_rows = []
        nav_items = [
            ("📊", "Dashboard",       "dashboard"),
            ("──", None,              None),
            ("◉",  "Enrolled Faces",  "models"),
            ("＋", "Add New Face",    "enroll"),
            ("──", None,              None),
            ("⚙",  "Core Settings",  "core"),
            ("◈",  "Video & Camera",  "video"),
            ("□",  "Snapshots",       "snapshots"),
            ("⌥",  "Debug",           "debug"),
            ("──", None,              None),
            ("⊕",  "PAM Integration", "pam"),
            ("≡",  "Auth Logs",       "logs"),
        ]
        self.list_box = Gtk.ListBox()
        self.list_box.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.list_box.add_css_class("navigation-sidebar")
        self.list_box.connect("row-selected", self.on_nav_select)
        sidebar_box.append(self.list_box)

        first_row = None
        for icon, label, page_id in nav_items:
            if label is None:
                sep = Gtk.Separator()
                sep.set_margin_top(4)
                sep.set_margin_bottom(4)
                sep.set_margin_start(8)
                sep.set_margin_end(8)
                row = Gtk.ListBoxRow()
                row.set_child(sep)
                row.set_selectable(False)
                row.set_activatable(False)
                self.list_box.append(row)
            else:
                hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
                hbox.set_margin_start(8)
                hbox.set_margin_end(8)
                hbox.set_margin_top(6)
                hbox.set_margin_bottom(6)
                icon_lbl = Gtk.Label(label=icon)
                icon_lbl.set_size_request(20, -1)
                text_lbl = Gtk.Label(label=label)
                text_lbl.set_xalign(0)
                hbox.append(icon_lbl)
                hbox.append(text_lbl)
                row = Gtk.ListBoxRow()
                row.set_child(hbox)
                row.page_id = page_id
                self.list_box.append(row)
                self.nav_rows.append(row)
                if first_row is None:
                    first_row = row

        # ── Build pages ────────────────────────────────────────────────────
        self.content_stack.add_named(self.build_dashboard(), "dashboard")
        self.content_stack.add_named(self.build_models(),    "models")
        self.content_stack.add_named(self.build_enroll(),    "enroll")
        self.content_stack.add_named(self.build_core(),      "core")
        self.content_stack.add_named(self.build_video(),     "video")
        self.content_stack.add_named(self.build_snapshots(), "snapshots")
        self.content_stack.add_named(self.build_debug(),     "debug")
        self.content_stack.add_named(self.build_pam(),       "pam")
        self.content_stack.add_named(self.build_logs(),      "logs")

        if first_row:
            self.list_box.select_row(first_row)

    # ── Nav ────────────────────────────────────────────────────────────────

    def on_nav_select(self, listbox, row):
        if row is None or not hasattr(row, "page_id"):
            return
        self.content_stack.set_visible_child_name(row.page_id)

    def show_page(self, page_id):
        self.content_stack.set_visible_child_name(page_id)
        for row in self.nav_rows:
            if row.page_id == page_id:
                self.list_box.select_row(row)
                break

    # ── Dirty / Save ───────────────────────────────────────────────────────

    def mark_dirty(self, *_):
        self.save_btn.set_sensitive(True)

    def on_save(self, *_):
        self.collect_config()
        ok, err = write_config(self.cfg)
        if ok:
            self.save_btn.set_sensitive(False)
            self.show_toast("Configuration saved.")
        else:
            self.show_toast(f"Save failed: {err}")

    def show_toast(self, msg):
        toast = Adw.Toast(title=msg)
        toast.set_timeout(3)
        # Find ToastOverlay or just print
        overlay = self.find_toast_overlay(self.get_content())
        if overlay:
            overlay.add_toast(toast)

    def find_toast_overlay(self, widget):
        if isinstance(widget, Adw.ToastOverlay):
            return widget
        if hasattr(widget, "get_child"):
            return self.find_toast_overlay(widget.get_child())
        return None

    # ── Page builders ──────────────────────────────────────────────────────

    def _scrolled_page(self, inner):
        """Wrap a box in a ScrolledWindow."""
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_vexpand(True)
        scroll.set_child(inner)
        return scroll

    def _page_box(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        box.set_margin_start(24)
        box.set_margin_end(24)
        box.set_margin_top(20)
        box.set_margin_bottom(24)
        return box

    def _section_label(self, text):
        lbl = Gtk.Label(label=text)
        lbl.set_xalign(0)
        lbl.add_css_class("section-label")
        lbl.set_margin_top(16)
        lbl.set_margin_bottom(4)
        return lbl

    def _preferences_group(self, title=None, description=None):
        grp = Adw.PreferencesGroup()
        if title:
            grp.set_title(title)
        if description:
            grp.set_description(description)
        grp.set_margin_bottom(16)
        return grp

    def _switch_row(self, title, subtitle, cfg_section, cfg_key, default=False):
        row = Adw.SwitchRow()
        row.set_title(title)
        row.set_subtitle(subtitle)
        val = self.cfg.get(cfg_section, cfg_key, fallback=str(default)).strip().lower()
        row.set_active(val == "true")
        row.connect("notify::active", self.mark_dirty)
        row._cfg_section = cfg_section
        row._cfg_key = cfg_key
        return row

    def _spin_row(self, title, subtitle, cfg_section, cfg_key, default, lo, hi, step=1):
        row = Adw.SpinRow.new_with_range(lo, hi, step)
        row.set_title(title)
        row.set_subtitle(subtitle)
        try:
            val = float(self.cfg.get(cfg_section, cfg_key, fallback=str(default)))
        except Exception:
            val = default
        row.set_value(val)
        row.connect("notify::value", self.mark_dirty)
        row._cfg_section = cfg_section
        row._cfg_key = cfg_key
        return row

    def _entry_row(self, title, cfg_section, cfg_key, default=""):
        row = Adw.EntryRow()
        row.set_title(title)
        val = self.cfg.get(cfg_section, cfg_key, fallback=default)
        row.set_text(val)
        row.connect("notify::text", self.mark_dirty)
        row._cfg_section = cfg_section
        row._cfg_key = cfg_key
        return row

    def _combo_row(self, title, subtitle, items, active_idx=0):
        row = Adw.ComboRow()
        row.set_title(title)
        row.set_subtitle(subtitle)
        model = Gtk.StringList.new(items)
        row.set_model(model)
        row.set_selected(active_idx)
        row.connect("notify::selected", self.mark_dirty)
        return row

    # ── DASHBOARD ──────────────────────────────────────────────────────────

    def build_dashboard(self):
        box = self._page_box()

        # Title
        title = Gtk.Label(label="Dashboard")
        title.add_css_class("page-title")
        title.set_xalign(0)
        title.set_margin_bottom(16)
        box.append(title)

        # Stat cards row
        stats_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        stats_box.set_margin_bottom(16)
        stats = [
            ("Enrolled Faces",   "2",   "accent"),
            ("PAM Services",     "3",   "blue"),
            ("Auth Today",       "14",  "warning"),
            ("Success Rate",     "98%", None),
        ]
        for label, val, color in stats:
            card = Adw.Bin()
            card.add_css_class("card")
            inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            inner.set_margin_top(14)
            inner.set_margin_bottom(14)
            inner.set_margin_start(16)
            inner.set_margin_end(16)
            v = Gtk.Label(label=val)
            v.add_css_class("title-1")
            if color:
                v.add_css_class(color)
            v.set_xalign(0)
            l = Gtk.Label(label=label)
            l.add_css_class("caption")
            l.add_css_class("dim-label")
            l.set_xalign(0)
            inner.append(v)
            inner.append(l)
            card.set_child(inner)
            card.set_hexpand(True)
            stats_box.append(card)
        box.append(stats_box)

        # Config summary
        grp = self._preferences_group("Current Configuration")
        grp.add(self._info_row("Status",        "Active" if not self.cfg.get("core","disabled",fallback="false").strip().lower()=="true" else "Disabled"))
        grp.add(self._info_row("Detection Model", "CNN" if self.cfg.get("core","use_cnn",fallback="false").strip().lower()=="true" else "HOG"))
        grp.add(self._info_row("Camera Device",  self.cfg.get("video","device_path",fallback="/dev/video0")))
        grp.add(self._info_row("Certainty",      self.cfg.get("video","certainty",fallback="3.5")))
        box.append(grp)

        # Quick actions
        grp2 = self._preferences_group("Quick Actions")
        actions = [
            ("Add Face Model",        "list-add-symbolic",          lambda *_: self.show_page("enroll")),
            ("Test Face Recognition", "camera-video-symbolic",      self.run_test),
            ("Open Config File",      "document-edit-symbolic",     self.open_config_file),
            ("Reload PAM",            "view-refresh-symbolic",      self.reload_pam),
        ]
        for label, icon, cb in actions:
            row = Adw.ActionRow()
            row.set_title(label)
            row.set_activatable(True)
            row.add_suffix(Gtk.Image.new_from_icon_name("go-next-symbolic"))
            row.connect("activated", cb)
            grp2.add(row)
        box.append(grp2)

        return self._scrolled_page(box)

    def _info_row(self, title, value):
        row = Adw.ActionRow()
        row.set_title(title)
        lbl = Gtk.Label(label=str(value))
        lbl.add_css_class("dim-label")
        row.add_suffix(lbl)
        return row

    # ── MODELS ─────────────────────────────────────────────────────────────

    def build_models(self):
        box = self._page_box()
        title = Gtk.Label(label="Enrolled Face Models")
        title.add_css_class("page-title")
        title.set_xalign(0)
        title.set_margin_bottom(16)
        box.append(title)

        info = Adw.Banner()
        info.set_title("Changes require root via pkexec.")
        info.set_revealed(True)
        info.set_margin_bottom(12)
        box.append(info)

        grp = self._preferences_group("Stored Models", "Face models for the current user.")
        self.models_grp = grp
        box.append(grp)

        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_box.set_halign(Gtk.Align.START)
        btn_box.set_margin_top(8)

        refresh_btn = Gtk.Button(label="Refresh")
        refresh_btn.add_css_class("pill")
        refresh_btn.connect("clicked", self.refresh_models)
        btn_box.append(refresh_btn)

        remove_all_btn = Gtk.Button(label="Remove All Models")
        remove_all_btn.add_css_class("pill")
        remove_all_btn.add_css_class("destructive-action")
        remove_all_btn.connect("clicked", self.remove_all_models)
        btn_box.append(remove_all_btn)
        box.append(btn_box)

        self.refresh_models()
        return self._scrolled_page(box)

    def refresh_models(self, *_):
        # Clear old rows
        while True:
            child = self.models_grp.get_first_child()
            if child is None:
                break
            self.models_grp.remove(child)

        lines = list_models()
        if not lines:
            row = Adw.ActionRow()
            row.set_title("No face models found")
            row.set_subtitle("Use 'Add New Face' to enroll.")
            self.models_grp.add(row)
            return

        for line in lines:
            row = Adw.ActionRow()
            row.set_title(line)
            del_btn = Gtk.Button(label="Remove")
            del_btn.add_css_class("destructive-action")
            del_btn.add_css_class("flat")
            del_btn.set_valign(Gtk.Align.CENTER)
            # extract id if present
            model_line = line
            del_btn.connect("clicked", lambda b, l=model_line: self.remove_model(l))
            row.add_suffix(del_btn)
            self.models_grp.add(row)

    def remove_model(self, line):
        # Extract numeric id from line like "0 - Initial model - added …"
        parts = line.split(" - ")
        if parts:
            try:
                model_id = int(parts[0].strip())
                user = os.environ.get("SUDO_USER") or os.environ.get("USER") or "root"
                run_pkexec("howdy", "-U", user, "remove", "-I", str(model_id))
                self.refresh_models()
                self.show_toast(f"Model {model_id} removed.")
            except ValueError:
                pass

    def remove_all_models(self, *_):
        user = os.environ.get("SUDO_USER") or os.environ.get("USER") or "root"
        run_pkexec("howdy", "-U", user, "clear")
        self.refresh_models()
        self.show_toast("All models removed.")

    # ── ENROLL ─────────────────────────────────────────────────────────────

    def build_enroll(self):
        box = self._page_box()
        title = Gtk.Label(label="Add New Face Model")
        title.add_css_class("page-title")
        title.set_xalign(0)
        title.set_margin_bottom(6)
        box.append(title)

        sub = Gtk.Label(label="Tip: Add multiple models (with/without glasses, different lighting) for best accuracy.")
        sub.add_css_class("dim-label")
        sub.set_xalign(0)
        sub.set_wrap(True)
        sub.set_margin_bottom(16)
        box.append(sub)

        grp = self._preferences_group("New Model")

        label_row = Adw.EntryRow()
        label_row.set_title("Model Label")
        label_row.set_text("Initial model")
        self.enroll_label_row = label_row
        grp.add(label_row)

        users = [os.environ.get("USER") or "current user", "root"]
        user_row = self._combo_row("User Account", "", users, 0)
        self.enroll_user_row = user_row
        grp.add(user_row)
        box.append(grp)

        enroll_btn = Gtk.Button(label="  Capture & Enroll Face")
        enroll_btn.add_css_class("suggested-action")
        enroll_btn.add_css_class("pill")
        enroll_btn.set_halign(Gtk.Align.START)
        enroll_btn.set_margin_bottom(12)
        enroll_btn.connect("clicked", self.do_enroll)
        box.append(enroll_btn)

        # Terminal output
        term_label = Gtk.Label(label="Output")
        term_label.add_css_class("section-label")
        term_label.set_xalign(0)
        box.append(term_label)

        self.enroll_buffer = Gtk.TextBuffer()
        self.enroll_buffer.set_text("$ sudo howdy add\nReady.\n")
        tv = Gtk.TextView(buffer=self.enroll_buffer)
        tv.set_editable(False)
        tv.set_monospace(True)
        tv.add_css_class("terminal-box")
        tv.set_vexpand(True)
        sw = Gtk.ScrolledWindow()
        sw.set_child(tv)
        sw.set_vexpand(True)
        sw.set_min_content_height(140)
        box.append(sw)

        return self._scrolled_page(box)

    def do_enroll(self, *_):
        label = self.enroll_label_row.get_text() or "Initial model"
        users = [os.environ.get("USER") or "root", "root"]
        user = users[self.enroll_user_row.get_selected()]
        self.enroll_buffer.set_text(f"$ sudo howdy add\nLaunching camera for {user}…\n")

        def run():
            ok, out, err = run_pkexec("howdy", "-U", user, "add")
            GLib.idle_add(self._enroll_done, ok, out, err)

        threading.Thread(target=run, daemon=True).start()

    def _enroll_done(self, ok, out, err):
        text = out if ok else f"Error:\n{err}"
        self.enroll_buffer.set_text(f"$ sudo howdy add\n{text}")
        if ok:
            self.show_toast("Face enrolled successfully.")

    # ── CORE ───────────────────────────────────────────────────────────────

    def build_core(self):
        box = self._page_box()
        title = Gtk.Label(label="Core Settings")
        title.add_css_class("page-title")
        title.set_xalign(0)
        title.set_margin_bottom(16)
        box.append(title)

        grp1 = self._preferences_group("Behaviour")
        self.sw_disabled        = self._switch_row("Disabled", "Disable Howdy in PAM entirely. The howdy command still works.", "core", "disabled")
        self.sw_detect_notice   = self._switch_row("Detection Notice", "Print a message when face detection is being attempted.", "core", "detection_notice")
        self.sw_no_confirm      = self._switch_row("No Confirmation", "Don't print anything when face verification succeeds.", "core", "no_confirmation", True)
        self.sw_suppress        = self._switch_row("Suppress Unknown", "Fail silently if user has no face model instead of showing an error.", "core", "suppress_unknown")
        for w in [self.sw_disabled, self.sw_detect_notice, self.sw_no_confirm, self.sw_suppress]:
            grp1.add(w)
        box.append(grp1)

        grp2 = self._preferences_group("Security")
        self.sw_ignore_ssh = self._switch_row("Ignore SSH Sessions", "Disable Howdy in remote SSH shells. Strongly recommended.", "core", "ignore_ssh", True)
        self.sw_ignore_lid = self._switch_row("Ignore Closed Lid",   "Disable Howdy if the laptop lid is closed.", "core", "ignore_closed_lid", True)
        self.sw_cnn        = self._switch_row("Use CNN Model",        "Much more accurate than HOG but requires significantly more CPU/GPU.", "core", "use_cnn")
        for w in [self.sw_ignore_ssh, self.sw_ignore_lid, self.sw_cnn]:
            grp2.add(w)
        box.append(grp2)

        grp3 = self._preferences_group("Timeout")
        self.sp_timeout = self._spin_row("Auth Timeout (seconds)", "How long to wait for a face before falling back to password.", "core", "timeout", 5, 1, 60)
        grp3.add(self.sp_timeout)
        box.append(grp3)

        self._core_rows = [self.sw_disabled, self.sw_detect_notice, self.sw_no_confirm, self.sw_suppress,
                           self.sw_ignore_ssh, self.sw_ignore_lid, self.sw_cnn, self.sp_timeout]

        return self._scrolled_page(box)

    # ── VIDEO ──────────────────────────────────────────────────────────────

    def build_video(self):
        box = self._page_box()
        title = Gtk.Label(label="Video & Camera")
        title.add_css_class("page-title")
        title.set_xalign(0)
        title.set_margin_bottom(16)
        box.append(title)

        grp1 = self._preferences_group("Camera Device")
        self.en_device  = self._entry_row("Device Path", "video", "device_path", "/dev/video0")
        self.sp_width   = self._spin_row("Frame Width (px)",  "Leave 0 for auto.", "video", "frame_width",  0, 0, 4096)
        self.sp_height  = self._spin_row("Frame Height (px)", "Leave 0 for auto.", "video", "frame_height", 0, 0, 4096)
        grp1.add(self.en_device)
        grp1.add(self.sp_width)
        grp1.add(self.sp_height)

        detect_btn = Gtk.Button(label="Auto-detect Camera")
        detect_btn.add_css_class("pill")
        detect_btn.set_margin_top(6)
        detect_btn.set_halign(Gtk.Align.START)
        detect_btn.connect("clicked", self.auto_detect_camera)

        grp1_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        grp1_box.append(grp1)
        grp1_box.append(detect_btn)
        box.append(grp1_box)

        grp2 = self._preferences_group("Recognition Thresholds")
        self.sp_certainty      = self._spin_row("Certainty Level", "1–10. Lower = stricter. Recommended: 3.0–4.0. Above 5 not recommended.", "video", "certainty", 3.5, 0.5, 10.0, 0.1)
        self.sp_dark_threshold = self._spin_row("Dark Frame Threshold (%)", "Skip frame if darkest 1/8 is above this % of total pixels.", "video", "dark_threshold", 50, 0, 100)
        grp2.add(self.sp_certainty)
        grp2.add(self.sp_dark_threshold)
        box.append(grp2)

        grp3 = self._preferences_group("Exposure & Frames")
        self.sp_exposure   = self._spin_row("Camera Exposure", "-1 = automatic (recommended).", "video", "exposure", -1, -10, 10)
        self.sp_max_frames = self._spin_row("Max Frames to Scan", "Max frames before failing authentication.", "video", "max_frames", 5, 1, 30)
        grp3.add(self.sp_exposure)
        grp3.add(self.sp_max_frames)
        box.append(grp3)

        grp4 = self._preferences_group("Advanced")
        self.sw_mirror    = self._switch_row("Mirror Frame",    "Flip the camera image horizontally.", "video", "mirror")
        self.sw_grayscale = self._switch_row("Use Greyscale",   "Convert to greyscale before processing. Usually better for IR cameras.", "video", "grayscale", True)
        grp4.add(self.sw_mirror)
        grp4.add(self.sw_grayscale)
        box.append(grp4)

        return self._scrolled_page(box)

    def auto_detect_camera(self, *_):
        def run():
            result = subprocess.run(["v4l2-ctl", "--list-devices"], capture_output=True, text=True)
            devices = [l.strip() for l in result.stdout.splitlines() if l.strip().startswith("/dev/video")]
            if devices:
                GLib.idle_add(self.en_device.set_text, devices[0])
                GLib.idle_add(self.show_toast, f"Found: {devices[0]}")
            else:
                GLib.idle_add(self.show_toast, "No video devices found.")
        threading.Thread(target=run, daemon=True).start()

    # ── SNAPSHOTS ──────────────────────────────────────────────────────────

    def build_snapshots(self):
        box = self._page_box()
        title = Gtk.Label(label="Snapshots")
        title.add_css_class("page-title")
        title.set_xalign(0)
        title.set_margin_bottom(6)
        box.append(title)

        banner = Adw.Banner()
        banner.set_title("Snapshots are saved to disk. Disable for privacy.")
        banner.set_revealed(True)
        banner.set_margin_bottom(12)
        box.append(banner)

        grp = self._preferences_group("Capture Settings")
        self.sw_cap_failed  = self._switch_row("Capture Failed Attempts",     "Save a snapshot when face auth fails.", "snapshots", "capture_failed", True)
        self.sw_cap_success = self._switch_row("Capture Successful Attempts",  "Save a snapshot when face auth succeeds.", "snapshots", "capture_successful", True)
        grp.add(self.sw_cap_failed)
        grp.add(self.sw_cap_success)
        box.append(grp)

        grp2 = self._preferences_group("Storage")
        self.en_snap_path = self._entry_row("Snapshot Directory", "snapshots", "directory", SNAPSHOTS_DIR)
        grp2.add(self.en_snap_path)
        box.append(grp2)

        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_box.set_halign(Gtk.Align.START)
        btn_box.set_margin_top(8)

        open_btn = Gtk.Button(label="Open Snapshot Folder")
        open_btn.add_css_class("pill")
        open_btn.connect("clicked", lambda *_: Gio.AppInfo.launch_default_for_uri(f"file://{SNAPSHOTS_DIR}", None))
        btn_box.append(open_btn)

        clear_btn = Gtk.Button(label="Clear All Snapshots")
        clear_btn.add_css_class("pill")
        clear_btn.add_css_class("destructive-action")
        clear_btn.connect("clicked", self.clear_snapshots)
        btn_box.append(clear_btn)
        box.append(btn_box)

        return self._scrolled_page(box)

    def clear_snapshots(self, *_):
        run_pkexec("rm", "-rf", SNAPSHOTS_DIR + "/*")
        self.show_toast("Snapshots cleared.")

    # ── DEBUG ──────────────────────────────────────────────────────────────

    def build_debug(self):
        box = self._page_box()
        title = Gtk.Label(label="Debug")
        title.add_css_class("page-title")
        title.set_xalign(0)
        title.set_margin_bottom(16)
        box.append(title)

        grp = self._preferences_group("Diagnostics")
        self.sw_end_report = self._switch_row("End Report", "Show a detailed diagnostic report in the console. Can cause graphical login managers to fail.", "debug", "end_report")
        self.sw_verbose    = self._switch_row("Verbose Logging", "Output extra debug info to /var/log/auth.log.", "debug", "verbose_log")
        grp.add(self.sw_end_report)
        grp.add(self.sw_verbose)
        box.append(grp)

        grp2 = self._preferences_group("Test Authentication")
        run_row = Adw.ActionRow()
        run_row.set_title("Run howdy test")
        run_row.set_subtitle("Opens the camera and attempts to recognise your face without authenticating.")
        run_btn = Gtk.Button(label="Run Test")
        run_btn.add_css_class("suggested-action")
        run_btn.add_css_class("flat")
        run_btn.set_valign(Gtk.Align.CENTER)
        run_btn.connect("clicked", self.run_test)
        run_row.add_suffix(run_btn)
        grp2.add(run_row)
        box.append(grp2)

        term_lbl = Gtk.Label(label="Output")
        term_lbl.add_css_class("section-label")
        term_lbl.set_xalign(0)
        box.append(term_lbl)

        self.test_buffer = Gtk.TextBuffer()
        self.test_buffer.set_text("$ sudo howdy test\nReady.\n")
        tv = Gtk.TextView(buffer=self.test_buffer)
        tv.set_editable(False)
        tv.set_monospace(True)
        tv.add_css_class("terminal-box")
        tv.set_vexpand(True)
        sw = Gtk.ScrolledWindow()
        sw.set_child(tv)
        sw.set_vexpand(True)
        sw.set_min_content_height(160)
        box.append(sw)

        return self._scrolled_page(box)

    def run_test(self, *_):
        self.show_page("debug")
        self.test_buffer.set_text("$ sudo howdy test\nRunning…\n")

        def run():
            ok, out, err = run_pkexec("howdy", "test")
            result = out if ok else f"Error:\n{err}"
            GLib.idle_add(self.test_buffer.set_text, f"$ sudo howdy test\n{result}")

        threading.Thread(target=run, daemon=True).start()

    # ── PAM ────────────────────────────────────────────────────────────────

    def build_pam(self):
        box = self._page_box()
        title = Gtk.Label(label="PAM Integration")
        title.add_css_class("page-title")
        title.set_xalign(0)
        title.set_margin_bottom(6)
        box.append(title)

        banner = Adw.Banner()
        banner.set_title("Changes to PAM files require root. Misconfiguration can lock you out.")
        banner.set_revealed(True)
        banner.set_margin_bottom(12)
        box.append(banner)

        grp = self._preferences_group("PAM Services", "Toggle which services use Howdy for authentication.")
        self.pam_switches = {}
        for svc in PAM_SERVICES:
            path = os.path.join(PAM_DIR, svc)
            exists = os.path.exists(path)
            row = Adw.SwitchRow()
            row.set_title(svc)
            row.set_subtitle(path)
            row.set_active(pam_has_howdy(svc))
            row.set_sensitive(exists)
            if not exists:
                row.set_subtitle(f"{path}  (not found on this system)")
            row.connect("notify::active", self.on_pam_toggle, svc)
            self.pam_switches[svc] = row
            grp.add(row)
        box.append(grp)

        grp2 = self._preferences_group("PAM Line Inserted")
        row = Adw.ActionRow()
        row.set_title("auth sufficient pam_python.so /lib/security/howdy/pam.py")
        row.add_css_class("monospace")
        row.set_subtitle("Added at the top of each enabled PAM file")
        grp2.add(row)
        box.append(grp2)

        return self._scrolled_page(box)

    def on_pam_toggle(self, row, _, svc):
        enabled = row.get_active()
        path = os.path.join(PAM_DIR, svc)

        def run():
            try:
                content = subprocess.run(["pkexec", "cat", path], capture_output=True, text=True).stdout
                if enabled:
                    if "howdy" not in content:
                        new = PAM_LINE + content
                        import tempfile
                        with tempfile.NamedTemporaryFile("w", suffix="", delete=False) as f:
                            f.write(new)
                            tmp = f.name
                        run_pkexec("cp", tmp, path)
                        os.unlink(tmp)
                        GLib.idle_add(self.show_toast, f"Howdy enabled for {svc}")
                else:
                    lines = [l for l in content.splitlines(keepends=True) if "howdy" not in l.lower()]
                    new = "".join(lines)
                    import tempfile
                    with tempfile.NamedTemporaryFile("w", suffix="", delete=False) as f:
                        f.write(new)
                        tmp = f.name
                    run_pkexec("cp", tmp, path)
                    os.unlink(tmp)
                    GLib.idle_add(self.show_toast, f"Howdy disabled for {svc}")
            except Exception as e:
                GLib.idle_add(self.show_toast, f"PAM error: {e}")

        threading.Thread(target=run, daemon=True).start()

    # ── LOGS ───────────────────────────────────────────────────────────────

    def build_logs(self):
        box = self._page_box()
        title = Gtk.Label(label="Auth Logs")
        title.add_css_class("page-title")
        title.set_xalign(0)
        title.set_margin_bottom(16)
        box.append(title)

        # Filter row
        filter_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        filter_box.set_margin_bottom(12)
        self.log_filter_combo = Gtk.DropDown.new_from_strings(["All results", "Success only", "Failures only"])
        self.log_filter_combo.connect("notify::selected", self.refresh_logs)
        filter_box.append(Gtk.Label(label="Filter:"))
        filter_box.append(self.log_filter_combo)

        refresh_btn = Gtk.Button(label="Refresh")
        refresh_btn.add_css_class("pill")
        refresh_btn.connect("clicked", self.refresh_logs)
        filter_box.append(refresh_btn)
        box.append(filter_box)

        self.log_buffer = Gtk.TextBuffer()
        tv = Gtk.TextView(buffer=self.log_buffer)
        tv.set_editable(False)
        tv.set_monospace(True)
        tv.add_css_class("terminal-box")
        sw = Gtk.ScrolledWindow()
        sw.set_child(tv)
        sw.set_vexpand(True)
        sw.set_min_content_height(300)
        box.append(sw)

        self.refresh_logs()
        return self._scrolled_page(box)

    def refresh_logs(self, *_):
        def run():
            try:
                result = subprocess.run(
                    ["pkexec", "grep", "-i", "howdy", "/var/log/auth.log"],
                    capture_output=True, text=True, timeout=10
                )
                lines = result.stdout.strip().splitlines()[-80:]  # last 80 lines
                if not lines:
                    lines = ["(No Howdy entries found in /var/log/auth.log)"]
            except Exception as e:
                lines = [f"Error reading logs: {e}"]
            GLib.idle_add(self.log_buffer.set_text, "\n".join(lines))

        threading.Thread(target=run, daemon=True).start()

    # ── Config collect ─────────────────────────────────────────────────────

    def collect_config(self):
        """Read all widget values back into self.cfg."""
        def ensure(section):
            if not self.cfg.has_section(section):
                self.cfg.add_section(section)

        def set_switch(row, section, key):
            ensure(section)
            self.cfg.set(section, key, "true" if row.get_active() else "false")

        def set_spin(row, section, key):
            ensure(section)
            self.cfg.set(section, key, str(row.get_value()))

        def set_entry(row, section, key):
            ensure(section)
            self.cfg.set(section, key, row.get_text())

        # core
        for row in [self.sw_disabled, self.sw_detect_notice, self.sw_no_confirm, self.sw_suppress,
                    self.sw_ignore_ssh, self.sw_ignore_lid, self.sw_cnn]:
            set_switch(row, row._cfg_section, row._cfg_key)
        set_spin(self.sp_timeout, "core", "timeout")

        # video
        set_entry(self.en_device, "video", "device_path")
        for row in [self.sp_width, self.sp_height, self.sp_certainty, self.sp_dark_threshold,
                    self.sp_exposure, self.sp_max_frames]:
            set_spin(row, row._cfg_section, row._cfg_key)
        for row in [self.sw_mirror, self.sw_grayscale]:
            set_switch(row, row._cfg_section, row._cfg_key)

        # snapshots
        for row in [self.sw_cap_failed, self.sw_cap_success]:
            set_switch(row, row._cfg_section, row._cfg_key)
        set_entry(self.en_snap_path, "snapshots", "directory")

        # debug
        for row in [self.sw_end_report, self.sw_verbose]:
            set_switch(row, row._cfg_section, row._cfg_key)

    # ── Other actions ──────────────────────────────────────────────────────

    def open_config_file(self, *_):
        Gio.AppInfo.launch_default_for_uri(f"file://{CONFIG_PATH}", None)

    def reload_pam(self, *_):
        def run():
            run_pkexec("pam-auth-update", "--force")
            GLib.idle_add(self.show_toast, "PAM reloaded.")
        threading.Thread(target=run, daemon=True).start()


# ── Application ────────────────────────────────────────────────────────────

class HowdyApp(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.FLAGS_NONE)
        self.connect("activate", self.on_activate)

    def on_activate(self, app):
        win = HowdyManager(app)
        win.present()


def main():
    app = HowdyApp()
    app.run(None)


if __name__ == "__main__":
    main()
