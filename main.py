#!/usr/bin/env python3
"""
Транслятор Java → C#
"""

from src.core.translator import JavaToCSharpTranslator
from src.utils.file_handler import FileHandler
from src.core.error_handler import ErrorReporter, get_error_message, JavaCodeValidator
from pathlib import Path
import os
import sys
import argparse
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading

# Добавляем src в путь для импортов
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))


def create_default_structure():
    """Создание структуры папок по умолчанию"""
    folders = [
        "input",
        "output",
        "examples/input",
        "examples/output"
    ]

    for folder in folders:
        os.makedirs(folder, exist_ok=True)
        print(f"Создана папка: {folder}")

    # Создаем пример Java файла
    example_content = """package com.example;

import java.util.List;
import java.util.ArrayList;

public class Calculator {
    private final List<String> history;

    public Calculator() {
        history = new ArrayList<>();
    }

    public int add(int a, int b) {
        int result = a + b;
        history.add(a + " + " + b + " = " + result);
        return result;
    }

    public double divide(double a, double b) {
        if (b == 0) {
            throw new IllegalArgumentException("Division by zero");
        }
        return a / b;
    }

    public void printHistory() {
        for (String operation : history) {
            System.out.println(operation);
        }
    }
}"""

    example_file = "input/Example.java.txt"
    if not os.path.exists(example_file):
        with open(example_file, 'w', encoding='utf-8') as f:
            f.write(example_content)
        print(f"Создан пример Java файла: {example_file}")


