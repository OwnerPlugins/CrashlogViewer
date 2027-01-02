#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import glob
import os
import time
from os.path import exists, isfile, basename

from Components.config import config, configfile
from Components.ActionMap import ActionMap
from Components.ConfigList import ConfigListScreen
from Components.Pixmap import Pixmap
from Components.ScrollLabel import ScrollLabel
from Plugins.Plugin import PluginDescriptor
from Screens.MessageBox import MessageBox
from Screens.Screen import Screen

from . import _, __version__ as version
from .panel import Panel, buildSkin, cfg
from .updater import UpdateNotifier, settings as updateSettings


def isMountReadonly(mnt):
    """Check if a mount point is read-only."""
    try:
        with open("/proc/mounts", "r") as f:
            for line in f:
                parts = line.split()
                if len(parts) < 4:
                    continue
                device, mp, fs, flags = parts[:4]
                if mp == mnt:
                    return "ro" in flags
    except Exception as e:
        print("isMountReadonly error: %s" % str(e))
    return False


def get_log_path():
    """Get the primary log directory from Enigma2 config, or fallback."""
    try:
        path = config.crash.debug_path.value
        if path and exists(path) and not isMountReadonly(path):
            return path.rstrip('/') + '/'
    except (KeyError, AttributeError):
        pass

    for path in [
        "/media/hdd",
        "/media/usb",
        "/media/mmc",
        "/home/root",
        "/home/root/logs/",
        "/media/hdd/logs",
        "/media/usb/logs",
        "/ba/",
        "/ba/logs",
        "/tmp/"
    ]:
        if exists(path) and not isMountReadonly(path):
            return path.rstrip('/') + '/'
    return "/tmp/"


def find_log_files():
    """Return a list of all crash log files (full paths)."""
    log_files = []
    search_patterns = [
        "/tmp/*crash*.log",
        "/tmp/*.log",
        "/home/root/*crash*.log",
        "/home/root/logs/*crash*.log",
        "/media/hdd/*crash*.log",
        "/media/hdd/logs/*crash*.log",
        "/media/usb/*crash*.log",
        "/media/usb/logs/*crash*.log",
        "/media/mmc/*crash*.log",
        "/ba/*crash*.log",
        "/ba/logs/*crash*.log"
    ]

    primary = get_log_path()
    if primary and primary not in ["/tmp/", "/home/root/"]:
        search_patterns.extend([
            primary + "*crash*.log",
            primary + "logs/*crash*.log",
            primary + "twisted.log"
        ])

    for pattern in search_patterns:
        try:
            for path in glob.glob(pattern):
                if isfile(path) and path not in log_files:
                    # Accept all .log files (avoid filtering too strictly)
                    log_files.append(path)
        except Exception:
            pass

    # Additional known specific files
    specific = [
        "/tmp/enigma2_crash.log",
        "/home/root/enigma2_crash.log",
        "/tmp/Enigma2-Crash.log",
        "/tmp/crash.log",
        "/tmp/crash_log.log"
    ]
    for path in specific:
        if isfile(path) and path not in log_files:
            log_files.append(path)

    return log_files


def sizeText(size):
    if size < 1024:
        return "%d B" % size
    if size < 1024 * 1024:
        return "%.1f KB" % (size / 1024.0)
    return "%.1f MB" % (size / (1024.0 * 1024))


def listLogs():
    """[(path, size, time)] of the logs to show, in the chosen order"""
    logs = []
    for path in find_log_files():
        if cfg.show.value == "crash" and "crash" not in basename(path).lower():
            continue
        try:
            st = os.stat(path)
            logs.append((path, st.st_size, st.st_mtime))
        except OSError as e:
            print("Error reading %s: %s" % (path, e))
    if cfg.sort.value == "name":
        logs.sort(key=lambda x: basename(x[0]).lower())
    elif cfg.sort.value == "size":
        logs.sort(key=lambda x: x[1], reverse=True)
    else:
        logs.sort(key=lambda x: x[2], reverse=cfg.sort.value == "new")
    return logs


