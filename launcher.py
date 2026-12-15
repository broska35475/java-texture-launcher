import os
import shutil
import subprocess
import tempfile
import zipfile
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path

class JavaLauncherEditor:
    def __init__(self, root):
        self.root = root
        self.root.title("Java Launcher & Texture Editor")
        self.root.geometry("700x500")

        self.jar_path = tk.StringVar()
        self.java_path = tk.StringVar(value="javaw.exe")
        self.ram_gb = tk.IntVar(value=2)

        self._build_ui()

    def _build_ui(self):
        # Блок выбора файлов
        top_frame = ttk.LabelFrame(self.root, text="Настройки запуска", padding=10)
        top_frame.pack(fill="x", padx=10, pady=5)

        ttk.Label(top_frame, text="JAR файл:").grid(row=0, column=0, sticky="w")
        ttk.Entry(top_frame, textvariable=self.jar_path, width=55).grid(row=0, column=1, padx=5)
        ttk.Button(top_frame, text="Обзор...", command=self.select_jar).grid(row=0, column=2)

        ttk.Label(top_frame, text="Путь к Java:").grid(row=1, column=0, sticky="w", pady=5)
        ttk.Entry(top_frame, textvariable=self.java_path, width=55).grid(row=1, column=1, padx=5)
        ttk.Button(top_frame, text="Найти java.exe", command=self.select_java).grid(row=1, column=2)

        ttk.Label(top_frame, text="Память (ГБ):").grid(row=2, column=0, sticky="w")
        ttk.Spinbox(top_frame, from_=1, to=32, textvariable=self.ram_gb, width=10).grid(row=2, column=1, sticky="w", padx=5)

        ttk.Button(top_frame, text="▶ ЗАПУСТИТЬ JAR", command=self.launch_jar).grid(row=2, column=2, pady=5)

        # Блок текстур
        tex_frame = ttk.LabelFrame(self.root, text="Текстуры внутри JAR (.png)", padding=10)
        tex_frame.pack(fill="both", expand=True, padx=10, pady=5)

        self.tex_list = tk.Listbox(tex_frame)
        self.tex_list.pack(side="left", fill="both", expand=True)

        scrollbar = ttk.Scrollbar(tex_frame, orient="vertical", command=self.tex_list.yview)
        scrollbar.pack(side="left", fill="y")
        self.tex_list.config(yscrollcommand=scrollbar.set)

        btn_panel = ttk.Frame(tex_frame)
        btn_panel.pack(side="right", fill="y", padx=10)

        ttk.Button(btn_panel, text="Извлечь текстуру", command=self.extract_texture).pack(fill="x", pady=5)
        ttk.Button(btn_panel, text="Заменить текстуру", command=self.replace_texture).pack(fill="x", pady=5)

    def select_jar(self):
        path = filedialog.askopenfilename(filetypes=[("Java Archive", "*.jar")])
        if path:
            self.jar_path.set(path)
            self.load_textures()

    def select_java(self):
        path = filedialog.askopenfilename(filetypes=[("Java Executable", "java*.exe")])
        if path:
            self.java_path.set(path)

    def load_textures(self):
        self.tex_list.delete(0, tk.END)
        jar = self.jar_path.get()
        if not os.path.isfile(jar):
            return
        try:
            with zipfile.ZipFile(jar, "r") as zf:
                pngs = [f for f in zf.namelist() if f.lower().endswith(".png")]
                for item in sorted(pngs):
                    self.tex_list.insert(tk.END, item)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось прочитать JAR:\n{e}")

    def extract_texture(self):
        selection = self.tex_list.curselection()
        if not selection:
            messagebox.showwarning("Внимание", "Выберите текстуру из списка.")
            return
        internal_path = self.tex_list.get(selection[0])
        save_path = filedialog.asksaveasfilename(
            initialfile=os.path.basename(internal_path),
            defaultextension=".png",
            filetypes=[("PNG Image", "*.png")]
        )
        if not save_path:
            return
        with zipfile.ZipFile(self.jar_path.get(), "r") as zf:
            with zf.open(internal_path) as src, open(save_path, "wb") as dst:
                shutil.copyfileobj(src, dst)
        messagebox.showinfo("Готово", "Текстура сохранена. Теперь её можно отредактировать и заменить обратно.")

    def replace_texture(self):
        selection = self.tex_list.curselection()
        if not selection:
            messagebox.showwarning("Внимание", "Выберите текстуру из списка для замены.")
            return
        internal_path = self.tex_list.get(selection[0])
        new_png = filedialog.askopenfilename(filetypes=[("PNG Image", "*.png")])
        if not new_png:
            return

        jar = self.jar_path.get()
        temp_fd, temp_jar = tempfile.mkstemp(suffix=".jar")
        os.close(temp_fd)

        try:
            with zipfile.ZipFile(jar, "r") as zin, zipfile.ZipFile(temp_jar, "w", zipfile.ZIP_DEFLATED) as zout:
                for item in zin.infolist():
                    if item.filename == internal_path:
                        continue
                    if item.filename.startswith("META-INF/") and item.filename.endswith((".SF", ".RSA", ".DSA")):
                        continue
                    zout.writestr(item, zin.read(item.filename))
                zout.write(new_png, internal_path)

            shutil.move(temp_jar, jar)
            messagebox.showinfo("Успех", f"Текстура {internal_path} обновлена!")
        except Exception as e:
            if os.path.exists(temp_jar):
                os.remove(temp_jar)
            messagebox.showerror("Ошибка", f"Не удалось обновить JAR:\n{e}")

    def launch_jar(self):
        jar = self.jar_path.get()
        java = self.java_path.get()
        if not os.path.isfile(jar):
            messagebox.showerror("Ошибка", "Укажите корректный .jar файл.")
            return
        cmd = [
            java,
            "-Xms1G",
            f"-Xmx{self.ram_gb.get()}G",
            "-jar",
            jar
        ]
        try:
            subprocess.Popen(cmd, cwd=str(Path(jar).parent))
        except Exception as e:
            messagebox.showerror("Ошибка запуска", f"Не удалось запустить Java:\n{e}")

if __name__ == "__main__":
    root = tk.Tk()
    app = JavaLauncherEditor(root)
    root.mainloop()