class TranslatorGUI:
    """Графический интерфейс транслятора Java → C#"""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Java → C# Транслятор")
        self.root.geometry("1200x800")

        # Переменные для хранения путей
        self.input_file = tk.StringVar()
        self.output_file = tk.StringVar()
        self.current_file = None
        self.is_modified = False

        # Настройка стилей
        self.setup_styles()

        # Создание виджетов
        self.create_widgets()

        # Инициализация транслятора
        self.translator = JavaToCSharpTranslator()

        # Настройка обработчиков событий
        self.setup_event_handlers()

    def setup_styles(self):
        """Настройка стилей интерфейса"""
        style = ttk.Style()
        style.theme_use('clam')

        self.bg_color = "#f0f0f0"
        self.fg_color = "#333333"
        self.primary_color = "#4a86e8"
        self.secondary_color = "#6aa84f"
        self.warning_color = "#e67e22"

        self.root.configure(bg=self.bg_color)

        style.configure("Accent.TButton", foreground="white", background=self.secondary_color)
        style.map("Accent.TButton",
                  background=[('active', '#5a9e3f')])

        style.configure("Warning.TButton", foreground="white", background=self.warning_color)
        style.map("Warning.TButton",
                  background=[('active', '#d35400')])

    def setup_event_handlers(self):
        """Настройка обработчиков событий"""
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.java_text.bind('<<Modified>>', self.on_java_modified)
        self.csharp_text.bind('<<Modified>>', self.on_csharp_modified)

    def on_java_modified(self, event=None):
        if self.java_text.edit_modified():
            self.is_modified = True
            self.update_title()
            self.java_text.edit_modified(False)

    def on_csharp_modified(self, event=None):
        if self.csharp_text.edit_modified():
            self.is_modified = True
            self.update_title()
            self.csharp_text.edit_modified(False)

    def update_title(self):
        title = "Java → C# Транслятор"
        if self.current_file:
            title += f" - {os.path.basename(self.current_file)}"
        if self.is_modified:
            title += " *"
        self.root.title(title)

    def create_widgets(self):
        """Создание всех элементов интерфейса"""
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Верхняя панель инструментов
        toolbar = ttk.Frame(main_frame)
        toolbar.pack(fill=tk.X, pady=(0, 10))

        ttk.Button(toolbar, text="📁 Открыть Java файл", command=self.open_java_file, width=15).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(toolbar, text="💾 Сохранить", command=self.save_current_file, width=12).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(toolbar, text="💾 Сохранить как...", command=self.save_file_as, width=15).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=5)
        ttk.Button(toolbar, text="🔍 Проверить Java", command=self.check_file_with_details, width=15).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(toolbar, text="🔄 Транслировать", command=self.start_translation, style="Accent.TButton", width=15).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=5)
        ttk.Button(toolbar, text="📋 Копировать в C#", command=self.copy_to_csharp, width=15).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(toolbar, text="🗑️ Очистить всё", command=self.clear_all, style="Warning.TButton", width=12).pack(side=tk.LEFT, padx=(0, 5))

        # Фрейм для выбора файлов
        files_frame = ttk.LabelFrame(main_frame, text="Файлы", padding="10")
        files_frame.pack(fill=tk.X, pady=(0, 10))

        input_frame = ttk.Frame(files_frame)
        input_frame.pack(fill=tk.X, pady=(0, 5))
        ttk.Label(input_frame, text="Входной файл (Java):", width=18).pack(side=tk.LEFT)
        input_entry = ttk.Entry(input_frame, textvariable=self.input_file, width=60)
        input_entry.pack(side=tk.LEFT, padx=(0, 10), fill=tk.X, expand=True)
        ttk.Button(input_frame, text="Обзор...", command=self.browse_input_file, width=10).pack(side=tk.RIGHT)

        output_frame = ttk.Frame(files_frame)
        output_frame.pack(fill=tk.X)
        ttk.Label(output_frame, text="Выходной файл (C#):", width=18).pack(side=tk.LEFT)
        output_entry = ttk.Entry(output_frame, textvariable=self.output_file, width=60)
        output_entry.pack(side=tk.LEFT, padx=(0, 10), fill=tk.X, expand=True)
        ttk.Button(output_frame, text="Обзор...", command=self.browse_output_file, width=10).pack(side=tk.RIGHT)

        # Панель с вкладками
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        # Вкладка Java
        java_frame = ttk.Frame(self.notebook)
        self.notebook.add(java_frame, text="✏️ Редактор Java кода")

        java_toolbar = ttk.Frame(java_frame)
        java_toolbar.pack(fill=tk.X, pady=(5, 0))
        ttk.Label(java_toolbar, text="Java код (редактируемый):").pack(side=tk.LEFT)
        ttk.Button(java_toolbar, text="Форматировать", command=lambda: self.format_code(self.java_text), width=12).pack(side=tk.RIGHT, padx=(5, 0))
        ttk.Button(java_toolbar, text="Найти/Заменить", command=lambda: self.show_find_replace(self.java_text), width=12).pack(side=tk.RIGHT)

        self.java_text = scrolledtext.ScrolledText(
            java_frame, wrap=tk.WORD, font=("Courier New", 10),
            bg="#f8f8f8", fg="#333333", undo=True, autoseparators=True, maxundo=100
        )
        self.java_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Вкладка C#
        csharp_frame = ttk.Frame(self.notebook)
        self.notebook.add(csharp_frame, text="✏️ Редактор C# кода")

        csharp_toolbar = ttk.Frame(csharp_frame)
        csharp_toolbar.pack(fill=tk.X, pady=(5, 0))
        ttk.Label(csharp_toolbar, text="C# код (редактируемый):").pack(side=tk.LEFT)
        ttk.Button(csharp_toolbar, text="Форматировать", command=lambda: self.format_code(self.csharp_text), width=12).pack(side=tk.RIGHT, padx=(5, 0))
        ttk.Button(csharp_toolbar, text="Найти/Заменить", command=lambda: self.show_find_replace(self.csharp_text), width=12).pack(side=tk.RIGHT)

        self.csharp_text = scrolledtext.ScrolledText(
            csharp_frame, wrap=tk.WORD, font=("Courier New", 10),
            bg="#f0f8ff", fg="#333333", undo=True, autoseparators=True, maxundo=100
        )
        self.csharp_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Нижняя панель
        bottom_frame = ttk.Frame(main_frame)
        bottom_frame.pack(fill=tk.X, pady=(10, 0))

        self.status_var = tk.StringVar()
        self.status_var.set("Готов к работе")

        self.progress = ttk.Progressbar(bottom_frame, mode='indeterminate', length=150)
        self.progress.pack(side=tk.LEFT, padx=(0, 10))

        ttk.Label(bottom_frame, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W, padding=5).pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.modified_label = ttk.Label(bottom_frame, text="", foreground=self.warning_color)
        self.modified_label.pack(side=tk.RIGHT, padx=5)

        self.create_context_menu()

    def create_context_menu(self):
        """Создание контекстного меню"""
        self.java_context_menu = tk.Menu(self.java_text, tearoff=0)
        self.java_context_menu.add_command(label="Вырезать", command=lambda: self.java_text.event_generate("<<Cut>>"))
        self.java_context_menu.add_command(label="Копировать", command=lambda: self.java_text.event_generate("<<Copy>>"))
        self.java_context_menu.add_command(label="Вставить", command=lambda: self.java_text.event_generate("<<Paste>>"))
        self.java_context_menu.add_separator()
        self.java_context_menu.add_command(label="Отменить", command=lambda: self.java_text.edit_undo())
        self.java_context_menu.add_command(label="Повторить", command=lambda: self.java_text.edit_redo())
        self.java_context_menu.add_separator()
        self.java_context_menu.add_command(label="Выделить всё", command=lambda: self.java_text.tag_add("sel", "1.0", "end"))
        self.java_text.bind("<Button-3>", self.show_context_menu)

        self.csharp_context_menu = tk.Menu(self.csharp_text, tearoff=0)
        self.csharp_context_menu.add_command(label="Вырезать", command=lambda: self.csharp_text.event_generate("<<Cut>>"))
        self.csharp_context_menu.add_command(label="Копировать", command=lambda: self.csharp_text.event_generate("<<Copy>>"))
        self.csharp_context_menu.add_command(label="Вставить", command=lambda: self.csharp_text.event_generate("<<Paste>>"))
        self.csharp_context_menu.add_separator()
        self.csharp_context_menu.add_command(label="Отменить", command=lambda: self.csharp_text.edit_undo())
        self.csharp_context_menu.add_command(label="Повторить", command=lambda: self.csharp_text.edit_redo())
        self.csharp_context_menu.add_separator()
        self.csharp_context_menu.add_command(label="Выделить всё", command=lambda: self.csharp_text.tag_add("sel", "1.0", "end"))
        self.csharp_text.bind("<Button-3>", self.show_context_menu)

    def show_context_menu(self, event):
        widget = event.widget
        if widget == self.java_text:
            self.java_context_menu.post(event.x_root, event.y_root)
        elif widget == self.csharp_text:
            self.csharp_context_menu.post(event.x_root, event.y_root)

    def format_code(self, text_widget):
        """Форматирование кода"""
        try:
            content = text_widget.get(1.0, tk.END)
            lines = content.split('\n')
            formatted_lines = []
            indent_level = 0

            for line in lines:
                stripped = line.strip()
                if not stripped:
                    formatted_lines.append('')
                    continue
                if stripped.startswith('}'):
                    indent_level = max(0, indent_level - 1)
                indent = '    ' * indent_level
                formatted_lines.append(indent + stripped)
                if stripped.endswith('{'):
                    indent_level += 1

            formatted_text = '\n'.join(formatted_lines)
            text_widget.delete(1.0, tk.END)
            text_widget.insert(1.0, formatted_text)
            self.status_var.set("Код отформатирован")
        except Exception:
            messagebox.showerror("Ошибка", "Ошибка форматирования")

    def show_find_replace(self, text_widget):
        """Диалог поиска и замены"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Найти и заменить")
        dialog.geometry("400x150")
        dialog.transient(self.root)
        dialog.grab_set()

        ttk.Label(dialog, text="Найти:").grid(row=0, column=0, padx=5, pady=5, sticky=tk.W)
        find_entry = ttk.Entry(dialog, width=40)
        find_entry.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(dialog, text="Заменить на:").grid(row=1, column=0, padx=5, pady=5, sticky=tk.W)
        replace_entry = ttk.Entry(dialog, width=40)
        replace_entry.grid(row=1, column=1, padx=5, pady=5)

        def find_next():
            search_text = find_entry.get()
            if search_text:
                pos = text_widget.search(search_text, "insert", stopindex=tk.END)
                if pos:
                    text_widget.tag_remove("sel", "1.0", tk.END)
                    end_pos = f"{pos}+{len(search_text)}c"
                    text_widget.tag_add("sel", pos, end_pos)
                    text_widget.see(pos)
                else:
                    messagebox.showinfo("Поиск", "Строка не найдена")

        def replace():
            search_text = find_entry.get()
            replace_text = replace_entry.get()
            if search_text and text_widget.tag_ranges("sel"):
                start = text_widget.index("sel.first")
                end = text_widget.index("sel.last")
                selected = text_widget.get(start, end)
                if selected == search_text:
                    text_widget.delete(start, end)
                    text_widget.insert(start, replace_text)
                    find_next()

        def replace_all():
            search_text = find_entry.get()
            replace_text = replace_entry.get()
            if search_text:
                content = text_widget.get(1.0, tk.END)
                new_content = content.replace(search_text, replace_text)
                text_widget.delete(1.0, tk.END)
                text_widget.insert(1.0, new_content)
                messagebox.showinfo("Замена", "Все вхождения заменены")

        button_frame = ttk.Frame(dialog)
        button_frame.grid(row=2, column=0, columnspan=2, pady=10)

        ttk.Button(button_frame, text="Найти далее", command=find_next).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Заменить", command=replace).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Заменить всё", command=replace_all).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Закрыть", command=dialog.destroy).pack(side=tk.LEFT, padx=5)

        find_entry.focus()

    def open_java_file(self):
        """Открыть Java файл"""
        filename = filedialog.askopenfilename(
            title="Выберите Java файл",
            filetypes=[("Java files", "*.java *.java.txt"), ("Text files", "*.txt"), ("All files", "*.*")]
        )
        if filename:
            try:
                content = FileHandler.read_java_file(filename)
                self.java_text.delete(1.0, tk.END)
                self.java_text.insert(1.0, content)
                self.input_file.set(filename)
                self.current_file = filename
                self.is_modified = False
                self.update_title()
                self.status_var.set(f"Открыт: {os.path.basename(filename)}")
                self.notebook.select(0)
            except Exception:
                messagebox.showerror("Ошибка", "Ошибка открытия файла")

    def save_current_file(self):
        """Сохранить текущий файл"""
        if not self.current_file:
            self.save_file_as()
            return

        try:
            current_tab = self.notebook.index(self.notebook.select())
            if current_tab == 0:
                content = self.java_text.get(1.0, tk.END)
            else:
                content = self.csharp_text.get(1.0, tk.END)

            with open(self.current_file, 'w', encoding='utf-8') as f:
                f.write(content.rstrip('\n'))

            self.is_modified = False
            self.update_title()
            self.status_var.set(f"Сохранен: {os.path.basename(self.current_file)}")
        except Exception:
            messagebox.showerror("Ошибка", "Ошибка сохранения")

    def save_file_as(self):
        """Сохранить файл как"""
        current_tab = self.notebook.index(self.notebook.select())

        if current_tab == 0:
            default_ext = ".java"
            file_types = [("Java files", "*.java"), ("Text files", "*.txt"), ("All files", "*.*")]
            default_name = "new_file.java"
        else:
            default_ext = ".cs"
            file_types = [("C# files", "*.cs"), ("Text files", "*.txt"), ("All files", "*.*")]
            default_name = "new_file.cs"

        filename = filedialog.asksaveasfilename(
            title="Сохранить файл",
            defaultextension=default_ext,
            initialfile=default_name,
            filetypes=file_types
        )

        if filename:
            try:
                if current_tab == 0:
                    content = self.java_text.get(1.0, tk.END)
                else:
                    content = self.csharp_text.get(1.0, tk.END)

                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(content.rstrip('\n'))

                self.current_file = filename
                self.is_modified = False
                self.update_title()
                self.status_var.set(f"Сохранен: {os.path.basename(filename)}")
            except Exception:
                messagebox.showerror("Ошибка", "Ошибка сохранения")

    def copy_to_csharp(self):
        """Транслировать Java в C#"""
        if not self.java_text.get(1.0, tk.END).strip():
            messagebox.showwarning("Предупреждение", "Нет кода для трансляции")
            return
        self.start_translation()

    def browse_input_file(self):
        filename = filedialog.askopenfilename(
            title="Выберите Java файл",
            filetypes=[("Java files", "*.java *.java.txt"), ("Text files", "*.txt"), ("All files", "*.*")]
        )
        if filename:
            self.input_file.set(filename)
            self.load_java_file(filename)

    def browse_output_file(self):
        filename = filedialog.asksaveasfilename(
            title="Сохранить C# файл",
            defaultextension=".cs",
            filetypes=[("C# files", "*.cs"), ("Text files", "*.txt"), ("All files", "*.*")]
        )
        if filename:
            self.output_file.set(filename)

    def load_java_file(self, filename):
        try:
            content = FileHandler.read_java_file(filename)
            self.java_text.delete(1.0, tk.END)
            self.java_text.insert(1.0, content)
            self.current_file = filename
            self.is_modified = False
            self.update_title()
            self.status_var.set(f"Загружен: {os.path.basename(filename)}")
        except Exception:
            messagebox.showerror("Ошибка", "Ошибка загрузки")

    def check_file_with_details(self):
        """Проверить Java файл с отчетом по таблице 3"""
        code = self.java_text.get(1.0, tk.END)
        if not code.strip():
            messagebox.showwarning("Предупреждение", "Нет кода для проверки")
            return

        validator = JavaCodeValidator()
        errors = validator.validate(code)

        reporter = ErrorReporter()
        for line, col, error in errors:
            reporter.add_error(line, col, error)

        self.show_error_report(reporter.get_report(), reporter.has_critical_errors())

    def show_error_report(self, report: str, has_critical: bool):
        dialog = tk.Toplevel(self.root)
        dialog.title("Результат проверки")
        dialog.geometry("700x500")

        bg_color = "#f8f8f8" if not has_critical else "#ffe6e6"
        text_area = scrolledtext.ScrolledText(dialog, wrap=tk.WORD, font=("Courier New", 10), bg=bg_color)
        text_area.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        text_area.insert(1.0, report)
        text_area.config(state=tk.DISABLED)
        ttk.Button(dialog, text="Закрыть", command=dialog.destroy).pack(pady=10)

    def check_file(self):
        """Старый метод (оставлен для совместимости)"""
        self.check_file_with_details()

    def start_translation(self):
        code = self.java_text.get(1.0, tk.END)
        if not code.strip():
            messagebox.showwarning("Предупреждение", "Нет кода для трансляции")
            return
        thread = threading.Thread(target=self.translate_text)
        thread.daemon = True
        thread.start()

    def translate_text(self):
        try:
            self.root.after(0, self.set_translating_state, True)
            java_code = self.java_text.get(1.0, tk.END)

            # Валидация по таблице 3
            validator = JavaCodeValidator()
            errors = validator.validate(java_code)

            reporter = ErrorReporter()
            for line, col, error in errors:
                reporter.add_error(line, col, error)

            if reporter.has_critical_errors():
                self.root.after(0, self.show_error_report, reporter.get_report(), True)
                self.root.after(0, self.set_status, "Ошибки в коде")
                return

            try:
                csharp_code = self.translator.translate_code(java_code)
                self.root.after(0, self.update_csharp_text, csharp_code)
                self.root.after(0, self.set_status, "Готово")
                self.root.after(0, self.notebook.select, 1)
            except Exception:
                self.root.after(0, messagebox.showerror, "Ошибка", "Ошибка трансляции")

        except Exception:
            self.root.after(0, messagebox.showerror, "Ошибка", "Неизвестная ошибка")
        finally:
            self.root.after(0, self.set_translating_state, False)

    def update_csharp_text(self, code):
        self.csharp_text.delete(1.0, tk.END)
        self.csharp_text.insert(1.0, code)

    def set_translating_state(self, is_translating):
        if is_translating:
            self.progress.start()
            self.status_var.set("Трансляция...")
        else:
            self.progress.stop()

    def set_status(self, message):
        self.status_var.set(message)

    def clear_all(self):
        if self.is_modified:
            if not messagebox.askyesno("Подтверждение", "Очистить всё?"):
                return
        self.input_file.set("")
        self.output_file.set("")
        self.java_text.delete(1.0, tk.END)
        self.csharp_text.delete(1.0, tk.END)
        self.current_file = None
        self.is_modified = False
        self.update_title()
        self.status_var.set("Готов к работе")

    def on_closing(self):
        if self.is_modified:
            response = messagebox.askyesnocancel("Сохранение", "Сохранить изменения?")
            if response is True:
                self.save_current_file()
                self.root.destroy()
            elif response is False:
                self.root.destroy()
        else:
            self.root.destroy()

    def run(self):
        self.root.mainloop()


