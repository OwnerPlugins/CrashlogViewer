# -*- coding: utf-8 -*-
# One skin for every resolution. Frame, title and colours come from the skin
# of the image, sizes come from the settings.
# All numbers are for 1920x1080: S() scales them to the screen, F() also
# follows the text size chosen by the user.

from enigma import eListboxPythonMultiContent, eTimer, getDesktop, gFont, RT_HALIGN_LEFT, RT_HALIGN_RIGHT, RT_VALIGN_CENTER, BT_SCALE, BT_KEEP_ASPECT_RATIO
from Components.config import config, ConfigSelection, ConfigSubsection, ConfigYesNo
from Components.Label import Label
from Components.MenuList import MenuList
from Components.MultiContent import MultiContentEntryPixmapAlphaBlend, MultiContentEntryText
from Components.Sources.StaticText import StaticText
from Tools.Directories import SCOPE_PLUGINS, resolveFilename
from Tools.LoadPixmap import LoadPixmap

from . import _

ICON = resolveFilename(
    SCOPE_PLUGINS,
    "Extensions/CrashlogViewer/images/crashmini.png")

config.plugins.crashlogviewer = ConfigSubsection()
cfg = config.plugins.crashlogviewer
cfg.view = ConfigSelection(default="window", choices=[
    ("window", _("Window")),
    ("large", _("Large window"))])
cfg.text = ConfigSelection(default="100", choices=[
    ("80", _("Very small")),
    ("90", _("Small")),
    ("100", _("Normal")),
    ("120", _("Large")),
    ("140", _("Very large"))])
cfg.log = ConfigSelection(
    default="22", choices=["16", "18", "20", "22", "24", "26", "28", "32"])
cfg.sort = ConfigSelection(default="new", choices=[
    ("new", _("Newest first")),
    ("old", _("Oldest first")),
    ("size", _("Largest first")),
    ("name", _("Name"))])
cfg.show = ConfigSelection(default="all", choices=[
    ("all", _("All the logs")),
    ("crash", _("Only crash logs"))])
cfg.confirm = ConfigYesNo(default=True)

SCREENW = getDesktop(0).size().width()
SCREENH = getDesktop(0).size().height()
FACTOR = min(SCREENH / 1080.0, SCREENW / 1280.0)
DESIGNW = int(SCREENW / FACTOR)

ERROR = "#ff6060"
KEYS = (("red", "#ff0000"), ("green", "#00ff00"),
        ("yellow", "#ffff00"), ("blue", "#0000ff"))


def S(n):
    return int(round(n * FACTOR))


def F(n):
    return S(n * int(cfg.text.value) / 100.0)


def box(x, y, w, h):
    return 'position="%d,%d" size="%d,%d"' % (S(x), S(y), S(w), S(h))


def source(name, area, size, align="center"):
    return '<widget source="%s" render="Label" %s font="Regular;%d" halign="%s" valign="center" noWrap="1" transparent="1" zPosition="2"/>' % (
        name, area, S(size), align)


def geometry(kind):
    """width and height of the window, without the frame of the image"""
    if kind == "text" or cfg.view.value == "large":
        return DESIGNW - 160, 900
    return 1100, 780


