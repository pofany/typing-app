import tkinter as tk
from tkinter import messagebox, ttk
import json
import os
import time
import random

# Клас для керування темами інтерфейсу
class ThemeManager:
    THEMES = {
        "dark": {"bg": "#1e1e1e", "fg": "white", "btn_bg": "#444", "key_bg": "#333"},
        "light": {"bg": "#f0f0f0", "fg": "black", "btn_bg": "#ddd", "key_bg": "#ccc"}
    }

    def __init__(self, root):
        self.root = root
        self.current_theme = "dark"
        self.style = ttk.Style()
        self.setup_styles()

    def setup_styles(self):
        # Налаштування стилів для ttk-елементів у кожній темі
        for theme_name, colors in self.THEMES.items():
            self.style.theme_create(theme_name, parent="alt", settings={
                "TButton": {"configure": {"background": colors["btn_bg"], "foreground": colors["fg"], "padding": 5}},
                "TProgressbar": {"configure": {"background": "lightgreen", "troughcolor": colors["bg"]}},
                "TRadiobutton": {"configure": {"background": colors["bg"], "foreground": colors["fg"]}}
            })
        self.style.theme_use(self.current_theme)

    def apply_theme(self):
        # Застосування теми до всіх віджетів
        theme = self.THEMES[self.current_theme]
        self.root.configure(bg=theme["bg"])

        def update_widget(widget):
            cls = widget.__class__.__name__
            if cls in ["Frame", "LabelFrame"]:
                widget.configure(bg=theme["bg"])
            elif cls == "Label":
                widget.configure(bg=theme["bg"], fg=theme["fg"])
            elif cls == "Text":
                widget.configure(bg=theme["btn_bg"], fg=theme["fg"], insertbackground=theme["fg"])
            elif cls == "Button":
                widget.configure(bg=theme["btn_bg"], fg="black")
            elif cls == "Radiobutton":
                widget.configure(bg=theme["bg"], fg=theme["fg"], selectcolor=theme["bg"])
            elif cls == "Canvas":
                widget.configure(bg=theme["bg"])

            for child in widget.winfo_children():
                update_widget(child)

        update_widget(self.root)
        self.style.theme_use(self.current_theme)

    def toggle_theme(self):
        # Перемикання теми
        self.current_theme = "light" if self.current_theme == "dark" else "dark"
        self.apply_theme()


# Клас для збереження/завантаження результатів
class DataManager:
    JSON_FILE = "best_score.json"
    LAST_LEVEL_FILE = "last_level.txt"

    def __init__(self):
        self.best_scores = self.load_best_scores()

    def load_best_scores(self):
        # Завантаження найкращих результатів з файлу
        try:
            if os.path.exists(self.JSON_FILE):
                with open(self.JSON_FILE, "r") as file:
                    return json.load(file)
        except (json.JSONDecodeError, IOError):
            print("Error loading scores, resetting to defaults.")
        return {level: 0 for level in TypingGame.LEVELS}

    def save_best_scores(self, best_scores):
        # Збереження найкращих результатів
        try:
            with open(self.JSON_FILE, "w") as file:
                json.dump(best_scores, file)
        except IOError:
            print("Error saving scores.")

    def load_last_level(self):
        # Завантаження останнього рівня
        try:
            if os.path.exists(self.LAST_LEVEL_FILE):
                with open(self.LAST_LEVEL_FILE) as file:
                    return file.read().strip()
        except IOError:
            print("Error loading last level, defaulting to Easy.")
        return "Easy"

    def save_last_level(self, level):
        # Збереження останнього рівня
        try:
            with open(self.LAST_LEVEL_FILE, "w") as file:
                file.write(level)
        except IOError:
            print("Error saving last level.")