class CrashLogScreen(Panel, Screen):

    def __init__(self, session):
        self.skin = buildSkin(self.KIND)
        Screen.__init__(self, session)
        self.session = session
        self.setupPanel(_("Crashlog Viewer"))
        actions = self.colorActions()
        actions.update({
            "ok": self.ok,
            "cancel": self.close,
            "menu": self.openSettings,
            "info": self.openInfo,
            "showEventInfo": self.openInfo,
        })
        self["actions"] = ActionMap(
            ["OkCancelActions", "ColorActions", "MenuActions",
             "EPGSelectActions", "ChannelSelectEPGActions"], actions, -1)
        self.logs = []
        self.onLayoutFinish.append(self.start)
        self.onLayoutFinish.append(UpdateNotifier(self).start)

    def start(self):
        self.setKeys(
            (_("Close"), self.close), (_("View"), self.ok),
            (_("Remove"), self.remove), (_("Remove All"), self.removeAll))
        self.setHint(_("OK: view    MENU: settings    INFO"))
        self.refresh()

    def refresh(self, *unused):
        """Build the list of the logs, the cursor stays where it was"""
        index = self["list"].getSelectionIndex() if self.logs else 0
        self.logs = listLogs()
        self["list"].setRows([{
            "t": basename(path),
            "s": "%s: %s - %s: %s" % (
                _("Size"), sizeText(size), _("Date"),
                time.strftime("%Y-%m-%d %H:%M", time.localtime(mtime))),
            "icon": True,
            "path": path} for path, size, mtime in self.logs], index)
        if self.logs:
            self.setTitle("%s - %d (%s)" % (
                _("Crashlog Viewer"), len(self.logs),
                sizeText(sum(x[1] for x in self.logs))))
        else:
            self.setTitle("%s - %s" % (
                _("Crashlog Viewer"), _("No crash logs found")))

    def current(self):
        row = self["list"].row()
        if not row:
            self.toast(_("No file selected"))
            return None
        return row["path"]

    def ok(self):
        path = self.current()
        if path:
            self.session.openWithCallback(self.refresh, CrashLogView, path)

    def ask(self, text, function):
        if not cfg.confirm.value:
            function()
            return

        def answered(answer=False):
            if answer:
                function()
        self.session.openWithCallback(
            answered, MessageBox, text, MessageBox.TYPE_YESNO, default=False)

    def remove(self):
        path = self.current()
        if path:
            self.ask(_("Remove this file?") + "\n\n" + path,
                     lambda: self.removeFile(path))

    def removeFile(self, path):
        try:
            if exists(path):
                os.remove(path)
                self.toast(_("Removed: %s") % basename(path))
            else:
                self.toast(_("File already removed"))
        except OSError as e:
            self.toast(_("Error: %s") % str(e), 6)
        self.refresh()

    def removeAll(self):
        if not self.logs:
            self.toast(_("No crash logs found"))
            return
        # exactly the files in the list, not the ones written meanwhile
        paths = [x[0] for x in self.logs]
        self.ask(_("Remove all the %d files of the list?") % len(paths),
                 lambda: self.removeFiles(paths))

    def removeFiles(self, paths):
        deleted = 0
        for path in paths:
            try:
                os.remove(path)
                deleted += 1
            except OSError as e:
                print("Error removing %s: %s" % (path, e))
        self.toast(_("Deleted %d files") % deleted if deleted
                   else _("No files deleted"))
        self.refresh()

    def openInfo(self):
        self.session.open(CrashLogInfo, len(self.logs))

    def openSettings(self):
        self.session.openWithCallback(self.settingsClosed, CrashLogSettings)

    def settingsClosed(self, redraw=False):
        if redraw:
            self.close(True)        # main() opens it again with the new look
        else:
            self.refresh()


class CrashLogInfo(Panel, Screen):

    def __init__(self, session, count):
        self.skin = buildSkin(self.KIND)
        Screen.__init__(self, session)
        self.session = session
        self.setupPanel(_("Crashlog Viewer") + " - " + _("Info"))
        self.count = count
        self.updater = UpdateNotifier(self)
        actions = self.colorActions()
        actions.update({"ok": self.close, "cancel": self.close})
        self["actions"] = ActionMap(
            ["OkCancelActions", "ColorActions"], actions, -1)
        self.onLayoutFinish.append(self.start)

    def start(self):
        self.setKeys((_("Back"), self.close), (_("Update"), self.update))
        self.setHint(_("Press OK or RED to return"))
        self["list"].setRows([{"t": t, "v": v} for t, v in (
            (_("Version"), version),
            (_("Developer"), "2boom"),
            (_("Modifier"), "Evg77734"),
            (_("Update from"), "Lululla"),
            (_("Folder"), get_log_path()),
            (_("Logs in the list"), str(self.count)))])

    def update(self):
        self.toast(_("Looking for updates..."))
        self.updater.check()


