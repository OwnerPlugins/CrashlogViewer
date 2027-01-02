<h1 align="center">🗑️ Crashlog Viewer for Enigma2 Image</h1>

[![Version](https://img.shields.io/badge/Version-2.3-blue.svg)](https://github.com/Belfagor2005/CrashlogViewer)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![Python package](https://github.com/Belfagor2005/CrashlogViewer/actions/workflows/pylint.yml/badge.svg)](https://github.com/Belfagor2005/CrashlogViewer/actions/workflows/pylint.yml)

<p align="center">
  <a href="https://github.com/Belfagor2005">
    <img src="https://komarev.com/ghpvc/?username=Belfagor2005&label=Repository%20Views&color=blueviolet" alt="Visitors">
  </a>
</p>

<p align="center">
  <a href="https://ko-fi.com/lululla">
    <img src="https://img.shields.io/badge/_-Donate-red.svg?logo=githubsponsors&labelColor=555555&style=for-the-badge" alt="Donate via Ko-fi">
  </a>
  <a href="https://paypal.me/belfagor2005">
    <img src="https://img.shields.io/badge/_-Donate-green.svg?logo=githubsponsors&labelColor=555555&style=for-the-badge" alt="Donate via PayPal">
  </a>
</p>



![CrashlogViewer](https://github.com/Belfagor2005/CrashlogViewer/blob/main/usr/lib/enigma2/python/Plugins/Extensions/CrashlogViewer/crash.png?raw=true)

| Main screen | Large window |
|---|---|
| ![Main screen](screen/01_main.png) | ![Large window](screen/02_large_window.png) |
| **Settings** | **Full log** |
| ![Settings](screen/03_settings.png) | ![Full log](screen/04_log.png) |
| **Error only** | **Info** |
| ![Error only](screen/05_error_only.png) | ![Info](screen/06_info.png) |

Previews: frame, title and colours are those of the skin of your image.

---

## 📄 Description

**CrashLogViewer** is an Enigma2 plugin designed to easily browse, view, and manage system crash log files. One skin fits every resolution (1280x720, 1920x1080, 2560x1440): frame, title and colours come from the skin of the image.

---

## ✨ Features

* 📁 **Automatic scan** for crash log files in typical system directories.
* 📊 Displays **file name, size, and creation date** for each log.
* 📺 One skin for **every resolution**, with normal or large window.
* 🔠 **Text size** of the lists and of the log to choose.
* ↕️ Order by date, size or name; all the logs or only the crash logs.
* 🎮 Remote control support with **color-coded actions**:

  * 🔴 Red: Exit plugin
  * 🟢 Green: View selected log
  * 🟡 Yellow: Delete selected log
  * 🔵 Blue: Delete all logs
  * ☰ Menu: Settings
  * ℹ️ Info: Show additional info, green looks for updates
* 🗑️ Question before deleting logs, it can be switched off.
* 🖥️ Internal log viewer integrated.

---

## 🚀 Installation

1. Copy the plugin folder to:

   ```
   /usr/lib/enigma2/python/Plugins/Extensions/CrashlogViewer/
   ```

2. Restart your Enigma2 device or reload plugins.

3. Launch the plugin from the **Extensions** menu.

---

## 🎯 Usage

* On launch, the plugin scans configured folders for crash logs.
* Navigate the list with remote arrows.
* Press **Green** to open and read a selected log.
* Press **Yellow** to delete the selected log (with confirmation).
* Press **Blue** to delete all logs (with confirmation).
* Press **Red** to exit.
* Press **Menu** for the settings.
* Press **Info** for more information about the plugin.

---

## 🛠️ Code Structure

* `plugin.py` — list, log, info and settings screens.
* `panel.py` — the skin for every resolution, the list and the options.
* `updater.py` — popup for new versions and online update.

---

## ⚙️ Dependencies

* Enigma2 Python environment.
* Enigma2 UI modules (e.g., `Screen`, `List`, `StaticText`).
* Linux filesystem access with proper permissions.

---

## ⚠️ Notes

* With "All the logs" the list also holds every `.log` file in `/tmp`, also of other programs: choose "Only crash logs" in the settings to leave them out.
* Ensure the plugin has the correct permissions to read and delete log files.
* Intended for Enigma2 satellite receivers; functionality outside this environment is not guaranteed.

---

## 📝 Changelog

**2.3**
* One skin for every resolution, text no longer huge in WQHD.
* Settings in the MENU key: window, text size, order, files to show, question before removing, update check.
* Yellow and blue ask before removing files.
* "Error only" uses the whole window.
