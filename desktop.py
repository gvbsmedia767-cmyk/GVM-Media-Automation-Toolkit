"""Desktop front end. All editing is local."""

import queue
import threading
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import filedialog as fd
from tkinter import ttk

from gvm import build


def window(root):
    root.title("Good Vibes Media   /   Toolkit 1.0")
    root.geometry("780x530")
    root.configure(bg="#101820")
    box = tk.Frame(root, bg="#101820", padx=26, pady=16)
    box.pack(fill="both", expand=True)
    box.columnconfigure(1, weight=1)
    tk.Label(
        box,
        text="GVM   /   Черновой монтаж",
        fg="#bcf386",
        bg="#101820",
        font=("Segoe UI", 20, "bold"),
    ).grid(row=0, columnspan=2, sticky="w", pady=10)
    vals = []

    def pick(i):
        if i == 1:
            paths = fd.askopenfilenames()
            if paths:
                vals[i].set("|".join(paths))
        elif i == 3:
            folder = fd.askdirectory()
            if folder:
                vals[i].set(str(Path(folder) / "GVM-edit"))
        else:
            path = fd.askopenfilename()
            if path:
                vals[i].set(path)

    for i, name in enumerate(
        [
            "Аудио",
            "Клипы по порядку",
            "SRT (по желанию)",
            "Папка результата",
            "Кадров в секунду",
            "Длина, секунд",
        ]
    ):
        v = tk.StringVar(value=["", "", "", "", "25", "60"][i])
        vals.append(v)
        if i < 4:
            w = ttk.Button(box, text=name, command=lambda i=i: pick(i))
        else:
            w = ttk.Label(box, text=name)
        w.grid(row=i + 1, column=0, sticky="ew", pady=6)
        ttk.Entry(box, textvariable=v).grid(row=i + 1, column=1, sticky="ew", padx=8)
    smart = tk.BooleanVar(value=True)
    ttk.Checkbutton(
        box, text="Выбрать фрагменты по движению и свету", variable=smart
    ).grid(row=7, columnspan=2, sticky="w", pady=8)
    q = queue.Queue()
    status = tk.StringVar(value="Укажите новую папку. Разделитель клипов — |")

    def poll():
        if q.empty():
            root.after(150, poll)
            return
        msg, page = q.get()
        status.set(msg)
        btn.configure(state="normal")
        if page:
            webbrowser.open(page)

    def start():
        a, v, s, o, f, t = [x.get().strip() for x in vals]
        auto = smart.get()
        if not a or not v or not o:
            status.set("Выберите аудио, клипы и папку.")
            return
        btn.configure(state="disabled")
        status.set("Анализ и сборка…")

        def job():
            try:
                build(
                    Path(a),
                    [Path(x.strip()) for x in v.split("|")],
                    Path(o),
                    int(f),
                    1,
                    float(t),
                    Path(s) if s else None,
                    auto,
                    True,
                )
                q.put(("Готово", (Path(o) / "index.html").resolve().as_uri()))
            except Exception as exc:
                q.put((str(exc)[:180], None))

        threading.Thread(target=job).start()
        poll()

    btn = ttk.Button(box, text="Собрать OTIO и MP4", command=start)
    btn.grid(row=8, columnspan=2, sticky="ew", pady=10)
    tk.Label(box, textvariable=status, wraplength=680, fg="white", bg="#101820").grid(
        row=9, columnspan=2
    )
    return vals, btn, status


def main():
    root = tk.Tk()
    window(root)
    root.mainloop()


if __name__ == "__main__":
    main()
