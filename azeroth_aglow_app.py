"""Azeroth Aglow as a tray program: finds the WLED strip by itself and sits by the clock.

This is what AzerothAglow.exe runs. The lights and the screen reading are in azeroth_aglow.py.
"""
import concurrent.futures, ctypes, json, os, socket, sys, threading, time, urllib.request
from ctypes import wintypes

import azeroth_aglow as aglow

NAME = "Azeroth Aglow"
FOLDER = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "AzerothAglow")
CONFIG = os.path.join(FOLDER, "settings.json")
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def load(path=CONFIG):
    try:
        with open(path, encoding="utf-8") as f:
            saved = json.load(f)
        return saved if isinstance(saved, dict) else {}
    except (OSError, ValueError):
        return {}


def save(settings, path=CONFIG):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(settings, f)


# ---- finding the strip ----------------------------------------------------------------------------------------------

def probe(host, timeout=0.8):
    """The strip's name if host is a WLED, else None. Only reads; changes nothing."""
    try:
        with urllib.request.urlopen(f"http://{host}/json/info", timeout=timeout) as r:
            info = json.load(r)
        return str(info.get("name") or "WLED") if info["leds"]["count"] else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def neighbours():
    """The other addresses on this PC's home network."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.0.2.1", 9))              # sends nothing; only asks Windows which address it would use
        mine = s.getsockname()[0]
    except OSError:
        return []
    finally:
        s.close()
    a, b = (int(part) for part in mine.split(".")[:2])
    private = a == 10 or (a == 192 and b == 168) or (a == 172 and 16 <= b <= 31)
    if not private:
        return []                                # never knock on addresses out on the internet
    base = mine.rsplit(".", 1)[0]
    return [f"{base}.{i}" for i in range(1, 255) if f"{base}.{i}" != mine]


def search(hosts=None, check=probe):
    """[(address, name)] for every WLED found."""
    hosts = neighbours() if hosts is None else hosts
    with concurrent.futures.ThreadPoolExecutor(max_workers=64) as pool:
        names = pool.map(check, hosts)
    return [(host, name) for host, name in zip(hosts, names) if name]


def ask(found):
    """Which strip? A small window: pick one of those found, or type an address. None if closed."""
    import tkinter as tk
    root = tk.Tk()
    root.title(NAME)
    root.attributes("-topmost", True)
    root.resizable(False, False)
    answer = []
    tk.Label(root, text="Which light strip should play along?" if found
             else "No WLED strip found. Type its address:", padx=20, pady=10).pack()
    entry = tk.Entry(root, width=30)

    def done(value):
        if value.strip():
            answer.append(value.strip())
            root.destroy()

    for host, name in found:
        tk.Button(root, text=f"{name}   ({host})", width=34, command=lambda h=host: done(h)).pack(padx=20, pady=2)
    if found:
        tk.Label(root, text="or type an address:").pack(pady=(8, 0))
    entry.pack(padx=20, pady=4)
    tk.Button(root, text="Use this address", command=lambda: done(entry.get())).pack(pady=(0, 12))
    entry.bind("<Return>", lambda _: done(entry.get()))
    root.mainloop()
    return answer[0] if answer else None


def choose(saved, check=probe, find=search, ask_user=ask):
    """The address to use: the saved one, wled.local, the only strip on the network, or whatever the user picks."""
    if saved:
        return saved                             # it may simply be switched off just now
    found = find()
    if not found and check("wled.local", 3):
        return "wled.local"
    return found[0][0] if len(found) == 1 else ask_user(found)


# ---- the splash -----------------------------------------------------------------------------------------------------

def splash(seconds=2.5):
    """The logo in the middle of the screen for a moment, so a double-click visibly did something. Click to skip."""
    import tkinter as tk
    here = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    try:
        root = tk.Tk()
        picture = tk.PhotoImage(file=os.path.join(here, "docs", "splash.png"))
        root.overrideredirect(True)
        root.attributes("-topmost", True)
        root.attributes("-transparentcolor", "#010001")          # the corners outside the rounded card
        w, h = picture.width(), picture.height()
        root.geometry(f"{w}x{h}+{(root.winfo_screenwidth() - w) // 2}+{(root.winfo_screenheight() - h) // 2}")
        label = tk.Label(root, image=picture, borderwidth=0, background="#010001")
        label.pack()
        label.bind("<Button-1>", lambda _: root.destroy())
        root.after(int(seconds * 1000), root.destroy)
        root.mainloop()
    except tk.TclError as e:                                     # a splash is never worth not starting
        print("No splash:", e)


# ---- start with Windows---------------------------------------------------------------------------------------------

def command():
    """What Windows runs at sign-in: quietly, with no splash."""
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}" --quiet'
    return f'"{sys.executable.replace("python.exe", "pythonw.exe")}" "{os.path.abspath(__file__)}" --quiet'


def starts_with_windows():
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            return winreg.QueryValueEx(key, "AzerothAglow")[0] == command()
    except OSError:
        return False


def set_start_with_windows(on):
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
        if on:
            winreg.SetValueEx(key, "AzerothAglow", 0, winreg.REG_SZ, command())
        else:
            try:
                winreg.DeleteValue(key, "AzerothAglow")
            except OSError:
                pass


# ---- the lights, on their own thread --------------------------------------------------------------------------------

class Lights:
    def __init__(self):
        self.stop, self.thread, self.status = threading.Event(), None, "Starting"

    def start(self, host):
        self.end()
        aglow.HOST = host
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self.run, args=(self.stop,), daemon=True)
        self.thread.start()

    def run(self, stop):
        while not stop.is_set():
            self.status = f"Strip: {aglow.HOST}"
            try:
                aglow.main(stop)
            except SystemExit as e:              # the strip did not answer: try again shortly
                self.status = f"Can't reach {aglow.HOST}"
                print(e)
            except Exception as e:               # keep the tray program alive, and say what happened
                self.status = "Something went wrong, trying again"
                print(repr(e))
            stop.wait(10)

    def end(self):
        self.stop.set()
        if self.thread:
            self.thread.join(5)


# ---- the icon by the clock ------------------------------------------------------------------------------------------

WM_DESTROY, WM_CLOSE, WM_APP = 0x0002, 0x0010, 0x8000
WM_LBUTTONUP, WM_RBUTTONUP = 0x0202, 0x0205
NIM_ADD, NIM_DELETE = 0, 2
MF_STRING, MF_GRAYED, MF_CHECKED, MF_SEPARATOR = 0x0, 0x1, 0x8, 0x800
TPM_RETURNCMD, TPM_RIGHTBUTTON = 0x100, 0x2
LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)


class WNDCLASS(ctypes.Structure):
    _fields_ = [("style", wintypes.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
                ("cbWndExtra", ctypes.c_int), ("hInstance", wintypes.HINSTANCE), ("hIcon", wintypes.HICON),
                ("hCursor", wintypes.HANDLE), ("hbrBackground", wintypes.HBRUSH),
                ("lpszMenuName", wintypes.LPCWSTR), ("lpszClassName", wintypes.LPCWSTR)]


class NOTIFYICONDATA(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("hWnd", wintypes.HWND), ("uID", wintypes.UINT),
                ("uFlags", wintypes.UINT), ("uCallbackMessage", wintypes.UINT), ("hIcon", wintypes.HICON),
                ("szTip", wintypes.WCHAR * 128), ("dwState", wintypes.DWORD), ("dwStateMask", wintypes.DWORD),
                ("szInfo", wintypes.WCHAR * 256), ("uVersion", wintypes.UINT),
                ("szInfoTitle", wintypes.WCHAR * 64), ("dwInfoFlags", wintypes.DWORD),
                ("guidItem", ctypes.c_byte * 16), ("hBalloonIcon", wintypes.HICON)]


def windows():
    user32, shell32, kernel32 = ctypes.windll.user32, ctypes.windll.shell32, ctypes.windll.kernel32
    kernel32.GetModuleHandleW.restype = wintypes.HMODULE
    user32.DefWindowProcW.restype = LRESULT
    user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user32.CreateWindowExW.restype = wintypes.HWND
    user32.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
                                       ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.HWND,
                                       wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID]
    user32.LoadIconW.restype = wintypes.HICON
    user32.LoadIconW.argtypes = [wintypes.HINSTANCE, ctypes.c_void_p]
    user32.CreatePopupMenu.restype = wintypes.HMENU
    user32.AppendMenuW.argtypes = [wintypes.HMENU, wintypes.UINT, ctypes.c_size_t, wintypes.LPCWSTR]
    user32.TrackPopupMenu.argtypes = [wintypes.HMENU, wintypes.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                      wintypes.HWND, wintypes.LPVOID]
    user32.DestroyMenu.argtypes = [wintypes.HMENU]
    user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    shell32.Shell_NotifyIconW.argtypes = [wintypes.DWORD, ctypes.POINTER(NOTIFYICONDATA)]
    return user32, shell32, kernel32


class Tray:
    """menu() gives [(text, action or None, ticked)], with None for a line between groups."""

    def __init__(self, tip, menu):
        self.menu = menu
        self.user32, self.shell32, kernel32 = windows()
        instance = kernel32.GetModuleHandleW(None)
        self.proc = WNDPROC(self.message)                 # kept, or Windows calls into freed memory
        cls = WNDCLASS(lpfnWndProc=self.proc, hInstance=instance, lpszClassName="AzerothAglowTray")
        self.user32.RegisterClassW(ctypes.byref(cls))
        self.hwnd = self.user32.CreateWindowExW(0, cls.lpszClassName, tip, 0, 0, 0, 0, 0, None, None, instance, None)
        icon = self.user32.LoadIconW(instance, 1) or self.user32.LoadIconW(None, 32512)   # the exe's own, else plain
        self.data = NOTIFYICONDATA(cbSize=ctypes.sizeof(NOTIFYICONDATA), hWnd=self.hwnd, uID=1,
                                   uFlags=0x7, uCallbackMessage=WM_APP, hIcon=icon, szTip=tip)
        self.shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(self.data))

    def message(self, hwnd, msg, wparam, lparam):
        if msg == WM_APP and lparam in (WM_LBUTTONUP, WM_RBUTTONUP):
            self.show()
        elif msg == WM_CLOSE:
            self.user32.DestroyWindow(hwnd)
        elif msg == WM_DESTROY:
            self.shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(self.data))
            self.user32.PostQuitMessage(0)
        else:
            return self.user32.DefWindowProcW(hwnd, msg, wparam, lparam)
        return 0

    def show(self):
        items = self.menu()
        menu = self.user32.CreatePopupMenu()
        for number, item in enumerate(items, 1):
            if item is None:
                self.user32.AppendMenuW(menu, MF_SEPARATOR, 0, None)
            else:
                text, action, ticked = item
                flags = MF_STRING | (0 if action else MF_GRAYED) | (MF_CHECKED if ticked else 0)
                self.user32.AppendMenuW(menu, flags, number, text)
        at = wintypes.POINT()
        self.user32.GetCursorPos(ctypes.byref(at))
        self.user32.SetForegroundWindow(self.hwnd)         # or the menu will not close on a click elsewhere
        picked = self.user32.TrackPopupMenu(menu, TPM_RETURNCMD | TPM_RIGHTBUTTON, at.x, at.y, 0, self.hwnd, None)
        self.user32.DestroyMenu(menu)
        if picked:
            items[picked - 1][1]()

    def run(self):
        msg = wintypes.MSG()
        while self.user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            self.user32.TranslateMessage(ctypes.byref(msg))
            self.user32.DispatchMessageW(ctypes.byref(msg))

    def close(self):
        self.user32.PostMessageW(self.hwnd, WM_CLOSE, 0, 0)


def main():
    quiet = "--quiet" in sys.argv
    try:
        ctypes.windll.user32.SetProcessDPIAware()          # read real screen pixels on a scaled display
    except AttributeError:
        pass
    ctypes.windll.kernel32.CreateMutexW(None, False, "AzerothAglowRunning")
    if ctypes.windll.kernel32.GetLastError() == 183:       # already by the clock: say so, and leave it to that one
        if not quiet:
            splash()
        return
    os.makedirs(FOLDER, exist_ok=True)
    if sys.stdout is None:                                 # no console: keep what it says in a file
        sys.stdout = sys.stderr = open(os.path.join(FOLDER, "log.txt"), "w", buffering=1, encoding="utf-8")

    settings = load()
    host = choose(settings.get("host"))
    if not host:
        return
    settings["host"] = host
    save(settings)
    aglow.REVERSE, aglow.EFFECTS = bool(settings.get("reverse")), bool(settings.get("effects"))
    lights = Lights()
    lights.start(host)

    def flip(key, name):
        def action():
            settings[key] = not settings.get(key)
            setattr(aglow, name, settings[key])
            save(settings)
        return action

    def change():
        lights.end()
        picked = ask(search())
        if picked:
            settings["host"] = picked
            save(settings)
        lights.start(settings["host"])

    def menu():
        boot = starts_with_windows()
        return [(lights.status, None, False), None,
                ("Strip starts on my right", flip("reverse", "REVERSE"), bool(settings.get("reverse"))),
                ("Zone effects, not screen colours", flip("effects", "EFFECTS"), bool(settings.get("effects"))),
                ("Start with Windows", lambda: set_start_with_windows(not boot), boot),
                ("Choose the strip...", change, False), None,
                ("Quit", tray.close, False)]

    tray = Tray(NAME, menu)
    if not quiet:
        splash()
    tray.run()
    lights.end()


if __name__ == "__main__":
    main()