def listArea(kind):
    """width and height of the list: whole rows only"""
    width, height = geometry(kind)
    row = S(54) if kind == "config" else F(76)
    return S(width - 60), (S(height - 150) // row) * row, row


def buildSkin(kind):
    """kind: list, config, text"""
    width, height = geometry(kind)
    out = [
        '<screen name="CrashlogViewer" title="Crashlog Viewer" position="center,center" size="%d,%d">' %
        (S(width), S(height))]
    if kind == "text":
        area = box(20, 15, width - 40, height - 145)
        size = S(int(cfg.log.value))
        out.append(
            '<widget name="text" %s font="Console;%d" zPosition="2"/>' %
            (area, size))
        out.append(
            '<widget name="text2" %s font="Console;%d" foregroundColor="%s" zPosition="2"/>' %
            (area, size, ERROR))
    else:
        w, h, row = listArea(kind)
        extra = ""
        if kind == "config":
            extra = 'itemHeight="%d" font="Regular;%d" ' % (row, S(25))
            out.append(
                '<widget name="HelpWindow" %s zPosition="1" transparent="1" alphatest="on"/>' %
                box(
                    60,
                    640,
                    2,
                    2))
        out.append(
            '<widget name="%s" position="%d,%d" size="%d,%d" %sscrollbarMode="showOnDemand" zPosition="2"/>' %
            (kind, S(30), S(15), w, h, extra))
    out.append(source("hint", box(30, height - 125, width - 60, 36), 22))
    step = min((width - 60 + 16) // 4, 340)
    left = (width - (step * 4 - 16)) // 2
    for i, (name, c) in enumerate(KEYS):
        out.append(
            '<widget name="bar_%s" %s backgroundColor="%s" zPosition="2"/>' %
            (name, box(
                left + i * step, height - 72, step - 16, 4), c))
        out.append(source("key_" + name, box(
            left + i * step, height - 62, step - 16, 44), 25))
    out.append("</screen>")
    return "\n".join(out)


class RowList(MenuList):
    """rows: dict with t title, s second line, v value on the right, icon"""

    def __init__(self):
        MenuList.__init__(self, [], True, eListboxPythonMultiContent)
        self.width, self.height, self.itemHeight = listArea("list")
        self.l.setFont(0, gFont("Regular", F(28)))
        self.l.setFont(1, gFont("Regular", F(22)))
        self.l.setItemHeight(self.itemHeight)

    def postWidgetCreate(self, instance):
        MenuList.postWidgetCreate(self, instance)
        instance.setItemHeight(self.itemHeight)

    def setRows(self, rows, index=0):
        scroll = len(rows) * self.itemHeight > self.height
        MenuList.setList(self, [[r] + self.build(r, scroll) for r in rows])
        if rows:
            self.moveToIndex(max(0, min(index, len(rows) - 1)))

    def build(self, r, scroll):
        high = self.itemHeight
        x = S(16)
        right = self.width - S(36 if scroll else 16)
        out = []

        def text(x, y, w, h, font, value, align):
            out.append(MultiContentEntryText(
                pos=(x, y), size=(w, h), font=font,
                flags=align | RT_VALIGN_CENTER, text=value))

        if r.get("icon"):
            w, h = F(50), F(40)
            out.append(MultiContentEntryPixmapAlphaBlend(
                pos=(x, (high - h) // 2), size=(w, h), png=LoadPixmap(ICON),
                flags=BT_SCALE | BT_KEEP_ASPECT_RATIO))
            x += w + F(18)
        if r.get("s"):
            text(x, F(3), right - x, F(38), 0, r["t"], RT_HALIGN_LEFT)
            text(x, F(41), right - x, F(30), 1, r["s"], RT_HALIGN_LEFT)
        else:
            w = (right - x) // 2 if r.get("v") else right - x
            text(x, 0, w, high - 1, 0, r["t"], RT_HALIGN_LEFT)
            if r.get("v"):
                text(x + w, 0, right - x - w, high - 1, 0, r["v"],
                     RT_HALIGN_RIGHT)
        return out

    def row(self):
        current = MenuList.getCurrent(self)
        return current[0] if current else None


class Panel(object):
    """What every screen has. Mixed with a Screen, which is made first."""
    KIND = "list"

    def setupPanel(self, title):
        # after Screen.__init__, which writes the class name here
        self.skinName = ["CrashlogViewer_%s" % self.KIND]
        self.setTitle(title)
        self.hint = ""
        self.keyFuncs = {}
        self["hint"] = StaticText("")
        for name, unused in KEYS:
            self["key_" + name] = StaticText("")
            self["bar_" + name] = Label("")
        if self.KIND == "list":
            self["list"] = RowList()
        self.toastTimer = eTimer()
        self.toastTimer.callback.append(self.endToast)
        self.onClose.append(self.toastTimer.stop)

    def setKeys(self, *keys):
        for (name, unused), key in zip(KEYS, list(keys) + [None] * 4):
            self.keyFuncs[name] = key and key[1]
            self["key_" + name].setText(key[0] if key else "")
            if key:
                self["bar_" + name].show()
            else:
                self["bar_" + name].hide()

    def colorActions(self):
        return {
            "red": lambda: self.press("red"),
            "green": lambda: self.press("green"),
            "yellow": lambda: self.press("yellow"),
            "blue": lambda: self.press("blue")}

    def press(self, name):
        if self.keyFuncs.get(name):
            self.keyFuncs[name]()

    def setHint(self, text):
        self.hint = text
        if not self.toastTimer.isActive():
            self["hint"].setText(text)

    def toast(self, text, seconds=3):
        self["hint"].setText(text)
        self.toastTimer.start(seconds * 1000, True)

    def endToast(self):
        self["hint"].setText(self.hint)