def run_gui():
    try:
        app = TranslatorGUI()
        app.run()
        return 0
    except Exception as e:
        print(f"Ошибка GUI: {e}")
        return 1


def main():
    parser = argparse.ArgumentParser(
        description='Транслятор Java → C#',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Примеры:
  python main.py init
  python main.py file input/Test.java.txt
  python main.py dir input/
  python main.py gui
        """
    )

    subparsers = parser.add_subparsers(dest='command', help='Команды')

    subparsers.add_parser('init', help='Инициализация')
    file_parser = subparsers.add_parser('file', help='Трансляция файла')
    file_parser.add_argument('input', help='Входной файл')
    file_parser.add_argument('-o', '--output', help='Выходной файл')
    dir_parser = subparsers.add_parser('dir', help='Трансляция директории')
    dir_parser.add_argument('input_dir', nargs='?', default='input', help='Входная директория')
    dir_parser.add_argument('-o', '--output_dir', help='Выходная директория')
    subparsers.add_parser('examples', help='Создание примеров')
    check_parser = subparsers.add_parser('check', help='Проверка файла')
    check_parser.add_argument('file', help='Файл для проверки')
    subparsers.add_parser('gui', help='Запуск GUI')

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        print("\nЗапустить GUI? (y/n): ", end='')
        choice = input().strip().lower()
        if choice == 'y':
            return run_gui()
        return 1

    if args.command == 'gui':
        return run_gui()

    if args.command == 'init':
        create_default_structure()
        print("Инициализация завершена")
        return 0

    translator = JavaToCSharpTranslator()

    if args.command == 'file':
        if not os.path.exists(args.input):
            print("Ошибка: файл не найден")
            return 1
        success, message = translator.translate_file(args.input, args.output)
        print(message)
        return 0 if success else 1

    elif args.command == 'dir':
        input_dir = args.input_dir
        if not os.path.exists(input_dir):
            print("Папка не найдена")
            return 1
        success, total, errors = translator.translate_directory(input_dir, args.output_dir)
        print(f"Успешно: {success}/{total}")
        if errors:
            print(f"Ошибок: {len(errors)}")
        return 0

    elif args.command == 'examples':
        translator.create_examples()
        print("Примеры созданы")
        return 0

    elif args.command == 'check':
        try:
            if not os.path.exists(args.file):
                print("Файл не найден")
                return 1
            code = FileHandler.read_java_file(args.file)
            validator = JavaCodeValidator()
            errors = validator.validate(code)
            if not errors:
                print("✓ Корректно")
                return 0
            else:
                print("✗ Ошибки:")
                for line, col, error in errors:
                    print(f"  строка {line}: {error.message}")
                return 1
        except Exception as e:
            print(f"Ошибка: {e}")
            return 1

    return 0


if __name__ == '__main__':
    sys.exit(main())