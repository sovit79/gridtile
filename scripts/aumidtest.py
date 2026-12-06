import sys, ctypes
sys.path.insert(0, r"C:\Users\sovit\Downloads\gridtile")
from ctypes import wintypes
from gridtile import winutil as w

u = ctypes.windll.user32
u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
rows = []


def cb(h, l):
    if not u.IsWindowVisible(h):
        return True
    b = ctypes.create_unicode_buffer(64)
    u.GetClassNameW(h, b, 64)
    if b.value in ("Chrome_WidgetWin_1", "MSPaintApp", "Whistler_Uia_Client_Side_Window_Class",
                   "Notepad", "CASCADIA_HOSTING_WINDOW_CLASS", "TelegramDesktopWidgetClass"):
        pid = wintypes.DWORD()
        u.GetWindowThreadProcessId(h, ctypes.byref(pid))
        r = wintypes.RECT()
        u.GetWindowRect(h, ctypes.byref(r))
        if r.right - r.left > 200:
            rows.append((b.value, int(h), w.process_name(pid.value)))
    return True


u.EnumWindows(EnumProc(cb), 0)
for cls, h, nm in rows:
    print(f"{nm:22} {cls:36} AUMID={w.app_user_model_id(h)!r:70} MS={w.is_microsoft_store_app(h)}")
