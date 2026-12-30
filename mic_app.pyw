import tkinter as tk
import sounddevice as sd
import numpy as np
import soundfile as sf
import threading
import tempfile
import os
import sys
import subprocess
from pathlib import Path
import atexit

class MicApp:
    def __init__(self, root):
        self.root = root
        self.root.title("3D Mikrofon")
        self.root.overrideredirect(True)
        self.root.geometry("160x160+100+100")
        
        # ПРОГРАММА ВСЕГДА ПОВЕРХ ОКОН, КОГДА ОТКРЫТА
        self.root.attributes("-topmost", True)
        
        self.root.configure(bg="#1e1e1e")
        self.root.attributes("-transparentcolor", "#1e1e1e")

        self._drag_x = 0
        self._drag_y = 0
        self._closing = False

        self.recording = False
        self.audio_data = []
        self.samplerate = 44100
        fd, self.temp_file = tempfile.mkstemp(suffix=".wav", prefix="mic_record_")
        os.close(fd)
        # Удаляем временный файл при выходе
        atexit.register(lambda p=self.temp_file: os.path.exists(p) and os.remove(p))

        self.canvas = tk.Canvas(root, width=160, height=160,
                                bg="#1e1e1e", highlightthickness=0)
        self.canvas.pack()

        # Кружок и микрофон
        self.circle = self.canvas.create_oval(10, 10, 150, 150,
                              fill="#2d2d2d", outline="#FFD700", width=4)
        self.mic_text = self.canvas.create_text(80, 80, text="🎤",
                              font=("Segoe UI Emoji", 60), fill="#FFD700")

        # Кнопка свернуть (минимизировать в панель задач)
        self.min_btn = self.canvas.create_text(110, 25, text="—",
                              font=("Arial", 16, "bold"), fill="#888888")
        self.canvas.tag_bind(self.min_btn, "<Enter>",
                             lambda e: self.canvas.itemconfig(self.min_btn, fill="#FFFFFF"))
        self.canvas.tag_bind(self.min_btn, "<Leave>",
                             lambda e: self.canvas.itemconfig(self.min_btn, fill="#888888"))
        self.canvas.tag_bind(self.min_btn, "<Button-1>", lambda e: root.iconify())

        # Кнопка закрыть
        self.close_btn = self.canvas.create_text(140, 25, text="✕",
                              font=("Arial", 16, "bold"), fill="#888888")
        self.canvas.tag_bind(self.close_btn, "<Enter>",
                             lambda e: self.canvas.itemconfig(self.close_btn, fill="#FF4444"))
        self.canvas.tag_bind(self.close_btn, "<Leave>",
                             lambda e: self.canvas.itemconfig(self.close_btn, fill="#888888"))
        self.canvas.tag_bind(self.close_btn, "<Button-1>", lambda e: self._safe_close())

        # Управление мышкой
        self.canvas.bind("<ButtonPress-1>", self._on_press)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.canvas.bind("<ButtonPress-3>", self._start_drag)
        self.canvas.bind("<B3-Motion>", self._on_drag)

        # Создаем ярлык на рабочем столе при первом запуске
        self._create_desktop_shortcut()

    def _over_close(self, event):
        return event and event.x > 120 and event.y < 45

    def _over_min(self, event):
        return event and 95 < event.x < 125 and event.y < 45

    def _on_press(self, event):
        if self._closing or self._over_close(event) or self._over_min(event):
            return
        self.start_recording()

    def _on_release(self, event):
        if self._closing:
            return
        if self._over_close(event):
            self._safe_close()
        elif self.recording:
            self.stop_recording()

    def _safe_close(self):
        self._closing = True
        self.recording = False
        self.root.after(20, self.root.destroy)

    def _start_drag(self, event):
        if self._over_close(event) or self._over_min(event):
            return
        self._drag_x = event.x_root - self.root.winfo_x()
        self._drag_y = event.y_root - self.root.winfo_y()

    def _on_drag(self, event):
        if self._closing:
            return
        self.root.geometry(f"+{event.x_root - self._drag_x}+{event.y_root - self._drag_y}")

    def start_recording(self):
        if self.recording or self._closing:
            return
        self.recording = True
        self.audio_data = []
        self.canvas.itemconfig(self.circle, outline="#FF0000")
        self.canvas.itemconfig(self.mic_text, text="⏺", fill="#FF0000")
        threading.Thread(target=self._record, daemon=True).start()

    def _record(self):
        def callback(indata, frames, time_info, status):
            if self.recording:
                self.audio_data.append(indata.copy())
        try:
            # БЕЗ gain — он ломает запись на многих системах
            with sd.InputStream(samplerate=self.samplerate, channels=1,
                                dtype="float32", callback=callback):
                while self.recording:
                    sd.sleep(50)
        except Exception:
            pass

    def stop_recording(self, event=None):
        if not self.recording or self._closing:
            return
        self.recording = False
        try:
            self.canvas.itemconfig(self.circle, outline="#FFD700")
            self.canvas.itemconfig(self.mic_text, text="🎤", fill="#FFD700")
        except tk.TclError:
            return
        if self.audio_data:
            data = np.concatenate(self.audio_data, axis=0)
            
            # Нормализация громкости — надёжно работает везде
            peak = np.max(np.abs(data))
            if peak > 0.001:
                data = data * (0.95 / peak)
            else:
                data = data * 4.0
            data = np.clip(data, -1.0, 1.0)
            
            sf.write(self.temp_file, data, self.samplerate)
            threading.Thread(target=self._play, daemon=True).start()

    def _play(self):
        try:
            data, sr = sf.read(self.temp_file, dtype="float32")
            sd.play(data, sr)
            sd.wait()
        except Exception:
            pass

    def _create_desktop_shortcut(self):
        """Создаёт ярлык на рабочем столе. Иконка берётся из самого exe."""
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        shortcut_path = os.path.join(desktop, "3D Mikrofon.lnk")

        # Если ярлык уже есть — не трогаем (чтобы не триггерить антивирус)
        if os.path.exists(shortcut_path):
            return

        if getattr(sys, 'frozen', False):
            target_path = sys.executable
            work_dir = os.path.dirname(target_path)
            arguments = ""
            icon_location = f'{target_path},0'
        else:
            current_dir = os.path.dirname(os.path.abspath(__file__))
            pythonw = sys.executable.replace('python.exe', 'pythonw.exe')
            if not os.path.exists(pythonw):
                pythonw = sys.executable
            target_path = pythonw
            work_dir = current_dir
            arguments = f'"{os.path.abspath(__file__)}"'
            ico_path = os.path.join(current_dir, "mic_icon.ico")
            icon_location = ico_path if os.path.exists(ico_path) else f'{target_path},0'

        # Способ 1 — через pywin32 (не пишет временных файлов в Desktop)
        try:
            import win32com.client
            shell = win32com.client.Dispatch("WScript.Shell")
            sc = shell.CreateShortCut(shortcut_path)
            sc.Targetpath = target_path
            sc.Arguments = arguments
            sc.WorkingDirectory = work_dir
            sc.IconLocation = icon_location
            sc.Description = "3D Mikrofon"
            sc.save()
            return
        except Exception:
            pass

        # Способ 2 — VBS, но скрипт пишем во временную папку, не в Desktop
        vbs_content = f'''Set WshShell = CreateObject("WScript.Shell")
Set Shortcut = WshShell.CreateShortcut("{shortcut_path}")
Shortcut.TargetPath = "{target_path}"
Shortcut.Arguments = "{arguments}"
Shortcut.WorkingDirectory = "{work_dir}"
Shortcut.IconLocation = "{icon_location}"
Shortcut.Description = "3D Mikrofon"
Shortcut.Save()
'''
        import tempfile
        vbs_path = os.path.join(tempfile.gettempdir(), "mic_sc.vbs")
        try:
            with open(vbs_path, 'w', encoding='utf-8-sig') as f:
                f.write(vbs_content)
            subprocess.run(['cscript', '//Nologo', vbs_path],
                           capture_output=True, timeout=10)
        except Exception:
            pass
        try:
            os.remove(vbs_path)
        except Exception:
            pass

if __name__ == "__main__":
    root = tk.Tk()
    app = MicApp(root)
    root.mainloop()