class CrashLogSettings(Panel, ConfigListScreen, Screen):
    KIND = "config"

    def __init__(self, session):
        self.skin = buildSkin(self.KIND)
        Screen.__init__(self, session)
        self.session = session
        self.setupPanel(_("Crashlog Viewer") + " - " + _("Settings"))
        self["HelpWindow"] = Pixmap()
        self.fields = [
            (_("Look"), cfg.view),
            (_("Text size of the lists"), cfg.text),
            (_("Text size of the log"), cfg.log),
            (_("Order"), cfg.sort),
            (_("Files to show"), cfg.show),
            (_("Ask before removing"), cfg.confirm),
            (_("Look for updates when it opens"), updateSettings.notify)]
        ConfigListScreen.__init__(self, [], session=session)
        actions = self.colorActions()
        actions.update({"ok": self.keyRight, "cancel": self.keyExit})
        self["actions"] = ActionMap(
            ["OkCancelActions", "ColorActions"], actions, -1)
        self.before = cfg.view.value, cfg.text.value
        self.onLayoutFinish.append(self.start)

    def start(self):
        self["config"].setList(self.fields)
        self.setKeys((_("Cancel"), self.keyExit), (_("Save"), self.save))
        self.setHint(_("left / right: change"))

    def save(self):
        for unused, element in self.fields:
            element.save()
        configfile.save()
        self.close(self.before != (cfg.view.value, cfg.text.value))

    def keyExit(self):
        for unused, element in self.fields:
            element.cancel()
        self.close()


class CrashLogView(Panel, Screen):
    KIND = "text"

    def __init__(self, session, crashfile):
        self.skin = buildSkin(self.KIND)
        Screen.__init__(self, session)
        self.session = session
        self.setupPanel(_("View Crashlog file: %s") % basename(crashfile))
        self.crashfile = crashfile
        self.current_view = "full"   # "full" or "error"
        self.full_text = ""
        self.error_text = ""
        actions = self.colorActions()
        actions.update({
            "ok": self.close,
            "cancel": self.close,
            "up": self.page_up,
            "down": self.page_down,
            "left": self.page_up,
            "right": self.page_down,
        })
        self["actions"] = ActionMap(
            ["DirectionActions", "ColorActions", "OkCancelActions"],
            actions, -1)
        self["text"] = ScrollLabel("")
        self["text2"] = ScrollLabel("")
        self.onLayoutFinish.append(self.start)

    def start(self):
        self.load_log()
        self.showKeys()
        self.setHint(_("up / down: page"))

    def showKeys(self):
        self.setKeys(
            (_("Close"), self.close),
            (_("Error Only") if self.current_view == "full"
             else _("Full Log"), self.switch_view))

    def visible_text(self):
        return self["text" if self.current_view == "full" else "text2"]

    def page_up(self):
        self.visible_text().pageUp()

    def page_down(self):
        self.visible_text().pageDown()

    def switch_view(self):
        self.visible_text().hide()
        self.current_view = "error" if self.current_view == "full" else "full"
        self.visible_text().show()
        self.visible_text().lastPage()
        self.showKeys()

    def load_log(self):
        try:
            with open(self.crashfile, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
            self.full_text = content

            # Try to extract traceback
            lines = content.splitlines()
            error_lines = []
            for i, line in enumerate(lines):
                if "Traceback (most recent call last):" in line or "Backtrace:" in line:
                    for j in range(i, min(i + 20, len(lines))):
                        error_lines.append(lines[j])
                    break
            if not error_lines:
                for line in lines:
                    if "Error:" in line or "Exception:" in line or "FATAL" in line:
                        error_lines.append(line)
            if not error_lines:
                error_lines = [_("No specific error trace found in log")]

            self.error_text = "\n".join(error_lines)

        except Exception as e:
            msg = _("Error opening file: %s") % str(e)
            self.full_text = msg
            self.error_text = msg

        self["text"].setText(self.full_text)
        self["text2"].setText(self.error_text)

        self["text"].show()
        self["text2"].hide()


def main(session, **kwargs):
    def closed(again=False):
        if again:
            session.openWithCallback(closed, CrashLogScreen)

    session.openWithCallback(closed, CrashLogScreen)


def Plugins(**kwargs):
    return PluginDescriptor(
        name=_("Crashlog Viewer") + " ver. " + version,
        description=_("View | Remove Crashlog files"),
        where=[
            PluginDescriptor.WHERE_PLUGINMENU,
            PluginDescriptor.WHERE_EXTENSIONSMENU],
        icon="crash.png",
        fnc=main)