# Основний клас гри
class TypingGame:
    LEVELS = {
        "Easy": [
            "The sun is bright. Birds sing sweet songs.",
            "Have a great day and smile to the world.",
            "Practice typing every morning and evening."
        ],
        "Medium": [
            "Success is not the key to happiness. Happiness is the key to success.",
            "Believe in yourself and all that you are. Know that there is something inside you.",
            "Typing is not just speed; it's precision and rhythm."
        ],
        "Hard": [
            "Discipline is the bridge between goals and accomplishment. Keep practicing daily.",
            "Your limitation-it's only your imagination. Push yourself, because no one else will do it for you.",
            "Great things never come from comfort zones. Dream it. Wish it. Do it."
        ]
    }

    def __init__(self, root):
        self.root = root
        self.root.title("Typing Speed App")
        self.root.geometry("900x650+250+0")
        self.root.minsize(900, 650)

        # Ініціалізація менеджерів
        self.theme_manager = ThemeManager(root)
        self.data_manager = DataManager()

        # Ігрові змінні
        self.current_index = 0
        self.start_time = None
        self.correct_count = 0
        self.total_typed = 0
        self.text_to_type = ""
        self.key_buttons = {}
        self.layout_warning_shown = False
        self.level_var = tk.StringVar(value=self.data_manager.load_last_level())
        self.progress_var = tk.DoubleVar()

        self.setup_ui()
        self.bind_events()
        self.reset()

    def setup_ui(self):
        # Побудова елементів інтерфейсу
        self.top_frame = tk.Frame(self.root)
        self.top_frame.pack(pady=10)
        for level in self.LEVELS:
            rb = tk.Radiobutton(self.top_frame, text=level, variable=self.level_var, value=level,
                                font=("Consolas", 12), command=self.reset)
            rb.pack(side="left", padx=10)

        self.control_frame = tk.Frame(self.root)
        self.control_frame.pack()
        self.restart_btn = tk.Button(self.control_frame, text="Restart", command=self.reset,
                                     font=("Consolas", 12))
        self.restart_btn.pack(side="left", padx=10)
        self.add_tooltip(self.restart_btn, "Restart (Ctrl+R)")
        self.theme_btn = tk.Button(self.control_frame, text="Toggle Theme", command=self.theme_manager.toggle_theme,
                                   font=("Consolas", 12))
        self.theme_btn.pack(side="left", padx=10)
        self.add_tooltip(self.theme_btn, "Toggle Theme (Ctrl+T)")

        self.instruction_label = tk.Label(self.root, text="➡ Choose the level, press 'Restart' and start typing 👇",
                                          font=("Consolas", 12))
        self.instruction_label.pack(pady=5)

        self.progress_bar = ttk.Progressbar(self.root, variable=self.progress_var, length=400, mode="determinate")
        self.progress_bar.pack(pady=5)

        self.score_label = tk.Label(self.root, text="", font=("Consolas", 12))
        self.score_label.pack(pady=5)
        self.result_label = tk.Label(self.root, text="", font=("Consolas", 14))
        self.result_label.pack()
        self.metrics_label = tk.Label(self.root, text="", font=("Consolas", 13))
        self.metrics_label.pack()

        self.text_frame = tk.Frame(self.root)
        self.text_frame.pack(pady=20)
        self.text_widget = tk.Text(self.text_frame, height=5, width=50, font=("Consolas", 16))
        self.text_widget.pack()
        self.text_widget.tag_configure("correct", foreground="green")
        self.text_widget.tag_configure("incorrect", foreground="red")
        self.text_widget.tag_configure("current", background="darkblue", foreground="white")

        self.keyboard_frame = tk.Frame(self.root)
        self.keyboard_frame.pack(pady=20)
        self.create_keyboard()

    def add_tooltip(self, widget, text):
        # Показати підказку при наведенні
        def on_enter(e):
            tooltip = tk.Toplevel(widget)
            tooltip.wm_overrideredirect(True)
            tooltip.geometry(f"+{e.x_root + 10}+{e.y_root + 10}")
            label = tk.Label(tooltip, text=text, bg="yellow", fg="black", relief="solid",
                             borderwidth=1, font=("Consolas", 10))
            label.pack()
            widget.tooltip = tooltip

        def on_leave(e):
            if hasattr(widget, "tooltip"):
                widget.tooltip.destroy()
                del widget.tooltip

        widget.bind("<Enter>", on_enter)
        widget.bind("<Leave>", on_leave)

    def create_keyboard(self):
        # Візуалізація клавіатури
        keys = ["1234567890", "qwertyuiop", "asdfghjkl", "zxcvbnm"]
        for row in keys:
            row_frame = tk.Frame(self.keyboard_frame)
            row_frame.pack()
            for key in row:
                btn = tk.Label(row_frame, text=key, width=3, height=2, font=("Consolas", 14),
                               relief="raised", bd=2)
                btn.pack(side="left", padx=2, pady=2)
                self.key_buttons[key] = btn

    def reset(self):
        # Скидання стану гри
        self.current_index = 0
        self.correct_count = 0
        self.total_typed = 0
        self.start_time = None
        self.layout_warning_shown = False
        self.text_to_type = random.choice(self.LEVELS[self.level_var.get()])
        self.data_manager.save_last_level(self.level_var.get())

        self.text_widget.config(state="normal")
        self.text_widget.delete("1.0", tk.END)
        self.text_widget.insert("1.0", self.text_to_type)
        self.text_widget.config(state="disabled")
        for tag in ["correct", "incorrect", "current"]:
            self.text_widget.tag_remove(tag, "1.0", tk.END)

        self.progress_var.set(0)
        self.highlight_current_letter()
        self.result_label.config(text="")
        self.metrics_label.config(text="")
        self.update_score_label()
        self.theme_manager.apply_theme()

    def update_score_label(self):
        # Оновлення виводу найкращого результату
        score = self.data_manager.best_scores.get(self.level_var.get(), 0)
        self.score_label.config(text=f"Best: {score} ({self.level_var.get()})")

    def highlight_current_letter(self):
        # Підсвічування поточної літери
        self.text_widget.tag_remove("current", "1.0", tk.END)
        if self.current_index < len(self.text_to_type):
            self.text_widget.tag_add("current", f"1.{self.current_index}", f"1.{self.current_index + 1}")

    def key_pressed(self, event):
        # Обробка натискання клавіш
        if event.keysym == "BackSpace" and self.current_index > 0:
            self.current_index -= 1
            for tag in ["correct", "incorrect"]:
                self.text_widget.tag_remove(tag, f"1.{self.current_index}", f"1.{self.current_index + 1}")
            self.progress_var.set(self.current_index / len(self.text_to_type) * 100)
            self.highlight_current_letter()
            return

        if self.current_index >= len(self.text_to_type):
            if event.keysym == "Return":
                self.reset()
            return

        if not event.char or not (event.char.isascii() and event.char.isprintable()):
            if not self.layout_warning_shown:
                messagebox.showwarning("Wrong Layout", "Please switch your keyboard layout to English (EN).")
                self.layout_warning_shown = True
            self.root.focus_force()
            return

        if self.start_time is None:
            self.start_time = time.time()

        expected_char = self.text_to_type[self.current_index].lower()
        if event.char in self.key_buttons:
            btn = self.key_buttons[event.char]
            btn.config(bg="yellow")
            self.root.after(150, lambda: btn.config(
                bg=self.theme_manager.THEMES[self.theme_manager.current_theme]["key_bg"]))

        self.total_typed += 1
        if event.char.lower() == expected_char:
            self.text_widget.tag_add("correct", f"1.{self.current_index}", f"1.{self.current_index + 1}")
            self.correct_count += 1
        else:
            self.text_widget.tag_add("incorrect", f"1.{self.current_index}", f"1.{self.current_index + 1}")

        self.current_index += 1
        self.progress_var.set(self.current_index / len(self.text_to_type) * 100)
        self.highlight_current_letter()

        if self.current_index == len(self.text_to_type):
            duration = time.time() - self.start_time
            score = int(len(self.text_to_type) / duration * 10)
            words = len(self.text_to_type.split())
            wpm = int((words / duration) * 60)
            accuracy = round((self.correct_count / self.total_typed) * 100, 2) if self.total_typed > 0 else 0
            self.metrics_label.config(text=f"WPM: {wpm}   Accuracy: {accuracy}%")

            best = self.data_manager.best_scores.get(self.level_var.get(), 0)
            if score > best:
                self.data_manager.best_scores[self.level_var.get()] = score
                self.data_manager.save_best_scores(self.data_manager.best_scores)
                self.result_label.config(text=f"🎉 New Record! Score: {score}", fg="gold")
            else:
                self.result_label.config(text=f"Completed! Score: {score}", fg="orange")

            messagebox.showinfo("Finished!", f"✅ Done!\nScore: {score}\nWPM: {wpm}\nAccuracy: {accuracy}%")
            self.root.focus_force()

    def bind_events(self):
        # Прив'язка подій
        self.root.bind("<KeyPress>", self.key_pressed)
        self.root.bind("<Control-r>", lambda e: self.reset())
        self.root.bind("<Control-t>", lambda e: self.theme_manager.toggle_theme())

    def run(self):
        # Запуск гри
        self.theme_manager.apply_theme()
        self.root.mainloop()


if __name__ == "__main__":
    root = tk.Tk()
    app = TypingGame(root)
    app.run()
