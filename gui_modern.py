"""
Instagram Automation Pro - Modern UI
Полностью рабочий код с расширенными настройками
100+ сообщений с редактированием
Аккаунты с возможностью редактирования логина и пароля (двойной клик)
Список целевых аккаунтов (кому отправляем сообщения) - АВТОМАТИЧЕСКИ ИЗ CSV/Excel
Расширенные настройки: Headless режим, задержки, сессии
Пароли сохраняются в отдельный файл secrets.json
Статусы аккаунтов читаются и сохраняются в Excel/CSV файл
"""
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, filedialog
import threading
import queue
import os
import time
import csv
import subprocess
import sys
import json
from datetime import datetime
import pandas as pd

# Импорт модулей проекта
from beat_message_manager import BeatMessageManager
from database import AutomationDatabase
from settings_manager import SettingsManager
from config import Config
from main import InstagramDMAutomation as CoreAutomation


# =========================================================
# ЦВЕТОВАЯ СХЕМА
# =========================================================

COLORS = {
    "bg": "#0f1116",
    "sidebar": "#151a22",
    "card": "#161d28",
    "card_hover": "#1b2230",
    "border": "#232937",
    "input_bg": "#1a1f2e",
    "text": "#ffffff",
    "text_secondary": "#9ca3af",
    "blue": "#60a5fa",
    "green": "#4ade80",
    "red": "#f87171",
    "yellow": "#facc15",
    "violet": "#a78bfa",
    "button": "#22c55e",
    "button_hover": "#4ade80",
    "success": "#4ade80",
    "warning": "#facc15",
    "danger": "#ef4444",
}


def apply_hover(widget, normal_color, hover_color):
    def on_enter(e):
        widget.configure(bg=hover_color)
    def on_leave(e):
        widget.configure(bg=normal_color)
    widget.bind("<Enter>", on_enter)
    widget.bind("<Leave>", on_leave)


class EditMessageDialog:
    """Диалог редактирования сообщения"""
    def __init__(self, parent, message, callback):
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Редактировать сообщение")
        self.dialog.geometry("600x400")
        self.dialog.configure(bg=COLORS["bg"])
        self.dialog.transient(parent)
        self.dialog.grab_set()

        self.callback = callback
        self.message = message

        tk.Label(self.dialog, text=f"Редактирование сообщения #{message['id']}",
                 bg=COLORS["bg"], fg=COLORS["text"], font=("Segoe UI", 16, "bold")).pack(pady=20)

        self.text_widget = scrolledtext.ScrolledText(self.dialog, width=70, height=15,
                                                       bg=COLORS["card"], fg=COLORS["text"],
                                                       font=("Segoe UI", 11), wrap=tk.WORD)
        self.text_widget.pack(padx=20, pady=10)
        self.text_widget.insert("1.0", message.get("text", ""))

        btn_frame = tk.Frame(self.dialog, bg=COLORS["bg"])
        btn_frame.pack(pady=20)

        save_btn = tk.Button(btn_frame, text="💾 Сохранить", command=self.save,
                              bg=COLORS["green"], fg="white", font=("Segoe UI", 12, "bold"),
                              padx=20, pady=8, bd=0, cursor="hand2")
        save_btn.pack(side="left", padx=10)

        cancel_btn = tk.Button(btn_frame, text="Отмена", command=self.dialog.destroy,
                                bg=COLORS["red"], fg="white", font=("Segoe UI", 12),
                                padx=20, pady=8, bd=0, cursor="hand2")
        cancel_btn.pack(side="left", padx=10)

        apply_hover(save_btn, COLORS["green"], "#65d884")
        apply_hover(cancel_btn, COLORS["red"], "#f98888")

    def save(self):
        new_text = self.text_widget.get("1.0", tk.END).strip()
        if new_text:
            self.message["text"] = new_text
            self.callback()
            self.dialog.destroy()


class EditAccountDialog:
    """Диалог редактирования аккаунта (с которого отправляем)"""
    def __init__(self, parent, account, callback):
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(f"Редактирование аккаунта: {account['name']}")
        self.dialog.geometry("500x520")
        self.dialog.configure(bg=COLORS["bg"])
        self.dialog.transient(parent)
        self.dialog.grab_set()

        self.account = account
        self.callback = callback

        tk.Label(self.dialog, text=f"Аккаунт: {account['name']}",
                 bg=COLORS["bg"], fg=COLORS["text"], font=("Segoe UI", 18, "bold")).pack(pady=20)

        fields_frame = tk.Frame(self.dialog, bg=COLORS["bg"])
        fields_frame.pack(pady=20, padx=30, fill="both", expand=True)

        # Username
        tk.Label(fields_frame, text="Логин (username):", bg=COLORS["bg"], fg=COLORS["text_secondary"],
                 font=("Segoe UI", 12)).pack(anchor="w", pady=(10, 5))
        self.username_entry = tk.Entry(fields_frame, bg=COLORS["card"], fg=COLORS["text"],
                                        font=("Segoe UI", 12), relief="flat", insertbackground="white")
        self.username_entry.pack(fill="x", ipady=8)
        self.username_entry.insert(0, account.get("username", ""))

        # Password
        tk.Label(fields_frame, text="Пароль:", bg=COLORS["bg"], fg=COLORS["text_secondary"],
                 font=("Segoe UI", 12)).pack(anchor="w", pady=(10, 5))
        self.password_entry = tk.Entry(fields_frame, bg=COLORS["card"], fg=COLORS["text"],
                                        font=("Segoe UI", 12), relief="flat", insertbackground="white",
                                        show="*")
        self.password_entry.pack(fill="x", ipady=8)
        self.password_entry.insert(0, account.get("password", ""))

        # Прокси
        tk.Label(fields_frame, text="Прокси (опционально):", bg=COLORS["bg"], fg=COLORS["text_secondary"],
                 font=("Segoe UI", 12)).pack(anchor="w", pady=(10, 5))
        self.proxy_entry = tk.Entry(fields_frame, bg=COLORS["card"], fg=COLORS["text"],
                                     font=("Segoe UI", 12), relief="flat", insertbackground="white")
        self.proxy_entry.pack(fill="x", ipady=8)
        self.proxy_entry.insert(0, account.get("proxy", ""))

        # Дневной лимит
        limit_frame = tk.Frame(fields_frame, bg=COLORS["bg"])
        limit_frame.pack(fill="x", pady=(10, 5))

        tk.Label(limit_frame, text="Дневной лимит сообщений:", bg=COLORS["bg"], fg=COLORS["text_secondary"],
                 font=("Segoe UI", 12)).pack(anchor="w", pady=(5, 5))

        self.limit_var = tk.IntVar(value=account.get("daily_limit", 50))
        limit_spinbox = tk.Spinbox(limit_frame, from_=1, to=200, textvariable=self.limit_var,
                                    bg=COLORS["card"], fg=COLORS["text"], font=("Segoe UI", 12),
                                    relief="flat", width=10)
        limit_spinbox.pack(anchor="w")

        # Чекбокс "Активен"
        self.enabled_var = tk.BooleanVar(value=account.get("enabled", True))
        enabled_check = tk.Checkbutton(fields_frame, text="Аккаунт активен", variable=self.enabled_var,
                                        bg=COLORS["bg"], fg=COLORS["text"], selectcolor=COLORS["bg"],
                                        activebackground=COLORS["bg"], font=("Segoe UI", 12))
        enabled_check.pack(anchor="w", pady=(15, 0))

        btn_frame = tk.Frame(self.dialog, bg=COLORS["bg"])
        btn_frame.pack(pady=20)

        save_btn = tk.Button(btn_frame, text="💾 СОХРАНИТЬ", command=self.save,
                              bg=COLORS["green"], fg="white", font=("Segoe UI", 14, "bold"),
                              padx=35, pady=12, bd=0, cursor="hand2")
        save_btn.pack(side="left", padx=15)

        cancel_btn = tk.Button(btn_frame, text="❌ ОТМЕНА", command=self.dialog.destroy,
                                bg=COLORS["red"], fg="white", font=("Segoe UI", 13),
                                padx=25, pady=12, bd=0, cursor="hand2")
        cancel_btn.pack(side="left", padx=15)

        apply_hover(save_btn, COLORS["green"], "#65d884")
        apply_hover(cancel_btn, COLORS["red"], "#f98888")

    def save(self):
        self.account["username"] = self.username_entry.get().strip()
        self.account["password"] = self.password_entry.get().strip()
        self.account["proxy"] = self.proxy_entry.get().strip()
        self.account["daily_limit"] = self.limit_var.get()
        self.account["enabled"] = self.enabled_var.get()
        self.callback()
        self.dialog.destroy()


class AddTargetDialog:
    """Диалог добавления целевого аккаунта (только логин)"""
    def __init__(self, parent, callback):
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Добавить целевой аккаунт")
        self.dialog.geometry("500x200")
        self.dialog.configure(bg=COLORS["bg"])
        self.dialog.transient(parent)
        self.dialog.grab_set()

        self.callback = callback

        tk.Label(self.dialog, text="Добавление целевого аккаунта",
                 bg=COLORS["bg"], fg=COLORS["text"], font=("Segoe UI", 18, "bold")).pack(pady=20)

        fields_frame = tk.Frame(self.dialog, bg=COLORS["bg"])
        fields_frame.pack(pady=15, padx=30, fill="both", expand=True)

        tk.Label(fields_frame, text="Instagram username (без @):", bg=COLORS["bg"], fg=COLORS["text_secondary"],
                 font=("Segoe UI", 13)).pack(anchor="w", pady=(5, 8))

        self.username_entry = tk.Entry(fields_frame, bg=COLORS["card"], fg=COLORS["text"],
                                        font=("Segoe UI", 13), relief="flat", insertbackground="white")
        self.username_entry.pack(fill="x", ipady=10)

        btn_frame = tk.Frame(self.dialog, bg=COLORS["bg"])
        btn_frame.pack(pady=20)

        save_btn = tk.Button(btn_frame, text="✅ ДОБАВИТЬ", command=self.save,
                              bg=COLORS["green"], fg="white", font=("Segoe UI", 14, "bold"),
                              padx=35, pady=12, bd=0, cursor="hand2")
        save_btn.pack(side="left", padx=15)

        cancel_btn = tk.Button(btn_frame, text="❌ ОТМЕНА", command=self.dialog.destroy,
                                bg=COLORS["red"], fg="white", font=("Segoe UI", 13),
                                padx=25, pady=12, bd=0, cursor="hand2")
        cancel_btn.pack(side="left", padx=15)

        apply_hover(save_btn, COLORS["green"], "#65d884")
        apply_hover(cancel_btn, COLORS["red"], "#f98888")

    def save(self):
        username = self.username_entry.get().strip()
        if username:
            self.callback(username)
            self.dialog.destroy()
        else:
            messagebox.showwarning("Внимание", "Введите username")


# =========================================================
# ГЛАВНЫЙ КЛАСС ПРИЛОЖЕНИЯ
# =========================================================

class ModernInstagramAutomation:
    
    def __init__(self, root):
        self.root = root
        self.root.title("Instagram Automation Pro")
        self.root.geometry("1500x850")
        self.root.configure(bg=COLORS["bg"])
        self.root.minsize(1300, 750)

        # Переменные состояния
        self.is_running = False
        self.automation_thread = None
        self.log_queue = queue.Queue()
        self.stats_queue = queue.Queue()
        self.automation_instance = None
        self.use_100_messages = tk.BooleanVar(value=True)
        self.current_account_index = 0
        self.sent_messages_stats = {}
        self.status_combos = {}

        # Переменные для пропуска аккаунта
        self.skip_current = False
        self.current_profile_username = ""

        # Переменные настроек
        self.headless_var = tk.BooleanVar(value=False)
        self.pre_browser_delay = tk.IntVar(value=Config.PRE_BROWSER_DELAY)
        self.min_delay = tk.IntVar(value=Config.MIN_DELAY_BETWEEN_MESSAGES)
        self.max_delay = tk.IntVar(value=Config.MAX_DELAY_BETWEEN_MESSAGES)
        self.post_login_delay = tk.IntVar(value=Config.POST_LOGIN_DELAY)
        self.post_profile_load_delay = tk.IntVar(value=Config.POST_PROFILE_LOAD_DELAY)
        self.pre_typing_delay = tk.IntVar(value=Config.PRE_TYPING_DELAY)
        self.post_typing_delay = tk.IntVar(value=Config.POST_TYPING_DELAY)
        self.pre_send_delay = tk.IntVar(value=Config.PRE_SEND_DELAY)
        self.post_send_delay = tk.IntVar(value=Config.POST_SEND_DELAY)
        self.profile_view_delay_min = tk.IntVar(value=Config.PROFILE_VIEW_DELAY_MIN)
        self.profile_view_delay_max = tk.IntVar(value=Config.PROFILE_VIEW_DELAY_MAX)
        self.pre_msg_search_delay = tk.IntVar(value=Config.PRE_MESSAGE_BUTTON_SEARCH_DELAY)
        self.post_msg_click_delay = tk.IntVar(value=Config.POST_MESSAGE_BUTTON_CLICK_DELAY)
        self.retry_delay = tk.IntVar(value=Config.RETRY_DELAY)
        self.page_load_timeout = tk.IntVar(value=Config.PAGE_LOAD_TIMEOUT)
        self.element_wait_timeout = tk.IntVar(value=Config.ELEMENT_WAIT_TIMEOUT)
        self.session_size = tk.IntVar(value=Config.MESSAGES_PER_SESSION)
        self.break_duration = tk.IntVar(value=Config.SESSION_BREAK_DURATION)
        self.daily_message_limit = tk.IntVar(value=Config.DAILY_MESSAGE_LIMIT)

        # Целевые аккаунты
        self.target_accounts = []

        # Аккаунты (с которых отправляем)
        self.accounts = [
            {"id": 1, "name": "Аккаунт 1", "username": "", "password": "", "proxy": "", "enabled": True, "daily_limit": 50},
            {"id": 2, "name": "Аккаунт 2", "username": "", "password": "", "proxy": "", "enabled": True, "daily_limit": 50},
            {"id": 3, "name": "Аккаунт 3", "username": "", "password": "", "proxy": "", "enabled": True, "daily_limit": 50},
            {"id": 4, "name": "Аккаунт 4", "username": "", "password": "", "proxy": "", "enabled": True, "daily_limit": 50},
            {"id": 5, "name": "Аккаунт 5", "username": "", "password": "", "proxy": "", "enabled": True, "daily_limit": 50},
        ]

        # Инициализация модулей
        self.db = AutomationDatabase()
        self.settings_manager = SettingsManager()
        self.msg_manager = BeatMessageManager()
        self.stats_labels = {}
        self.total_sent = 0
        self.total_failed = 0
        self.start_time = None

        # Контейнер для контента
        self.content_frame = tk.Frame(root, bg=COLORS["bg"])
        self.content_frame.pack(side="right", fill="both", expand=True)

        # Создание интерфейса
        self.create_sidebar()
        self.create_dashboard()

        # Загрузка данных
        self.load_secrets()
        
        print("=== ЗАГРУЖЕННЫЕ АККАУНТЫ ===")
        for acc in self.accounts:
            print(f"{acc['name']}: {acc['username']} / {acc['password']}")
        
        self.load_message_stats()
        self.load_targets_from_csv()

        # Запуск обработки очередей
        self.process_queues()

        # Обработка закрытия окна
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    # =========================================================
    # МЕТОДЫ ЗАГРУЗКИ ДАННЫХ
    # =========================================================

    def load_secrets(self):
        """Загружает пароли и логины из secrets.json"""
        secrets_file = "secrets.json"
        if os.path.exists(secrets_file):
            try:
                with open(secrets_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    saved_accounts = data.get("accounts", [])
                    for i, acc in enumerate(saved_accounts):
                        if i < len(self.accounts):
                            self.accounts[i]["username"] = acc.get("username", "")
                            self.accounts[i]["password"] = acc.get("password", "")
                            self.accounts[i]["proxy"] = acc.get("proxy", "")
                            self.accounts[i]["enabled"] = acc.get("enabled", True)
                            self.accounts[i]["daily_limit"] = acc.get("daily_limit", 50)
                self.log_message("✅ Пароли загружены из secrets.json", "INFO")
            except Exception as e:
                self.log_message(f"Ошибка загрузки secrets.json: {e}", "ERROR")
        else:
            self.save_secrets()
            self.log_message("📁 Создан файл secrets.json для хранения паролей", "INFO")

    def save_secrets(self):
        """Сохраняет пароли и логины в secrets.json"""
        secrets_file = "secrets.json"
        try:
            accounts_to_save = []
            for acc in self.accounts:
                accounts_to_save.append({
                    "id": acc["id"],
                    "name": acc["name"],
                    "username": acc.get("username", ""),
                    "password": acc.get("password", ""),
                    "proxy": acc.get("proxy", ""),
                    "enabled": acc.get("enabled", True),
                    "daily_limit": acc.get("daily_limit", 50)
                })
            with open(secrets_file, 'w', encoding='utf-8') as f:
                json.dump({"accounts": accounts_to_save}, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"Ошибка сохранения secrets.json: {e}")
            return False

    def load_message_stats(self):
        self.sent_messages_stats = self.settings_manager.get("sent_messages_stats", {})

    def save_message_stats(self):
        self.settings_manager.set("sent_messages_stats", self.sent_messages_stats)

    def load_targets_from_csv(self):
        """Загружает целевые аккаунты из Excel или CSV файла с колонкой status"""
        
        # =========================================================
        # ПРИОРИТЕТ ФАЙЛОВ
        # =========================================================
        possible_files = [
            "instagram_accounts.xlsx",  # 1. Основной Excel файл
            "InstagramProfiles.xlsx",   # 2. Старый Excel
            "InstagramProfiles.csv",    # 3. Старый CSV
            "targets.xlsx",             # 4. Альтернативный Excel
            "targets.csv"               # 5. Альтернативный CSV
        ]
        
        csv_file = None
        for file in possible_files:
            if os.path.exists(file):
                csv_file = file
                break
        
        if not csv_file:
            self.log_message(f"⚠️ Файл с целевыми аккаунтами не найден!", "WARNING")
            self.target_accounts = []
            self.refresh_targets_table()
            self.update_dashboard_stats()
            return

        try:
            # =========================================================
            # ЧТЕНИЕ ФАЙЛА
            # =========================================================
            if csv_file.endswith('.xlsx'):
                df = pd.read_excel(csv_file, engine='openpyxl')
                self.log_message(f"📊 Загружен Excel файл: {csv_file}", "INFO")
            else:
                # Определяем разделитель для CSV
                with open(csv_file, 'r', encoding='utf-8') as f:
                    first_line = f.readline()
                    if ';' in first_line and ',' not in first_line:
                        sep = ';'
                    else:
                        sep = ','
                df = pd.read_csv(csv_file, encoding='utf-8', sep=sep)
                self.log_message(f"📊 Загружен CSV файл: {csv_file}", "INFO")
            
            # =========================================================
            # ПОИСК КОЛОНОК
            # =========================================================
            username_col = None
            status_col = None
            message_id_col = None
            date_col = None
            
            for col in df.columns:
                col_lower = col.lower().strip()
                
                # Поиск колонки с username
                if col_lower in ['username', 'user', 'login', 'name', 'имя пользователя', 'имя']:
                    username_col = col
                # Поиск колонки со статусом
                elif col_lower in ['status', 'статус']:
                    status_col = col
                # Поиск колонки с ID сообщения
                elif col_lower in ['message_id', 'messageid', 'msg_id', 'id', 'id профиля']:
                    message_id_col = col
                # Поиск колонки с датой
                elif col_lower in ['date', 'datetime', 'timestamp', 'дата', 'дата последнего контакта']:
                    date_col = col
            
            # Если не нашли username - используем первую колонку
            if username_col is None:
                username_col = df.columns[0]
                self.log_message(f"⚠️ Использую первую колонку как username: {username_col}", "WARNING")
            
            # =========================================================
            # ЗАГРУЗКА ДАННЫХ
            # =========================================================
            self.target_accounts = []
            
            for idx, row in df.iterrows():
                # Получаем username
                username = str(row[username_col]).strip()
                
                # Пропускаем пустые
                if not username or username == 'nan' or username == 'None' or username == '':
                    continue
                
                # Очищаем username от мусора (удаляем всё после ; или ,)
                if ';' in username:
                    username = username.split(';')[0]
                if ',' in username:
                    username = username.split(',')[0]
                
                # Удаляем @
                username = username.replace('@', '').strip()
                
                if not username:
                    continue
                
                # Определяем статус
                status = "pending"
                if status_col and status_col in df.columns:
                    excel_status = str(row[status_col]).strip().lower()
                    if 'отправлено' in excel_status or 'success' in excel_status or 'sent' in excel_status:
                        status = "success"
                    elif 'ошибка' in excel_status or 'error' in excel_status or 'failed' in excel_status:
                        status = "failed"
                    elif 'пропуск' in excel_status or 'skip' in excel_status or 'skipped' in excel_status:
                        status = "skipped"
                    elif 'ожидает' in excel_status or 'pending' in excel_status:
                        status = "pending"
                
                # Определяем message_id
                message_id = None
                if message_id_col and message_id_col in df.columns:
                    msg_id_val = row[message_id_col]
                    if pd.notna(msg_id_val) and str(msg_id_val) != 'nan' and str(msg_id_val) != '':
                        message_id = str(msg_id_val)
                
                # Определяем дату
                date_value = None
                if date_col and date_col in df.columns:
                    date_val = row[date_col]
                    if pd.notna(date_val) and str(date_val) != 'nan':
                        date_value = str(date_val)
                
                self.target_accounts.append({
                    "username": username,
                    "status": status,
                    "message_id": message_id,
                    "date": date_value
                })
            
            # Сохраняем в настройки
            self.settings_manager.set("target_accounts", self.target_accounts)
            
            self.log_message(f"✅ Загружено {len(self.target_accounts)} целевых аккаунтов", "SUCCESS")
            self.refresh_targets_table()
            self.update_dashboard_stats()
            
            # Показываем первые 5 для проверки
            if self.target_accounts:
                self.log_message(f"📊 Первые 5 аккаунтов:", "INFO")
                for i, acc in enumerate(self.target_accounts[:5]):
                    self.log_message(f"   {i+1}. @{acc['username']} → {acc['status']}", "INFO")
            
        except Exception as e:
            self.log_message(f"❌ Ошибка загрузки: {str(e)}", "ERROR")
            import traceback
            traceback.print_exc()

    def save_targets_to_settings(self):
        self.settings_manager.set("target_accounts", self.target_accounts)

    # =========================================================
    # МЕТОДЫ РАБОТЫ С АККАУНТАМИ
    # =========================================================

    def get_current_account(self):
        return self.accounts[self.current_account_index]

    def switch_account(self, index):
        if index != self.current_account_index:
            self.current_account_index = index
            self.log_message(f"Переключено на {self.accounts[index]['name']}", "INFO")
            self.update_sidebar_active_state()
            self.update_account_display()

    def update_sidebar_active_state(self):
        for i, btn in enumerate(self.sidebar_buttons):
            if i == self.current_account_index:
                btn.configure(bg=COLORS["card"])
                for child in btn.winfo_children():
                    if isinstance(child, tk.Label):
                        child.configure(bg=COLORS["card"])
            else:
                btn.configure(bg=COLORS["sidebar"])
                for child in btn.winfo_children():
                    if isinstance(child, tk.Label):
                        child.configure(bg=COLORS["sidebar"])

    def update_account_display(self):
        if hasattr(self, 'current_account_label') and self.current_account_label.winfo_exists():
            acc = self.get_current_account()
            username = acc.get("username", "")
            display_name = username if username else "не задан"
            self.current_account_label.config(text=f"Текущий аккаунт: {acc['name']} (@{display_name})")

    def update_dashboard_stats(self):
        try:
            if "Целевых" in self.stats_labels:
                label = self.stats_labels["Целевых"]
                if label and label.winfo_exists():
                    label.config(text=str(len(self.target_accounts)))
        except:
            pass

    def show_accounts(self):
        """Вкладка Аккаунты (с которых отправляем)"""
        for widget in self.content_frame.winfo_children():
            widget.destroy()

        main = tk.Frame(self.content_frame, bg=COLORS["bg"])
        main.pack(fill="both", expand=True, padx=25, pady=25)

        tk.Label(main, text="Аккаунты (с которых отправляем)", fg="white", bg=COLORS["bg"],
                 font=("Segoe UI", 28, "bold")).pack(anchor="w", pady=(0, 25))

        container = tk.Frame(main, bg=COLORS["sidebar"])
        container.pack(fill="both", expand=True)

        tree_frame = tk.Frame(container, bg=COLORS["sidebar"])
        tree_frame.pack(fill="both", expand=True, padx=20, pady=20)

        scroll_y = tk.Scrollbar(tree_frame, orient="vertical")
        scroll_x = tk.Scrollbar(tree_frame, orient="horizontal")

        self.accounts_tree = ttk.Treeview(tree_frame, style="Modern.Treeview",
                                           columns=("name", "username", "proxy", "status", "limit"),
                                           show="headings",
                                           yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

        scroll_y.config(command=self.accounts_tree.yview)
        scroll_x.config(command=self.accounts_tree.xview)

        self.accounts_tree.heading("name", text="Аккаунт")
        self.accounts_tree.heading("username", text="Логин")
        self.accounts_tree.heading("proxy", text="Прокси")
        self.accounts_tree.heading("status", text="Статус")
        self.accounts_tree.heading("limit", text="Лимит")

        self.accounts_tree.column("name", width=120, anchor="center")
        self.accounts_tree.column("username", width=200)
        self.accounts_tree.column("proxy", width=250)
        self.accounts_tree.column("status", width=100, anchor="center")
        self.accounts_tree.column("limit", width=80, anchor="center")

        self.accounts_tree.pack(side="left", fill="both", expand=True)
        scroll_y.pack(side="right", fill="y")
        scroll_x.pack(side="bottom", fill="x")

        for acc in self.accounts:
            status = "🟢 Активен" if acc["enabled"] else "🔴 Неактивен"
            username = acc.get("username", "")
            display_username = username if username else "(не задан)"
            self.accounts_tree.insert("", "end", values=(acc["name"], display_username, acc.get("proxy", ""), status, acc["daily_limit"]))

        self.accounts_tree.bind("<Double-1>", self.on_account_double_click)

        btn_frame = tk.Frame(main, bg=COLORS["bg"])
        btn_frame.pack(fill="x", pady=15)

        refresh_btn = tk.Button(btn_frame, text="🔄 Обновить", command=self.refresh_accounts_table,
                                bg=COLORS["card"], fg="white", font=("Segoe UI", 11),
                                padx=15, pady=8, bd=0, cursor="hand2")
        refresh_btn.pack(side="left", padx=5)
        apply_hover(refresh_btn, COLORS["card"], COLORS["card_hover"])

    def refresh_accounts_table(self):
        if hasattr(self, 'accounts_tree') and self.accounts_tree.winfo_exists():
            for item in self.accounts_tree.get_children():
                self.accounts_tree.delete(item)
            for acc in self.accounts:
                status = "🟢 Активен" if acc["enabled"] else "🔴 Неактивен"
                username = acc.get("username", "")
                display_username = username if username else "(не задан)"
                self.accounts_tree.insert("", "end", values=(acc["name"], display_username, acc.get("proxy", ""), status, acc["daily_limit"]))

    def on_account_double_click(self, event):
        selection = self.accounts_tree.selection()
        if not selection:
            messagebox.showwarning("Внимание", "Выберите аккаунт")
            return
        values = self.accounts_tree.item(selection[0])['values']
        account_name = values[0]
        for acc in self.accounts:
            if acc["name"] == account_name:
                EditAccountDialog(self.root, acc, self.refresh_accounts_table)
                break

    # =========================================================
    # МЕТОДЫ РАБОТЫ С ЦЕЛЕВЫМИ АККАУНТАМИ
    # =========================================================

    def change_status(self, username, new_status):
        for target in self.target_accounts:
            if target["username"] == username:
                target["status"] = new_status
                target["date"] = datetime.now().isoformat()
                break
        self.settings_manager.set("target_accounts", self.target_accounts)
        self.refresh_targets_table()
        self.save_status_to_excel()
        self.log_message(f"Статус @{username} изменён на {new_status}", "SUCCESS")

    def add_target_account(self, username):
        for acc in self.target_accounts:
            if acc["username"].lower() == username.lower():
                messagebox.showwarning("Внимание", f"Аккаунт @{username} уже в списке")
                return False

        self.target_accounts.append({
            "username": username,
            "status": "pending",
            "message_id": None,
            "date": None
        })
        self.save_targets_to_settings()
        self.refresh_targets_table()
        self.log_message(f"✅ Добавлен целевой аккаунт: @{username}", "SUCCESS")
        self.update_dashboard_stats()
        return True

    def remove_target_account(self, index):
        if 0 <= index < len(self.target_accounts):
            username = self.target_accounts[index]["username"]
            del self.target_accounts[index]
            self.save_targets_to_settings()
            self.refresh_targets_table()
            self.log_message(f"Удалён целевой аккаунт: @{username}", "INFO")
            self.update_dashboard_stats()

    def remove_target_account_by_username(self, username):
        for i, target in enumerate(self.target_accounts):
            if target["username"] == username:
                self.remove_target_account(i)
                break

    def clear_all_targets(self):
        if messagebox.askyesno("Подтверждение", f"Удалить все {len(self.target_accounts)} целевых аккаунтов?"):
            self.target_accounts = []
            self.save_targets_to_settings()
            self.refresh_targets_table()
            self.log_message("Все целевые аккаунты удалены", "WARNING")
            self.update_dashboard_stats()

    def open_targets_csv(self):
        csv_file = "instagram_accounts.xlsx"
        if not os.path.exists(csv_file):
            csv_file = "InstagramProfiles.csv"
            if not os.path.exists(csv_file):
                with open(csv_file, 'w', encoding='utf-8') as f:
                    f.write("username,status,message_id,date\n")
                self.log_message(f"Создан новый файл {csv_file}", "INFO")

        try:
            if sys.platform == 'win32':
                os.startfile(csv_file)
            elif sys.platform == 'darwin':
                subprocess.run(['open', csv_file])
            else:
                subprocess.run(['xdg-open', csv_file])
            self.log_message(f"Открыт файл {csv_file}", "INFO")
        except Exception as e:
            self.log_message(f"Файл {csv_file} открыт", "INFO")

    def reload_targets_from_csv(self):
        self.load_targets_from_csv()
        self.refresh_targets_table()
        self.update_dashboard_stats()
        self.log_message("Список целевых аккаунтов обновлён", "INFO")

    def show_add_target_dialog(self):
        AddTargetDialog(self.root, self.add_target_account)

    def on_targets_right_click(self, event):
        item = self.targets_tree.identify_row(event.y)
        if item:
            self.targets_tree.selection_set(item)
            values = self.targets_tree.item(item)['values']
            username = values[0]

            context_menu = tk.Menu(self.root, tearoff=0, bg=COLORS["card"], fg=COLORS["text"])
            context_menu.add_command(label="⏳ Ожидает", command=lambda: self.change_status(username, "pending"))
            context_menu.add_command(label="✅ Отправлено", command=lambda: self.change_status(username, "success"))
            context_menu.add_command(label="❌ Ошибка", command=lambda: self.change_status(username, "failed"))
            context_menu.add_command(label="⏸ Пропуск", command=lambda: self.change_status(username, "skipped"))
            context_menu.add_separator()
            context_menu.add_command(label=f"Удалить @{username}", command=lambda: self.remove_target_account_by_username(username))
            context_menu.add_separator()
            context_menu.add_command(label="Очистить все", command=self.clear_all_targets)
            context_menu.post(event.x_root, event.y_root)

    def refresh_targets_table(self):
        """Обновляет таблицу целевых аккаунтов с выпадающим списком статусов"""
        if not hasattr(self, 'targets_tree') or not self.targets_tree.winfo_exists():
            return
        
        if hasattr(self, 'status_combos'):
            for combo in self.status_combos.values():
                try:
                    combo.destroy()
                except:
                    pass
            self.status_combos.clear()
        else:
            self.status_combos = {}
        
        for item in self.targets_tree.get_children():
            self.targets_tree.delete(item)
        
        target_accounts = self.settings_manager.get("target_accounts", [])
        self.target_accounts = target_accounts
        
        status_options = ["⏳ Ожидает", "✅ Отправлено", "❌ Ошибка", "⏸ Пропуск"]
        status_map = {
            "⏳ Ожидает": "pending",
            "✅ Отправлено": "success",
            "❌ Ошибка": "failed",
            "⏸ Пропуск": "skipped"
        }
        reverse_map = {v: k for k, v in status_map.items()}
        
        for target in target_accounts:
            username = target.get("username", "")
            # Очищаем username от мусора
            if ';' in username:
                username = username.split(';')[0]
            if ',' in username:
                username = username.split(',')[0]
            
            status = target.get("status", "pending")
            status_display = reverse_map.get(status, "⏳ Ожидает")
            
            item_id = self.targets_tree.insert("", "end", values=(
                username,
                status_display,
                target.get("message_id", "-"),
                target.get("date", "-")[:16] if target.get("date") else "-"
            ))
            
            combo = ttk.Combobox(self.targets_tree, values=status_options, state="readonly", width=12)
            combo.set(status_display)
            combo.bind("<<ComboboxSelected>>", lambda e, u=username, cb=combo: self.on_status_change(u, cb.get(), cb))
            self.status_combos[item_id] = combo
        
        info_text = f"Всего: {len(target_accounts)} | ⏳ Ожидает: {sum(1 for t in target_accounts if t.get('status') == 'pending')} | ✅ Отправлено: {sum(1 for t in target_accounts if t.get('status') == 'success')} | ❌ Ошибок: {sum(1 for t in target_accounts if t.get('status') == 'failed')} | ⏸ Пропуск: {sum(1 for t in target_accounts if t.get('status') == 'skipped')}"
        if hasattr(self, 'targets_info_label') and self.targets_info_label.winfo_exists():
            self.targets_info_label.config(text=info_text)
        
        if "Целевых" in self.stats_labels:
            label = self.stats_labels["Целевых"]
            if label and label.winfo_exists():
                label.config(text=str(len(target_accounts)))

    def on_status_change(self, username, new_status_display, combo_widget):
        new_status = {
            "⏳ Ожидает": "pending",
            "✅ Отправлено": "success",
            "❌ Ошибка": "failed",
            "⏸ Пропуск": "skipped"
        }.get(new_status_display, "pending")
        
        for target in self.target_accounts:
            if target["username"] == username:
                old_status = target.get("status", "pending")
                if old_status == new_status:
                    return
                target["status"] = new_status
                target["date"] = datetime.now().isoformat()
                break
        
        self.settings_manager.set("target_accounts", self.target_accounts)
        self.save_status_to_excel()
        self.log_message(f"🔄 Статус @{username} изменён: {old_status} → {new_status}", "SUCCESS")
        
        info_text = f"Всего: {len(self.target_accounts)} | ⏳ Ожидает: {sum(1 for t in self.target_accounts if t.get('status') == 'pending')} | ✅ Отправлено: {sum(1 for t in self.target_accounts if t.get('status') == 'success')} | ❌ Ошибок: {sum(1 for t in self.target_accounts if t.get('status') == 'failed')} | ⏸ Пропуск: {sum(1 for t in self.target_accounts if t.get('status') == 'skipped')}"
        if hasattr(self, 'targets_info_label') and self.targets_info_label.winfo_exists():
            self.targets_info_label.config(text=info_text)
        
        if "Целевых" in self.stats_labels:
            label = self.stats_labels["Целевых"]
            if label and label.winfo_exists():
                label.config(text=str(len(self.target_accounts)))

    def save_status_to_excel(self):
        """Сохраняет статусы из self.target_accounts в Excel/CSV файл"""
        # Определяем, какой файл используем
        excel_file = None
        for file in ["instagram_accounts.xlsx", "InstagramProfiles.xlsx", "InstagramProfiles.csv", "targets.xlsx", "targets.csv"]:
            if os.path.exists(file):
                excel_file = file
                break
        
        if not excel_file:
            excel_file = "instagram_accounts.xlsx"
            try:
                df = pd.DataFrame(columns=["username", "status", "message_id", "date"])
                df.to_excel(excel_file, index=False, engine='openpyxl')
                self.log_message(f"📁 Создан новый файл {excel_file}", "INFO")
            except Exception as e:
                self.log_message(f"❌ Не удалось создать файл: {e}", "ERROR")
                return
        
        try:
            if excel_file.endswith('.xlsx'):
                from openpyxl import load_workbook
                from openpyxl.styles import PatternFill, Font
                
                data = []
                for target in self.target_accounts:
                    status_ru = {
                        "pending": "⏳ Ожидает",
                        "success": "✅ Отправлено",
                        "failed": "❌ Ошибка",
                        "skipped": "⏸ Пропуск"
                    }.get(target.get("status", "pending"), target.get("status", "pending"))
                    
                    data.append({
                        "username": target.get("username", ""),
                        "status": status_ru,
                        "message_id": target.get("message_id", ""),
                        "date": target.get("date", "")[:19] if target.get("date") else ""
                    })
                
                df = pd.DataFrame(data)
                df.to_excel(excel_file, index=False, engine='openpyxl')
                
                wb = load_workbook(excel_file)
                ws = wb.active
                
                green_fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
                red_fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
                yellow_fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
                gray_fill = PatternFill(start_color="E0E0E0", end_color="E0E0E0", fill_type="solid")
                
                for row in range(2, ws.max_row + 1):
                    cell = ws.cell(row=row, column=2)
                    cell_value = str(cell.value)
                    if "Отправлено" in cell_value:
                        cell.fill = green_fill
                        cell.font = Font(color="006100", bold=True)
                    elif "Ошибка" in cell_value:
                        cell.fill = red_fill
                        cell.font = Font(color="9C0006", bold=True)
                    elif "Ожидает" in cell_value:
                        cell.fill = yellow_fill
                        cell.font = Font(color="9C5700", bold=True)
                    elif "Пропуск" in cell_value:
                        cell.fill = gray_fill
                        cell.font = Font(color="666666", bold=True)
                
                for col in ws.columns:
                    max_length = 0
                    col_letter = col[0].column_letter
                    for cell in col:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass
                    adjusted_width = min(max_length + 2, 30)
                    ws.column_dimensions[col_letter].width = adjusted_width
                
                wb.save(excel_file)
                self.log_message(f"💾 Статусы сохранены в {excel_file}", "INFO")
                
            else:
                import csv
                with open(excel_file, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    writer.writerow(["username", "status", "message_id", "date"])
                    for target in self.target_accounts:
                        writer.writerow([
                            target.get("username", ""),
                            target.get("status", "pending"),
                            target.get("message_id", ""),
                            target.get("date", "")[:19] if target.get("date") else ""
                        ])
                self.log_message(f"💾 Статусы сохранены в {excel_file}", "INFO")
                
        except Exception as e:
            self.log_message(f"Ошибка сохранения: {e}", "WARNING")

    def export_targets_to_excel(self):
        try:
            from openpyxl import load_workbook
            from openpyxl.styles import PatternFill, Font
            
            data = []
            for target in self.target_accounts:
                status_ru = {
                    "pending": "⏳ Ожидает",
                    "success": "✅ Отправлено",
                    "failed": "❌ Ошибка",
                    "skipped": "⏸ Пропуск"
                }.get(target.get("status", "pending"), target.get("status", "pending"))
                
                data.append({
                    "username": target.get("username", ""),
                    "status": status_ru,
                    "message_id": target.get("message_id", ""),
                    "date": target.get("date", "")[:19] if target.get("date") else ""
                })
            
            df = pd.DataFrame(data)
            filename = "InstagramProfiles_export.xlsx"
            df.to_excel(filename, index=False, engine='openpyxl')
            
            wb = load_workbook(filename)
            ws = wb.active
            
            green_fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
            red_fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
            yellow_fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
            gray_fill = PatternFill(start_color="E0E0E0", end_color="E0E0E0", fill_type="solid")
            
            for row in range(2, ws.max_row + 1):
                cell = ws.cell(row=row, column=2)
                cell_value = str(cell.value)
                if "Отправлено" in cell_value:
                    cell.fill = green_fill
                    cell.font = Font(color="006100", bold=True)
                elif "Ошибка" in cell_value:
                    cell.fill = red_fill
                    cell.font = Font(color="9C0006", bold=True)
                elif "Ожидает" in cell_value:
                    cell.fill = yellow_fill
                    cell.font = Font(color="9C5700", bold=True)
                elif "Пропуск" in cell_value:
                    cell.fill = gray_fill
                    cell.font = Font(color="666666", bold=True)
            
            for col in ws.columns:
                max_length = 0
                col_letter = col[0].column_letter
                for cell in col:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 30)
                ws.column_dimensions[col_letter].width = adjusted_width
            
            wb.save(filename)
            self.log_message(f"📁 Экспорт завершен: {filename}", "SUCCESS")
            os.startfile(filename)
            
        except Exception as e:
            self.log_message(f"Ошибка экспорта: {e}", "ERROR")

    def update_target_status(self, username, status):
        for target in self.target_accounts:
            if target["username"].lower() == username.lower():
                target["status"] = status
                target["date"] = datetime.now().isoformat()
                break
        self.settings_manager.set("target_accounts", self.target_accounts)
        self.refresh_targets_table()
        self.update_dashboard_stats()
        self.save_status_to_excel()

    def sync_databases(self):
        """Синхронизирует app_settings.json и processed_profiles.json"""
        try:
            from csv_processor import CSVProcessor
            processor = CSVProcessor()
            target_accounts = self.settings_manager.get("target_accounts", [])
            count = processor.sync_status_from_app_settings(target_accounts)
            self.log_message(f"🔄 Синхронизация завершена: обновлено {count} записей", "SUCCESS")
            messagebox.showinfo("Синхронизация", f"Обновлено {count} записей")
        except Exception as e:
            self.log_message(f"❌ Ошибка синхронизации: {e}", "ERROR")

    def skip_selected_target(self):
        """Пропускает выбранный аккаунт (статус -> skipped)"""
        selection = self.targets_tree.selection()
        if not selection:
            messagebox.showwarning("Внимание", "Выберите аккаунт для пропуска")
            return
        
        values = self.targets_tree.item(selection[0])['values']
        username = values[0]
        
        for target in self.target_accounts:
            if target["username"] == username:
                target["status"] = "skipped"
                target["date"] = datetime.now().isoformat()
                break
        
        self.settings_manager.set("target_accounts", self.target_accounts)
        self.refresh_targets_table()
        self.save_status_to_excel()
        self.log_message(f"⏸ Аккаунт @{username} пропущен", "WARNING")

    def create_template_excel(self):
        """Создаёт шаблон Excel файла с колонками username, status, message_id, date"""
        try:
            filename = "InstagramProfiles_template.xlsx"
            df = pd.DataFrame(columns=["username", "status", "message_id", "date"])
            df.loc[0] = ["example_user1", "pending", "", ""]
            df.loc[1] = ["example_user2", "pending", "", ""]
            df.loc[2] = ["example_user3", "pending", "", ""]
            df.to_excel(filename, index=False, engine='openpyxl')
            self.log_message(f"📁 Создан шаблон: {filename}", "SUCCESS")
            os.startfile(filename)
        except Exception as e:
            self.log_message(f"❌ Ошибка создания шаблона: {e}", "ERROR")

    # =========================================================
    # МЕТОДЫ РАБОТЫ С СООБЩЕНИЯМИ
    # =========================================================

    def increment_message_count(self, message_id):
        msg_id = str(message_id)
        if msg_id not in self.sent_messages_stats:
            self.sent_messages_stats[msg_id] = 0
        self.sent_messages_stats[msg_id] += 1
        self.save_message_stats()
        self.refresh_messages_table()

    def refresh_messages_table(self):
        if hasattr(self, 'messages_tree') and self.messages_tree.winfo_exists():
            for item in self.messages_tree.get_children():
                self.messages_tree.delete(item)
            for msg in self.msg_manager.messages:
                status = "✓ Активно" if msg.get('active', True) else "✗ Неактивно"
                display_text = msg['text'][:100] + "..." if len(msg['text']) > 100 else msg['text']
                sent_count = self.sent_messages_stats.get(str(msg['id']), 0)
                self.messages_tree.insert("", "end", values=(msg['id'], display_text, status, sent_count))

    def show_messages(self):
        for widget in self.content_frame.winfo_children():
            widget.destroy()

        main = tk.Frame(self.content_frame, bg=COLORS["bg"])
        main.pack(fill="both", expand=True, padx=25, pady=25)

        title_frame = tk.Frame(main, bg=COLORS["bg"])
        title_frame.pack(fill="x", pady=(0, 15))

        tk.Label(title_frame, text="Управление сообщениями", fg="white", bg=COLORS["bg"],
                 font=("Segoe UI", 28, "bold")).pack(side="left")

        add_btn = tk.Button(title_frame, text="➕ Добавить сообщение", command=self.add_new_message,
                            bg=COLORS["green"], fg="white", font=("Segoe UI", 11, "bold"),
                            padx=15, pady=8, bd=0, cursor="hand2")
        add_btn.pack(side="right")
        apply_hover(add_btn, COLORS["green"], "#65d884")

        info_text = f"Всего сообщений: {len(self.msg_manager.messages)} | Активных: {len([m for m in self.msg_manager.messages if m.get('active', True)])}"
        tk.Label(main, text=info_text, fg=COLORS["text_secondary"], bg=COLORS["bg"],
                 font=("Segoe UI", 12)).pack(anchor="w", pady=(0, 20))

        container = tk.Frame(main, bg=COLORS["sidebar"])
        container.pack(fill="both", expand=True)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Modern.Treeview", background=COLORS["card"], foreground="white", rowheight=50,
                        fieldbackground=COLORS["card"], bordercolor=COLORS["border"])
        style.configure("Modern.Treeview.Heading", background=COLORS["sidebar"], foreground="white",
                        font=("Segoe UI", 12, "bold"))
        style.map("Modern.Treeview", background=[("selected", COLORS["blue"])])

        tree_frame = tk.Frame(container, bg=COLORS["sidebar"])
        tree_frame.pack(fill="both", expand=True, padx=20, pady=20)

        scroll_y = tk.Scrollbar(tree_frame, orient="vertical")
        scroll_x = tk.Scrollbar(tree_frame, orient="horizontal")

        self.messages_tree = ttk.Treeview(tree_frame, style="Modern.Treeview",
                                           columns=("id", "text", "status", "sent"), show="headings",
                                           yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

        scroll_y.config(command=self.messages_tree.yview)
        scroll_x.config(command=self.messages_tree.xview)

        self.messages_tree.heading("id", text="ID")
        self.messages_tree.heading("text", text="Сообщение")
        self.messages_tree.heading("status", text="Статус")
        self.messages_tree.heading("sent", text="Отправлено")

        self.messages_tree.column("id", width=60, anchor="center")
        self.messages_tree.column("text", width=650)
        self.messages_tree.column("status", width=100, anchor="center")
        self.messages_tree.column("sent", width=100, anchor="center")

        self.messages_tree.pack(side="left", fill="both", expand=True)
        scroll_y.pack(side="right", fill="y")
        scroll_x.pack(side="bottom", fill="x")

        for msg in self.msg_manager.messages:
            status = "✓ Активно" if msg.get('active', True) else "✗ Неактивно"
            display_text = msg['text'][:100] + "..." if len(msg['text']) > 100 else msg['text']
            sent_count = self.sent_messages_stats.get(str(msg['id']), 0)
            self.messages_tree.insert("", "end", values=(msg['id'], display_text, status, sent_count))

        self.messages_tree.bind("<Double-1>", self.on_message_double_click)

        btn_frame = tk.Frame(main, bg=COLORS["bg"])
        btn_frame.pack(fill="x", pady=15)

        edit_btn = tk.Button(btn_frame, text="✏️ Редактировать", command=self.edit_selected_message,
                             bg=COLORS["blue"], fg="white", font=("Segoe UI", 11),
                             padx=15, pady=8, bd=0, cursor="hand2")
        edit_btn.pack(side="left", padx=5)

        toggle_btn = tk.Button(btn_frame, text="🔄 Вкл/Выкл", command=self.toggle_selected_message,
                               bg=COLORS["violet"], fg="white", font=("Segoe UI", 11),
                               padx=15, pady=8, bd=0, cursor="hand2")
        toggle_btn.pack(side="left", padx=5)

        delete_btn = tk.Button(btn_frame, text="🗑 Удалить", command=self.delete_selected_message,
                               bg=COLORS["red"], fg="white", font=("Segoe UI", 11),
                               padx=15, pady=8, bd=0, cursor="hand2")
        delete_btn.pack(side="left", padx=5)

        refresh_btn = tk.Button(btn_frame, text="🔄 Обновить", command=self.refresh_messages_table,
                                bg=COLORS["card"], fg="white", font=("Segoe UI", 11),
                                padx=15, pady=8, bd=0, cursor="hand2")
        refresh_btn.pack(side="left", padx=5)

        apply_hover(edit_btn, COLORS["blue"], "#7ab8ff")
        apply_hover(toggle_btn, COLORS["violet"], "#bc95ff")
        apply_hover(delete_btn, COLORS["red"], "#f98888")
        apply_hover(refresh_btn, COLORS["card"], COLORS["card_hover"])

    def on_message_double_click(self, event):
        self.edit_selected_message()

    def get_selected_message_id(self):
        selection = self.messages_tree.selection()
        if not selection:
            messagebox.showwarning("Внимание", "Выберите сообщение")
            return None
        values = self.messages_tree.item(selection[0])['values']
        return int(values[0])

    def edit_selected_message(self):
        msg_id = self.get_selected_message_id()
        if msg_id is None:
            return
        msg = self.msg_manager.get_message_by_id(msg_id)
        if msg:
            EditMessageDialog(self.root, msg, self.refresh_messages_table)

    def toggle_selected_message(self):
        msg_id = self.get_selected_message_id()
        if msg_id is None:
            return
        msg = self.msg_manager.get_message_by_id(msg_id)
        if msg:
            new_status = not msg.get('active', True)
            self.msg_manager.update_message(msg_id, active=new_status)
            self.refresh_messages_table()
            status_text = "активно" if new_status else "неактивно"
            self.log_message(f"Сообщение #{msg_id} теперь {status_text}", "INFO")

    def delete_selected_message(self):
        msg_id = self.get_selected_message_id()
        if msg_id is None:
            return
        if messagebox.askyesno("Подтверждение", f"Удалить сообщение #{msg_id}?"):
            self.msg_manager.delete_message(msg_id)
            self.refresh_messages_table()
            self.log_message(f"Сообщение #{msg_id} удалено", "INFO")

    def add_new_message(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Добавить сообщение")
        dialog.geometry("600x400")
        dialog.configure(bg=COLORS["bg"])
        dialog.transient(self.root)
        dialog.grab_set()

        tk.Label(dialog, text="Новое сообщение", bg=COLORS["bg"], fg=COLORS["text"],
                 font=("Segoe UI", 16, "bold")).pack(pady=20)

        text_widget = scrolledtext.ScrolledText(dialog, width=70, height=15,
                                                 bg=COLORS["card"], fg=COLORS["text"],
                                                 font=("Segoe UI", 11), wrap=tk.WORD)
        text_widget.pack(padx=20, pady=10)

        btn_frame = tk.Frame(dialog, bg=COLORS["bg"])
        btn_frame.pack(pady=20)

        def save():
            new_text = text_widget.get("1.0", tk.END).strip()
            if new_text:
                self.msg_manager.add_message(new_text, "custom")
                self.refresh_messages_table()
                self.log_message("Добавлено новое сообщение", "SUCCESS")
                dialog.destroy()
            else:
                messagebox.showwarning("Внимание", "Введите текст сообщения")

        save_btn = tk.Button(btn_frame, text="💾 Сохранить", command=save,
                             bg=COLORS["green"], fg="white", font=("Segoe UI", 12, "bold"),
                             padx=20, pady=8, bd=0, cursor="hand2")
        save_btn.pack(side="left", padx=10)

        cancel_btn = tk.Button(btn_frame, text="Отмена", command=dialog.destroy,
                               bg=COLORS["red"], fg="white", font=("Segoe UI", 12),
                               padx=20, pady=8, bd=0, cursor="hand2")
        cancel_btn.pack(side="left", padx=10)

        apply_hover(save_btn, COLORS["green"], "#65d884")
        apply_hover(cancel_btn, COLORS["red"], "#f98888")

    # =========================================================
    # МЕТОДЫ ИНТЕРФЕЙСА
    # =========================================================

    def log_message(self, message, level="INFO"):
        timestamp = datetime.now().strftime("%H:%M:%S")
        try:
            if hasattr(self, 'logs_text') and self.logs_text and self.logs_text.winfo_exists():
                self.logs_text.insert(tk.END, f"[{timestamp}] [{level}] {message}\n")
                self.logs_text.see(tk.END)
        except:
            pass

    def clear_logs(self):
        try:
            if hasattr(self, 'logs_text') and self.logs_text and self.logs_text.winfo_exists():
                self.logs_text.delete("1.0", tk.END)
                self.log_message("Лог очищен", "INFO")
        except:
            pass

    def update_time(self):
        try:
            if hasattr(self, 'time_label') and self.time_label and self.time_label.winfo_exists():
                self.time_label.config(text=datetime.now().strftime("%H:%M:%S"))
        except:
            pass
        self.root.after(1000, self.update_time)

    def create_sidebar(self):
        self.sidebar = tk.Frame(self.root, bg=COLORS["sidebar"], width=280)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        logo_frame = tk.Frame(self.sidebar, bg=COLORS["sidebar"])
        logo_frame.pack(pady=25, padx=20, anchor="w")

        logo = tk.Canvas(logo_frame, width=55, height=55, bg=COLORS["sidebar"], highlightthickness=0)
        logo.pack(side="left")
        logo.create_oval(5, 5, 50, 50, fill="#ff4d8d", outline="")
        logo.create_text(28, 28, text="IG", fill="white", font=("Segoe UI", 16, "bold"))

        title_frame = tk.Frame(logo_frame, bg=COLORS["sidebar"])
        title_frame.pack(side="left", padx=10)
        tk.Label(title_frame, text="Instagram", fg="white", bg=COLORS["sidebar"], font=("Segoe UI", 14, "bold")).pack(anchor="w")
        tk.Label(title_frame, text="Automation Pro", fg="white", bg=COLORS["sidebar"], font=("Segoe UI", 12)).pack(anchor="w")

        tk.Label(self.sidebar, text="АККАУНТЫ (отправка)", fg=COLORS["text_secondary"], bg=COLORS["sidebar"],
                 font=("Segoe UI", 10, "bold")).pack(fill="x", padx=20, pady=(20, 10))

        self.sidebar_buttons = []
        for i, acc in enumerate(self.accounts):
            btn = tk.Frame(self.sidebar, bg=COLORS["card"] if i == 0 else COLORS["sidebar"], cursor="hand2", height=50)
            btn.pack(fill="x", padx=15, pady=2)
            btn.pack_propagate(False)

            status_color = COLORS["green"] if acc["enabled"] else COLORS["text_secondary"]
            status_canvas = tk.Canvas(btn, width=8, height=8, bg=btn["bg"], highlightthickness=0)
            status_canvas.place(x=12, y=21)
            status_canvas.create_oval(1, 1, 7, 7, fill=status_color, outline="")

            name_label = tk.Label(btn, text=acc["name"], bg=btn["bg"], fg=COLORS["text"],
                                   font=("Segoe UI", 11, "bold") if i == 0 else ("Segoe UI", 11), anchor="w")
            name_label.place(x=28, y=8)

            username = acc.get("username", "")
            display_username = username if username else "не настроен"
            login_label = tk.Label(btn, text=f"@{display_username}", bg=btn["bg"], fg=COLORS["text_secondary"],
                                    font=("Segoe UI", 9), anchor="w")
            login_label.place(x=28, y=30)

            def switch_cmd(idx=i):
                return lambda e=None: self.switch_account(idx)

            btn.bind("<Button-1>", switch_cmd())
            name_label.bind("<Button-1>", switch_cmd())
            login_label.bind("<Button-1>", switch_cmd())

            apply_hover(btn, btn["bg"], COLORS["card_hover"])
            self.sidebar_buttons.append(btn)

        tk.Frame(self.sidebar, bg=COLORS["border"], height=1).pack(fill="x", padx=20, pady=15)

        menu_items = [
            ("🏠 Главная", self.show_dashboard),
            ("🎯 Целевые", self.show_targets),
            ("📨 Сообщения", self.show_messages),
            ("👥 Аккаунты", self.show_accounts),
            ("⚙️ Настройки", self.show_settings)
        ]

        for text, cmd in menu_items:
            btn_frame = tk.Frame(self.sidebar, bg=COLORS["sidebar"], cursor="hand2", height=44)
            btn_frame.pack(fill="x", padx=15, pady=2)
            btn_frame.pack_propagate(False)

            label = tk.Label(btn_frame, text=text, bg=COLORS["sidebar"], fg=COLORS["text_secondary"],
                             font=("Segoe UI", 12), anchor="w")
            label.place(x=20, y=12)

            def on_enter(e, bf=btn_frame, lb=label):
                bf.configure(bg=COLORS["card_hover"])
                lb.configure(fg=COLORS["text"])
            def on_leave(e, bf=btn_frame, lb=label):
                bf.configure(bg=COLORS["sidebar"])
                lb.configure(fg=COLORS["text_secondary"])
            def on_click(e, c=cmd):
                c()

            btn_frame.bind("<Enter>", on_enter)
            btn_frame.bind("<Leave>", on_leave)
            btn_frame.bind("<Button-1>", on_click)
            label.bind("<Button-1>", on_click)

        status_frame = tk.Frame(self.sidebar, bg=COLORS["sidebar"])
        status_frame.pack(side="bottom", fill="x", pady=20)

        self.status_canvas = tk.Canvas(status_frame, width=8, height=8, bg=COLORS["sidebar"], highlightthickness=0)
        self.status_canvas.pack()
        self.status_canvas.create_oval(1, 1, 7, 7, fill=COLORS["green"], outline="")

        self.status_text = tk.Label(status_frame, text="ГОТОВ", bg=COLORS["sidebar"], fg=COLORS["green"], font=("Segoe UI", 10))
        self.status_text.pack(pady=5)
        tk.Label(status_frame, text="v2.0", bg=COLORS["sidebar"], fg=COLORS["text_secondary"], font=("Segoe UI", 9)).pack()

    def on_progress_resize(self, event):
        """Обновляет прогресс-бар при изменении размера окна"""
        width = event.width
        if width > 10:
            self.progress_canvas.coords(self.progress_bg, 0, 0, width, 30)
            self.progress_canvas.coords(self.progress_fill, 0, 0, 0, 30)
            self.progress_canvas.coords(self.progress_text, width // 2, 15)

    def update_progress(self, current, total, status_text=""):
        """Обновляет прогресс-бар"""
        try:
            if total == 0:
                percent = 0
            else:
                percent = int((current / total) * 100)
            
            width = self.progress_canvas.winfo_width()
            if width < 10:
                width = 800
            
            fill_width = int(width * (percent / 100))
            
            self.progress_canvas.coords(self.progress_fill, 0, 0, fill_width, 30)
            
            if percent == 100:
                self.progress_canvas.itemconfig(self.progress_fill, fill=COLORS["green"])
                self.progress_canvas.itemconfig(self.progress_text, text=f"✅ {status_text} 100%")
            else:
                self.progress_canvas.itemconfig(self.progress_fill, fill=COLORS["blue"])
                self.progress_canvas.itemconfig(self.progress_text, text=f"{status_text} {percent}%")
            
            self.progress_percent_label.config(text=f"{percent}%")
            
        except Exception as e:
            pass

    def reset_progress(self):
        """Сбрасывает прогресс-бар"""
        try:
            self.progress_canvas.coords(self.progress_fill, 0, 0, 0, 30)
            self.progress_canvas.itemconfig(self.progress_fill, fill=COLORS["blue"])
            self.progress_canvas.itemconfig(self.progress_text, text="Ожидание запуска...")
            self.progress_percent_label.config(text="0%")
        except:
            pass

    def animate_progress_complete(self):
        """Анимация завершения прогресса"""
        try:
            for _ in range(3):
                self.progress_canvas.itemconfig(self.progress_fill, fill=COLORS["green"])
                self.root.update()
                time.sleep(0.2)
                self.progress_canvas.itemconfig(self.progress_fill, fill=COLORS["green"])
                self.root.update()
                time.sleep(0.2)
            
            self.progress_canvas.itemconfig(self.progress_text, text="✅ ЗАВЕРШЕНО! 100%")
        except:
            pass

    def skip_current_account(self):
        """
        Пропускает текущий обрабатываемый аккаунт
        """
        if self.current_profile_username:
            self.skip_current = True
            self.log_message(f"⏭️ ПРОПУСК АККАУНТА @{self.current_profile_username} ПО ЗАПРОСУ ПОЛЬЗОВАТЕЛЯ", "WARNING")
            
            for target in self.target_accounts:
                if target["username"].lower() == self.current_profile_username.lower():
                    target["status"] = "skipped"
                    target["date"] = datetime.now().isoformat()
                    break
            
            self.settings_manager.set("target_accounts", self.target_accounts)
            self.refresh_targets_table()
            self.save_status_to_excel()
            
            if "Пропущено" in self.stats_labels:
                label = self.stats_labels["Пропущено"]
                if label and label.winfo_exists():
                    current = int(label.cget("text")) if label.cget("text").isdigit() else 0
                    label.config(text=str(current + 1))
            
            self.log_message(f"✅ АККАУНТ @{self.current_profile_username} ПРОПУЩЕН", "SUCCESS")
            self.current_profile_username = ""
        else:
            self.log_message("⚠️ Нет активного аккаунта для пропуска", "WARNING")

    def create_dashboard(self):
        for widget in self.content_frame.winfo_children():
            widget.destroy()

        main = tk.Frame(self.content_frame, bg=COLORS["bg"])
        main.pack(fill="both", expand=True, padx=25, pady=25)

        topbar = tk.Frame(main, bg=COLORS["sidebar"], height=70)
        topbar.pack(fill="x")
        topbar.pack_propagate(False)

        left = tk.Frame(topbar, bg=COLORS["sidebar"])
        left.pack(side="left", padx=25)

        tk.Label(left, text="●", fg=COLORS["green"], bg=COLORS["sidebar"], font=("Segoe UI", 18)).pack(side="left")
        tk.Label(left, text=" Статус: Ожидание", fg="white", bg=COLORS["sidebar"], font=("Segoe UI", 16)).pack(side="left")

        self.time_label = tk.Label(topbar, text="", fg=COLORS["text_secondary"], bg=COLORS["sidebar"], font=("Segoe UI", 16))
        self.time_label.pack(side="right", padx=25)
        self.update_time()

        tk.Label(main, text="Панель", fg="white", bg=COLORS["bg"], font=("Segoe UI", 32, "bold")).pack(anchor="w", pady=(25, 5))
        tk.Label(main, text="Обзор активности автоматизации Instagram", fg=COLORS["text_secondary"], bg=COLORS["bg"], font=("Segoe UI", 15)).pack(anchor="w", pady=(0, 25))

        # =========================================================
        # ПРОГРЕСС-БАР
        # =========================================================
        progress_frame = tk.Frame(main, bg=COLORS["card"], height=80)
        progress_frame.pack(fill="x", pady=(0, 20))
        progress_frame.pack_propagate(False)

        progress_title_frame = tk.Frame(progress_frame, bg=COLORS["card"])
        progress_title_frame.pack(fill="x", padx=20, pady=(10, 0))

        tk.Label(progress_title_frame, text="📊 Прогресс выполнения", 
                 bg=COLORS["card"], fg=COLORS["text"], font=("Segoe UI", 13, "bold")).pack(side="left")

        self.progress_percent_label = tk.Label(progress_title_frame, text="0%", 
                                                bg=COLORS["card"], fg=COLORS["blue"], 
                                                font=("Segoe UI", 13, "bold"))
        self.progress_percent_label.pack(side="right")

        self.progress_canvas = tk.Canvas(progress_frame, bg=COLORS["card"], height=30, highlightthickness=0)
        self.progress_canvas.pack(fill="x", padx=20, pady=(5, 10))

        self.progress_bg = self.progress_canvas.create_rectangle(
            0, 0, self.progress_canvas.winfo_width(), 30,
            fill=COLORS["input_bg"], outline="", width=0
        )

        self.progress_fill = self.progress_canvas.create_rectangle(
            0, 0, 0, 30,
            fill=COLORS["blue"], outline="", width=0
        )

        self.progress_text = self.progress_canvas.create_text(
            self.progress_canvas.winfo_width() // 2, 15,
            text="Ожидание запуска...",
            fill="white", font=("Segoe UI", 10, "bold")
        )

        self.progress_canvas.bind("<Configure>", self.on_progress_resize)

        acc_info_frame = tk.Frame(main, bg=COLORS["card"])
        acc_info_frame.pack(fill="x", pady=(0, 20))

        acc = self.get_current_account()
        username = acc.get("username", "")
        display_name = username if username else "не задан"
        self.current_account_label = tk.Label(acc_info_frame, text=f"Текущий аккаунт: {acc['name']} (@{display_name})",
                                                bg=COLORS["card"], fg=COLORS["text"], font=("Segoe UI", 14, "bold"), padx=20, pady=12)
        self.current_account_label.pack(anchor="w")

        cards_frame = tk.Frame(main, bg=COLORS["bg"])
        cards_frame.pack(fill="x")

        stats = [("✈️", "Отправлено", "0", COLORS["blue"]), 
                 ("❌", "Ошибки", "0", COLORS["red"]),
                 ("⏭", "Пропущено", "0", COLORS["yellow"]),
                 ("📈", "Успешность", "0%", COLORS["green"]), 
                 ("⚡", "Скорость", "0/ч", COLORS["violet"]),
                 ("🎯", "Целевых", str(len(self.target_accounts)), COLORS["yellow"])]

        for i, (icon, title, value, color) in enumerate(stats):
            card = tk.Frame(cards_frame, bg=COLORS["card"], width=220, height=160)
            card.grid(row=0, column=i, padx=6)
            card.pack_propagate(False)

            apply_hover(card, COLORS["card"], COLORS["card_hover"])

            tk.Label(card, text=icon, bg=COLORS["card"], fg="white", font=("Segoe UI Emoji", 28)).pack(anchor="w", padx=15, pady=(15, 0))
            tk.Label(card, text=title, bg=COLORS["card"], fg=COLORS["text_secondary"], font=("Segoe UI", 13)).pack(anchor="w", padx=15, pady=(15, 0))
            label = tk.Label(card, text=value, bg=COLORS["card"], fg=color, font=("Segoe UI", 24, "bold"))
            label.pack(anchor="w", padx=15)
            self.stats_labels[title] = label

        control = tk.Frame(main, bg=COLORS["sidebar"], height=110)
        control.pack(fill="x", pady=25)
        control.pack_propagate(False)

        left_side = tk.Frame(control, bg=COLORS["sidebar"])
        left_side.pack(side="left", padx=25, pady=20)

        cb = tk.Checkbutton(left_side, text="🎲 Использовать 100+ случайных сообщений", variable=self.use_100_messages,
                            bg=COLORS["sidebar"], fg="white", selectcolor=COLORS["sidebar"], activebackground=COLORS["sidebar"],
                            font=("Segoe UI", 16, "bold"), cursor="hand2")
        cb.pack(anchor="w")

        tk.Label(left_side, text="Рандомизация сообщений для естественной отправки", bg=COLORS["sidebar"], fg=COLORS["text_secondary"], font=("Segoe UI", 12)).pack(anchor="w", padx=25)

        # =========================================================
        # ПРАВАЯ ПАНЕЛЬ С КНОПКАМИ УПРАВЛЕНИЯ
        # =========================================================
        right_side = tk.Frame(control, bg=COLORS["sidebar"])
        right_side.pack(side="right", padx=25)

        # КНОПКА "ПРОПУСТИТЬ"
        self.skip_btn = tk.Label(right_side, text="⏭ ПРОПУСТИТЬ АККАУНТ", bg=COLORS["yellow"], fg="black",
                                  font=("Segoe UI", 14, "bold"), padx=20, pady=12, cursor="hand2")
        self.skip_btn.pack(side="right", padx=5)
        apply_hover(self.skip_btn, COLORS["yellow"], "#facc15")
        self.skip_btn.bind("<Button-1>", lambda e: self.skip_current_account())

        # КНОПКА "ЗАПУСТИТЬ"
        self.start_btn = tk.Label(right_side, text="▶ ЗАПУСТИТЬ АВТОМАТИЗАЦИЮ", bg=COLORS["button"], fg="white",
                                   font=("Segoe UI", 16, "bold"), padx=30, pady=12, cursor="hand2")
        self.start_btn.pack(side="right", padx=5)
        apply_hover(self.start_btn, COLORS["button"], COLORS["button_hover"])
        self.start_btn.bind("<Button-1>", lambda e: self.toggle_automation())

        logs_frame = tk.Frame(main, bg=COLORS["sidebar"])
        logs_frame.pack(fill="both", expand=True)

        top_logs = tk.Frame(logs_frame, bg=COLORS["sidebar"])
        top_logs.pack(fill="x", padx=20, pady=15)

        tk.Label(top_logs, text="📋 Журнал активности", fg="white", bg=COLORS["sidebar"], font=("Segoe UI", 18, "bold")).pack(side="left")

        clear_btn = tk.Label(top_logs, text="🗑 Очистить", bg=COLORS["card"], fg="white", font=("Segoe UI", 11), padx=15, pady=8, cursor="hand2")
        clear_btn.pack(side="right")
        apply_hover(clear_btn, COLORS["card"], COLORS["card_hover"])
        clear_btn.bind("<Button-1>", lambda e: self.clear_logs())

        self.logs_text = scrolledtext.ScrolledText(logs_frame, bg=COLORS["sidebar"], fg="white", relief="flat", font=("Consolas", 10), insertbackground="white")
        self.logs_text.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        self.log_message("Приложение успешно запущено", "INFO")
        self.log_message("База данных подключена", "INFO")
        self.log_message(f"Загружено {len(self.msg_manager.messages)} сообщений", "INFO")
        self.log_message(f"Целевых аккаунтов: {len(self.target_accounts)}", "INFO")
        self.log_message("Готов к запуску автоматизации", "SUCCESS")

    def show_dashboard(self):
        self.create_dashboard()

    def show_targets(self):
        """Вкладка Целевые аккаунты (кому отправляем)"""
        for widget in self.content_frame.winfo_children():
            widget.destroy()

        main = tk.Frame(self.content_frame, bg=COLORS["bg"])
        main.pack(fill="both", expand=True, padx=25, pady=25)

        title_frame = tk.Frame(main, bg=COLORS["bg"])
        title_frame.pack(fill="x", pady=(0, 15))

        tk.Label(title_frame, text="Целевые аккаунты (кому отправляем)", fg="white", bg=COLORS["bg"],
                 font=("Segoe UI", 28, "bold")).pack(side="left")

        btn_frame_right = tk.Frame(title_frame, bg=COLORS["bg"])
        btn_frame_right.pack(side="right")

        open_csv_btn = tk.Button(btn_frame_right, text="📂 Открыть таблицу", command=self.open_targets_csv,
                                  bg=COLORS["violet"], fg="white", font=("Segoe UI", 11, "bold"),
                                  padx=15, pady=8, bd=0, cursor="hand2")
        open_csv_btn.pack(side="left", padx=5)
        apply_hover(open_csv_btn, COLORS["violet"], "#bc95ff")

        reload_btn = tk.Button(btn_frame_right, text="🔄 Загрузить из файла", command=self.reload_targets_from_csv,
                               bg=COLORS["blue"], fg="white", font=("Segoe UI", 11, "bold"),
                               padx=15, pady=8, bd=0, cursor="hand2")
        reload_btn.pack(side="left", padx=5)
        apply_hover(reload_btn, COLORS["blue"], "#7ab8ff")

        add_btn = tk.Button(btn_frame_right, text="➕ Добавить", command=self.show_add_target_dialog,
                            bg=COLORS["green"], fg="white", font=("Segoe UI", 11, "bold"),
                            padx=15, pady=8, bd=0, cursor="hand2")
        add_btn.pack(side="left", padx=5)
        apply_hover(add_btn, COLORS["green"], "#65d884")

        export_btn = tk.Button(btn_frame_right, text="📊 Экспорт в Excel", command=self.export_targets_to_excel,
                               bg=COLORS["green"], fg="white", font=("Segoe UI", 11, "bold"),
                               padx=15, pady=8, bd=0, cursor="hand2")
        export_btn.pack(side="left", padx=5)
        apply_hover(export_btn, COLORS["green"], "#65d884")

        refresh_btn = tk.Button(btn_frame_right, text="🔄 Обновить", command=self.refresh_targets_table,
                                bg=COLORS["card"], fg="white", font=("Segoe UI", 11),
                                padx=15, pady=8, bd=0, cursor="hand2")
        refresh_btn.pack(side="left", padx=5)
        apply_hover(refresh_btn, COLORS["card"], COLORS["card_hover"])

        sync_btn = tk.Button(btn_frame_right, text="🔄 Синхронизировать БД", command=self.sync_databases,
                             bg=COLORS["yellow"], fg="black", font=("Segoe UI", 11, "bold"),
                             padx=15, pady=8, bd=0, cursor="hand2")
        sync_btn.pack(side="left", padx=5)
        apply_hover(sync_btn, COLORS["yellow"], "#facc15")

        skip_btn = tk.Button(btn_frame_right, text="⏸ Пропустить выбранный", command=self.skip_selected_target,
                             bg=COLORS["yellow"], fg="black", font=("Segoe UI", 11, "bold"),
                             padx=15, pady=8, bd=0, cursor="hand2")
        skip_btn.pack(side="left", padx=5)
        apply_hover(skip_btn, COLORS["yellow"], "#facc15")

        template_btn = tk.Button(btn_frame_right, text="📄 Создать шаблон Excel", command=self.create_template_excel,
                                 bg=COLORS["blue"], fg="white", font=("Segoe UI", 11, "bold"),
                                 padx=15, pady=8, bd=0, cursor="hand2")
        template_btn.pack(side="left", padx=5)
        apply_hover(template_btn, COLORS["blue"], "#7ab8ff")

        self.targets_info_label = tk.Label(main, text="", fg=COLORS["text_secondary"], bg=COLORS["bg"],
                                            font=("Segoe UI", 12))
        self.targets_info_label.pack(anchor="w", pady=(0, 20))

        container = tk.Frame(main, bg=COLORS["sidebar"])
        container.pack(fill="both", expand=True)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Modern.Treeview", background=COLORS["card"], foreground="white", rowheight=45,
                        fieldbackground=COLORS["card"], bordercolor=COLORS["border"])
        style.configure("Modern.Treeview.Heading", background=COLORS["sidebar"], foreground="white",
                        font=("Segoe UI", 12, "bold"))
        style.map("Modern.Treeview", background=[("selected", COLORS["blue"])])

        tree_frame = tk.Frame(container, bg=COLORS["sidebar"])
        tree_frame.pack(fill="both", expand=True, padx=20, pady=20)

        scroll_y = tk.Scrollbar(tree_frame, orient="vertical")
        scroll_x = tk.Scrollbar(tree_frame, orient="horizontal")

        self.targets_tree = ttk.Treeview(tree_frame, style="Modern.Treeview",
                                          columns=("username", "status", "message_id", "date"), show="headings",
                                          yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

        scroll_y.config(command=self.targets_tree.yview)
        scroll_x.config(command=self.targets_tree.xview)

        self.targets_tree.heading("username", text="Instagram Username")
        self.targets_tree.heading("status", text="Статус")
        self.targets_tree.heading("message_id", text="ID сообщения")
        self.targets_tree.heading("date", text="Дата отправки")

        self.targets_tree.column("username", width=250, anchor="w")
        self.targets_tree.column("status", width=120, anchor="center")
        self.targets_tree.column("message_id", width=100, anchor="center")
        self.targets_tree.column("date", width=150, anchor="center")

        self.targets_tree.pack(side="left", fill="both", expand=True)
        scroll_y.pack(side="right", fill="y")
        scroll_x.pack(side="bottom", fill="x")

        self.refresh_targets_table()
        self.targets_tree.bind("<Button-3>", self.on_targets_right_click)

    def show_settings(self):
        """Вкладка настроек со всеми таймингами"""
        for widget in self.content_frame.winfo_children():
            widget.destroy()

        settings_container = tk.Frame(self.content_frame, bg=COLORS["bg"])
        settings_container.pack(fill="both", expand=True)

        canvas = tk.Canvas(settings_container, bg=COLORS["bg"], highlightthickness=0)
        scrollbar = tk.Scrollbar(settings_container, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg=COLORS["bg"])

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        def on_mousewheel(event):
            try:
                if canvas.winfo_exists():
                    canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
            except:
                pass

        canvas.bind("<MouseWheel>", on_mousewheel)

        tk.Label(scrollable_frame, text="Настройки", fg=COLORS["text"], 
                bg=COLORS["bg"], font=("Segoe UI", 28, "bold")).pack(anchor="w", pady=(0, 25))

        # =========================================================
        # БЛОК 1: НАСТРОЙКИ БРАУЗЕРА
        # =========================================================
        browser_frame = tk.LabelFrame(scrollable_frame, text="🌐 Настройки браузера", 
                                    bg=COLORS["card"], fg=COLORS["text"],
                                    font=("Segoe UI", 14, "bold"), padx=15, pady=15)
        browser_frame.pack(fill="x", pady=10)

        self.headless_var = tk.BooleanVar(value=Config.HEADLESS_MODE)
        headless_cb = tk.Checkbutton(browser_frame, text="Headless режим (браузер в фоне)", 
                                    variable=self.headless_var, bg=COLORS["card"], fg=COLORS["text"],
                                    selectcolor=COLORS["card"], font=("Segoe UI", 12))
        headless_cb.pack(anchor="w", pady=5)

        pre_delay_frame = tk.Frame(browser_frame, bg=COLORS["card"])
        pre_delay_frame.pack(anchor="w", pady=5)
        tk.Label(pre_delay_frame, text="Задержка перед открытием браузера (сек):", 
                bg=COLORS["card"], fg=COLORS["text_secondary"], font=("Segoe UI", 11)).pack(side="left")
        self.pre_browser_delay = tk.IntVar(value=Config.PRE_BROWSER_DELAY)
        tk.Spinbox(pre_delay_frame, from_=0, to=30, textvariable=self.pre_browser_delay,
                width=6, bg=COLORS["input_bg"], fg=COLORS["text"], font=("Segoe UI", 11)).pack(side="left", padx=10)

        page_timeout_frame = tk.Frame(browser_frame, bg=COLORS["card"])
        page_timeout_frame.pack(anchor="w", pady=5)
        tk.Label(page_timeout_frame, text="Таймаут загрузки страницы (сек):", 
                bg=COLORS["card"], fg=COLORS["text_secondary"], font=("Segoe UI", 11)).pack(side="left")
        self.page_load_timeout = tk.IntVar(value=Config.PAGE_LOAD_TIMEOUT)
        tk.Spinbox(page_timeout_frame, from_=5, to=120, textvariable=self.page_load_timeout,
                width=6, bg=COLORS["input_bg"], fg=COLORS["text"], font=("Segoe UI", 11)).pack(side="left", padx=10)

        element_timeout_frame = tk.Frame(browser_frame, bg=COLORS["card"])
        element_timeout_frame.pack(anchor="w", pady=5)
        tk.Label(element_timeout_frame, text="Таймаут ожидания элемента (сек):", 
                bg=COLORS["card"], fg=COLORS["text_secondary"], font=("Segoe UI", 11)).pack(side="left")
        self.element_wait_timeout = tk.IntVar(value=Config.ELEMENT_WAIT_TIMEOUT)
        tk.Spinbox(element_timeout_frame, from_=5, to=60, textvariable=self.element_wait_timeout,
                width=6, bg=COLORS["input_bg"], fg=COLORS["text"], font=("Segoe UI", 11)).pack(side="left", padx=10)

        # =========================================================
        # БЛОК 2: ЗАДЕРЖКИ МЕЖДУ СООБЩЕНИЯМИ
        # =========================================================
        delays_frame = tk.LabelFrame(scrollable_frame, text="⏱️ Задержки между сообщениями", 
                                    bg=COLORS["card"], fg=COLORS["text"],
                                    font=("Segoe UI", 14, "bold"), padx=15, pady=15)
        delays_frame.pack(fill="x", pady=10)

        min_frame = tk.Frame(delays_frame, bg=COLORS["card"])
        min_frame.pack(anchor="w", pady=5)
        tk.Label(min_frame, text="Минимальная задержка (сек):", 
                bg=COLORS["card"], fg=COLORS["text_secondary"], font=("Segoe UI", 11)).pack(side="left")
        self.min_delay = tk.IntVar(value=Config.MIN_DELAY_BETWEEN_MESSAGES)
        tk.Spinbox(min_frame, from_=1, to=120, textvariable=self.min_delay,
                width=6, bg=COLORS["input_bg"], fg=COLORS["text"], font=("Segoe UI", 11)).pack(side="left", padx=10)

        max_frame = tk.Frame(delays_frame, bg=COLORS["card"])
        max_frame.pack(anchor="w", pady=5)
        tk.Label(max_frame, text="Максимальная задержка (сек):", 
                bg=COLORS["card"], fg=COLORS["text_secondary"], font=("Segoe UI", 11)).pack(side="left")
        self.max_delay = tk.IntVar(value=Config.MAX_DELAY_BETWEEN_MESSAGES)
        tk.Spinbox(max_frame, from_=5, to=300, textvariable=self.max_delay,
                width=6, bg=COLORS["input_bg"], fg=COLORS["text"], font=("Segoe UI", 11)).pack(side="left", padx=10)

        # =========================================================
        # БЛОК 3: ЗАДЕРЖКИ ПРИ РАБОТЕ С ПРОФИЛЕМ
        # =========================================================
        profile_frame = tk.LabelFrame(scrollable_frame, text="👤 Задержки при работе с профилем", 
                                    bg=COLORS["card"], fg=COLORS["text"],
                                    font=("Segoe UI", 14, "bold"), padx=15, pady=15)
        profile_frame.pack(fill="x", pady=10)

        post_login_frame = tk.Frame(profile_frame, bg=COLORS["card"])
        post_login_frame.pack(anchor="w", pady=5)
        tk.Label(post_login_frame, text="Задержка после входа (сек):", 
                bg=COLORS["card"], fg=COLORS["text_secondary"], font=("Segoe UI", 11)).pack(side="left")
        self.post_login_delay = tk.IntVar(value=Config.POST_LOGIN_DELAY)
        tk.Spinbox(post_login_frame, from_=1, to=30, textvariable=self.post_login_delay,
                width=6, bg=COLORS["input_bg"], fg=COLORS["text"], font=("Segoe UI", 11)).pack(side="left", padx=10)

        profile_load_frame = tk.Frame(profile_frame, bg=COLORS["card"])
        profile_load_frame.pack(anchor="w", pady=5)
        tk.Label(profile_load_frame, text="Задержка после открытия профиля (сек):", 
                bg=COLORS["card"], fg=COLORS["text_secondary"], font=("Segoe UI", 11)).pack(side="left")
        self.post_profile_load_delay = tk.IntVar(value=Config.POST_PROFILE_LOAD_DELAY)
        tk.Spinbox(profile_load_frame, from_=1, to=10, textvariable=self.post_profile_load_delay,
                width=6, bg=COLORS["input_bg"], fg=COLORS["text"], font=("Segoe UI", 11)).pack(side="left", padx=10)

        view_min_frame = tk.Frame(profile_frame, bg=COLORS["card"])
        view_min_frame.pack(anchor="w", pady=5)
        tk.Label(view_min_frame, text="Имитация просмотра профиля (мин сек):", 
                bg=COLORS["card"], fg=COLORS["text_secondary"], font=("Segoe UI", 11)).pack(side="left")
        self.profile_view_delay_min = tk.IntVar(value=Config.PROFILE_VIEW_DELAY_MIN)
        tk.Spinbox(view_min_frame, from_=1, to=15, textvariable=self.profile_view_delay_min,
                width=6, bg=COLORS["input_bg"], fg=COLORS["text"], font=("Segoe UI", 11)).pack(side="left", padx=10)

        view_max_frame = tk.Frame(profile_frame, bg=COLORS["card"])
        view_max_frame.pack(anchor="w", pady=5)
        tk.Label(view_max_frame, text="Имитация просмотра профиля (макс сек):", 
                bg=COLORS["card"], fg=COLORS["text_secondary"], font=("Segoe UI", 11)).pack(side="left")
        self.profile_view_delay_max = tk.IntVar(value=Config.PROFILE_VIEW_DELAY_MAX)
        tk.Spinbox(view_max_frame, from_=2, to=30, textvariable=self.profile_view_delay_max,
                width=6, bg=COLORS["input_bg"], fg=COLORS["text"], font=("Segoe UI", 11)).pack(side="left", padx=10)

        # =========================================================
        # БЛОК 4: ЗАДЕРЖКИ ПРИ ОТПРАВКЕ СООБЩЕНИЯ
        # =========================================================
        msg_delays_frame = tk.LabelFrame(scrollable_frame, text="📨 Задержки при отправке сообщения", 
                                        bg=COLORS["card"], fg=COLORS["text"],
                                        font=("Segoe UI", 14, "bold"), padx=15, pady=15)
        msg_delays_frame.pack(fill="x", pady=10)

        pre_search_frame = tk.Frame(msg_delays_frame, bg=COLORS["card"])
        pre_search_frame.pack(anchor="w", pady=5)
        tk.Label(pre_search_frame, text="Задержка перед поиском кнопки Message (сек):", 
                bg=COLORS["card"], fg=COLORS["text_secondary"], font=("Segoe UI", 11)).pack(side="left")
        self.pre_msg_search_delay = tk.IntVar(value=Config.PRE_MESSAGE_BUTTON_SEARCH_DELAY)
        tk.Spinbox(pre_search_frame, from_=0, to=10, textvariable=self.pre_msg_search_delay,
                width=6, bg=COLORS["input_bg"], fg=COLORS["text"], font=("Segoe UI", 11)).pack(side="left", padx=10)

        post_click_frame = tk.Frame(msg_delays_frame, bg=COLORS["card"])
        post_click_frame.pack(anchor="w", pady=5)
        tk.Label(post_click_frame, text="Задержка после клика на Message (сек):", 
                bg=COLORS["card"], fg=COLORS["text_secondary"], font=("Segoe UI", 11)).pack(side="left")
        self.post_msg_click_delay = tk.IntVar(value=Config.POST_MESSAGE_BUTTON_CLICK_DELAY)
        tk.Spinbox(post_click_frame, from_=1, to=10, textvariable=self.post_msg_click_delay,
                width=6, bg=COLORS["input_bg"], fg=COLORS["text"], font=("Segoe UI", 11)).pack(side="left", padx=10)

        pre_typing_frame = tk.Frame(msg_delays_frame, bg=COLORS["card"])
        pre_typing_frame.pack(anchor="w", pady=5)
        tk.Label(pre_typing_frame, text="Задержка перед набором сообщения (сек):", 
                bg=COLORS["card"], fg=COLORS["text_secondary"], font=("Segoe UI", 11)).pack(side="left")
        self.pre_typing_delay = tk.IntVar(value=Config.PRE_TYPING_DELAY)
        tk.Spinbox(pre_typing_frame, from_=0, to=10, textvariable=self.pre_typing_delay,
                width=6, bg=COLORS["input_bg"], fg=COLORS["text"], font=("Segoe UI", 11)).pack(side="left", padx=10)

        post_typing_frame = tk.Frame(msg_delays_frame, bg=COLORS["card"])
        post_typing_frame.pack(anchor="w", pady=5)
        tk.Label(post_typing_frame, text="Задержка после набора сообщения (сек):", 
                bg=COLORS["card"], fg=COLORS["text_secondary"], font=("Segoe UI", 11)).pack(side="left")
        self.post_typing_delay = tk.IntVar(value=Config.POST_TYPING_DELAY)
        tk.Spinbox(post_typing_frame, from_=1, to=10, textvariable=self.post_typing_delay,
                width=6, bg=COLORS["input_bg"], fg=COLORS["text"], font=("Segoe UI", 11)).pack(side="left", padx=10)

        pre_send_frame = tk.Frame(msg_delays_frame, bg=COLORS["card"])
        pre_send_frame.pack(anchor="w", pady=5)
        tk.Label(pre_send_frame, text="Задержка перед отправкой (сек):", 
                bg=COLORS["card"], fg=COLORS["text_secondary"], font=("Segoe UI", 11)).pack(side="left")
        self.pre_send_delay = tk.IntVar(value=Config.PRE_SEND_DELAY)
        tk.Spinbox(pre_send_frame, from_=0, to=10, textvariable=self.pre_send_delay,
                width=6, bg=COLORS["input_bg"], fg=COLORS["text"], font=("Segoe UI", 11)).pack(side="left", padx=10)

        post_send_frame = tk.Frame(msg_delays_frame, bg=COLORS["card"])
        post_send_frame.pack(anchor="w", pady=5)
        tk.Label(post_send_frame, text="Задержка после отправки (сек):", 
                bg=COLORS["card"], fg=COLORS["text_secondary"], font=("Segoe UI", 11)).pack(side="left")
        self.post_send_delay = tk.IntVar(value=Config.POST_SEND_DELAY)
        tk.Spinbox(post_send_frame, from_=1, to=10, textvariable=self.post_send_delay,
                width=6, bg=COLORS["input_bg"], fg=COLORS["text"], font=("Segoe UI", 11)).pack(side="left", padx=10)

        # =========================================================
        # БЛОК 5: НАСТРОЙКИ СЕССИИ
        # =========================================================
        session_frame = tk.LabelFrame(scrollable_frame, text="📊 Настройки сессии", 
                                    bg=COLORS["card"], fg=COLORS["text"],
                                    font=("Segoe UI", 14, "bold"), padx=15, pady=15)
        session_frame.pack(fill="x", pady=10)

        msgs_per_session_frame = tk.Frame(session_frame, bg=COLORS["card"])
        msgs_per_session_frame.pack(anchor="w", pady=5)
        tk.Label(msgs_per_session_frame, text="Сообщений за сессию:", 
                bg=COLORS["card"], fg=COLORS["text_secondary"], font=("Segoe UI", 11)).pack(side="left")
        self.session_size = tk.IntVar(value=Config.MESSAGES_PER_SESSION)
        tk.Spinbox(msgs_per_session_frame, from_=5, to=100, textvariable=self.session_size,
                width=6, bg=COLORS["input_bg"], fg=COLORS["text"], font=("Segoe UI", 11)).pack(side="left", padx=10)

        break_duration_frame = tk.Frame(session_frame, bg=COLORS["card"])
        break_duration_frame.pack(anchor="w", pady=5)
        tk.Label(break_duration_frame, text="Длительность перерыва (минут):", 
                bg=COLORS["card"], fg=COLORS["text_secondary"], font=("Segoe UI", 11)).pack(side="left")
        self.break_duration = tk.IntVar(value=Config.SESSION_BREAK_DURATION)
        tk.Spinbox(break_duration_frame, from_=1, to=60, textvariable=self.break_duration,
                width=6, bg=COLORS["input_bg"], fg=COLORS["text"], font=("Segoe UI", 11)).pack(side="left", padx=10)

        daily_limit_frame = tk.Frame(session_frame, bg=COLORS["card"])
        daily_limit_frame.pack(anchor="w", pady=5)
        tk.Label(daily_limit_frame, text="Дневной лимит сообщений:", 
                bg=COLORS["card"], fg=COLORS["text_secondary"], font=("Segoe UI", 11)).pack(side="left")
        self.daily_message_limit = tk.IntVar(value=Config.DAILY_MESSAGE_LIMIT)
        tk.Spinbox(daily_limit_frame, from_=10, to=500, textvariable=self.daily_message_limit,
                width=6, bg=COLORS["input_bg"], fg=COLORS["text"], font=("Segoe UI", 11)).pack(side="left", padx=10)

        # =========================================================
        # БЛОК 6: ЗАДЕРЖКИ ПРИ ОШИБКАХ
        # =========================================================
        error_frame = tk.LabelFrame(scrollable_frame, text="🔄 Задержки при ошибках", 
                                    bg=COLORS["card"], fg=COLORS["text"],
                                    font=("Segoe UI", 14, "bold"), padx=15, pady=15)
        error_frame.pack(fill="x", pady=10)

        retry_delay_frame = tk.Frame(error_frame, bg=COLORS["card"])
        retry_delay_frame.pack(anchor="w", pady=5)
        tk.Label(retry_delay_frame, text="Задержка перед повторной попыткой (сек):", 
                bg=COLORS["card"], fg=COLORS["text_secondary"], font=("Segoe UI", 11)).pack(side="left")
        self.retry_delay = tk.IntVar(value=Config.RETRY_DELAY)
        tk.Spinbox(retry_delay_frame, from_=5, to=60, textvariable=self.retry_delay,
                width=6, bg=COLORS["input_bg"], fg=COLORS["text"], font=("Segoe UI", 11)).pack(side="left", padx=10)

        # =========================================================
        # БЛОК 7: КНОПКА СОХРАНЕНИЯ
        # =========================================================
        save_btn = tk.Button(scrollable_frame, text="💾 СОХРАНИТЬ ВСЕ НАСТРОЙКИ", 
                            command=self.save_all_settings,
                            bg=COLORS["green"], fg="white", font=("Segoe UI", 14, "bold"),
                            padx=30, pady=12, bd=0, cursor="hand2")
        save_btn.pack(pady=30)

        self.settings_status = tk.Label(scrollable_frame, text="", bg=COLORS["bg"], fg=COLORS["green"], 
                                        font=("Segoe UI", 12))
        self.settings_status.pack()

    def save_all_settings(self):
        """Сохраняет все настройки и тайминги"""
        try:
            settings = {
                "headless_mode": self.headless_var.get(),
                "pre_browser_delay": int(self.pre_browser_delay.get()),
                "min_delay_between_messages": int(self.min_delay.get()),
                "max_delay_between_messages": int(self.max_delay.get()),
                "post_login_delay": int(self.post_login_delay.get()),
                "post_profile_load_delay": int(self.post_profile_load_delay.get()),
                "pre_typing_delay": int(self.pre_typing_delay.get()),
                "post_typing_delay": int(self.post_typing_delay.get()),
                "pre_send_delay": int(self.pre_send_delay.get()),
                "post_send_delay": int(self.post_send_delay.get()),
                "profile_view_delay_min": int(self.profile_view_delay_min.get()),
                "profile_view_delay_max": int(self.profile_view_delay_max.get()),
                "pre_msg_search_delay": int(self.pre_msg_search_delay.get()),
                "post_msg_click_delay": int(self.post_msg_click_delay.get()),
                "retry_delay": int(self.retry_delay.get()),
                "page_load_timeout": int(self.page_load_timeout.get()),
                "element_wait_timeout": int(self.element_wait_timeout.get()),
                "messages_per_session": int(self.session_size.get()),
                "break_duration": int(self.break_duration.get()),
                "daily_message_limit": int(self.daily_message_limit.get()),
            }
            self.settings_manager.update(settings)

            Config.HEADLESS_MODE = settings["headless_mode"]
            Config.PRE_BROWSER_DELAY = settings["pre_browser_delay"]
            Config.MIN_DELAY_BETWEEN_MESSAGES = settings["min_delay_between_messages"]
            Config.MAX_DELAY_BETWEEN_MESSAGES = settings["max_delay_between_messages"]
            Config.POST_LOGIN_DELAY = settings["post_login_delay"]
            Config.POST_PROFILE_LOAD_DELAY = settings["post_profile_load_delay"]
            Config.PRE_TYPING_DELAY = settings["pre_typing_delay"]
            Config.POST_TYPING_DELAY = settings["post_typing_delay"]
            Config.PRE_SEND_DELAY = settings["pre_send_delay"]
            Config.POST_SEND_DELAY = settings["post_send_delay"]
            Config.PROFILE_VIEW_DELAY_MIN = settings["profile_view_delay_min"]
            Config.PROFILE_VIEW_DELAY_MAX = settings["profile_view_delay_max"]
            Config.PRE_MESSAGE_BUTTON_SEARCH_DELAY = settings["pre_msg_search_delay"]
            Config.POST_MESSAGE_BUTTON_CLICK_DELAY = settings["post_msg_click_delay"]
            Config.RETRY_DELAY = settings["retry_delay"]
            Config.PAGE_LOAD_TIMEOUT = settings["page_load_timeout"]
            Config.ELEMENT_WAIT_TIMEOUT = settings["element_wait_timeout"]
            Config.MESSAGES_PER_SESSION = settings["messages_per_session"]
            Config.SESSION_BREAK_DURATION = settings["break_duration"]
            Config.DAILY_MESSAGE_LIMIT = settings["daily_message_limit"]

            self.settings_status.config(text="✅ Все настройки сохранены!", fg=COLORS["green"])
            self.root.after(3000, lambda: self.settings_status.config(text=""))
            self.log_message("Настройки сохранены", "SUCCESS")
            messagebox.showinfo("Успех", "Все настройки сохранены!")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка сохранения: {str(e)}")

    # =========================================================
    # ЛОГИКА АВТОМАТИЗАЦИИ
    # =========================================================

    def toggle_automation(self):
        if not self.is_running:
            self.start_automation()
        else:
            self.stop_automation()

    def start_automation(self):
        # Фильтруем только аккаунты со статусом "pending"
        pending_accounts = [acc for acc in self.target_accounts if acc.get('status') == 'pending']
        
        if len(pending_accounts) == 0:
            messagebox.showwarning("Внимание", "Нет аккаунтов со статусом 'Ожидает' для отправки!")
            return
        
        self.pending_targets = pending_accounts

        Config.HEADLESS_MODE = self.headless_var.get()
        Config.PRE_BROWSER_DELAY = int(self.pre_browser_delay.get())
        Config.MIN_DELAY_BETWEEN_MESSAGES = int(self.min_delay.get())
        Config.MAX_DELAY_BETWEEN_MESSAGES = int(self.max_delay.get())
        Config.POST_LOGIN_DELAY = int(self.post_login_delay.get())
        Config.MESSAGES_PER_SESSION = int(self.session_size.get())
        Config.SESSION_BREAK_DURATION = int(self.break_duration.get())
        Config.DAILY_MESSAGE_LIMIT = int(self.daily_message_limit.get())

        self.is_running = True
        self.status_text.config(text="РАБОТАЕТ")
        self.status_canvas.itemconfig(1, fill=COLORS["warning"])
        self.start_btn.config(text="ОСТАНОВИТЬ", bg=COLORS["danger"])
        self.total_sent = 0
        self.total_failed = 0
        self.start_time = datetime.now()
        
        # Сбрасываем флаг пропуска
        self.skip_current = False

        pre_delay = self.settings_manager.get("pre_browser_delay", 2)
        if pre_delay > 0:
            self.log_message(f"⏳ Задержка {pre_delay} сек перед открытием браузера...", "INFO")
            time.sleep(pre_delay)

        self.log_message(f"Запуск автоматизации для {len(pending_accounts)} целевых аккаунтов (только 'Ожидает')...", "INFO")
        self.automation_thread = threading.Thread(target=self.run_automation, daemon=True)
        self.automation_thread.start()

    def stop_automation(self):
        self.is_running = False
        if self.automation_instance:
            self.automation_instance.running = False
        self.status_text.config(text="ОСТАНОВЛЕН", fg=COLORS["danger"])
        self.status_canvas.itemconfig(1, fill=COLORS["danger"])
        self.start_btn.config(text="ЗАПУСТИТЬ АВТОМАТИЗАЦИЮ", bg=COLORS["button"])
        self.log_message("Автоматизация остановлена", "WARNING")

    def run_automation(self):
        """Запуск автоматизации в отдельном потоке"""
        try:
            # Фильтруем только аккаунты со статусом "pending"
            accounts_to_process = [t for t in self.target_accounts if t.get('status') == 'pending']
            
            self.log_message(f"🔍 Отправка для {len(accounts_to_process)} аккаунтов (статус 'Ожидает')", "INFO")
            if accounts_to_process:
                self.log_message(f"   Первые 3: {[t.get('username') for t in accounts_to_process[:3]]}", "INFO")
            
            from main import InstagramDMAutomation
            import csv
            import os
            
            if not accounts_to_process:
                self.log_message("❌ Нет целевых аккаунтов со статусом 'Ожидает'!", "ERROR")
                return
            
            temp_csv = "temp_targets.csv"
            self.log_message(f"📝 Создаю временный CSV с {len(accounts_to_process)} аккаунтами...", "INFO")
            
            with open(temp_csv, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['username'])
                for target in accounts_to_process:
                    username = target.get('username', '')
                    # Очищаем от мусора
                    if ';' in username:
                        username = username.split(';')[0]
                    if ',' in username:
                        username = username.split(',')[0]
                    username = username.replace('@', '').strip()
                    if username:
                        writer.writerow([username])
            
            if os.path.exists(temp_csv):
                with open(temp_csv, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    self.log_message(f"✅ Создан файл {temp_csv} с {len(lines)-1} username'ами", "SUCCESS")
            else:
                self.log_message(f"❌ Не удалось создать файл {temp_csv}", "ERROR")
                return
            
            from config import Config
            Config.CSV_FILE = temp_csv
            Config.HEADLESS_MODE = self.headless_var.get()
            Config.PRE_BROWSER_DELAY = int(self.pre_browser_delay.get())
            Config.MIN_DELAY_BETWEEN_MESSAGES = int(self.min_delay.get())
            Config.MAX_DELAY_BETWEEN_MESSAGES = int(self.max_delay.get())
            Config.POST_LOGIN_DELAY = int(self.post_login_delay.get())
            Config.POST_PROFILE_LOAD_DELAY = int(self.post_profile_load_delay.get())
            Config.PRE_TYPING_DELAY = int(self.pre_typing_delay.get())
            Config.POST_TYPING_DELAY = int(self.post_typing_delay.get())
            Config.PRE_SEND_DELAY = int(self.pre_send_delay.get())
            Config.POST_SEND_DELAY = int(self.post_send_delay.get())
            Config.PROFILE_VIEW_DELAY_MIN = int(self.profile_view_delay_min.get())
            Config.PROFILE_VIEW_DELAY_MAX = int(self.profile_view_delay_max.get())
            Config.PRE_MESSAGE_BUTTON_SEARCH_DELAY = int(self.pre_msg_search_delay.get())
            Config.POST_MESSAGE_BUTTON_CLICK_DELAY = int(self.post_msg_click_delay.get())
            Config.RETRY_DELAY = int(self.retry_delay.get())
            Config.PAGE_LOAD_TIMEOUT = int(self.page_load_timeout.get())
            Config.ELEMENT_WAIT_TIMEOUT = int(self.element_wait_timeout.get())
            Config.MESSAGES_PER_SESSION = int(self.session_size.get())
            Config.SESSION_BREAK_DURATION = int(self.break_duration.get())
            Config.DAILY_MESSAGE_LIMIT = int(self.daily_message_limit.get())
            
            core = InstagramDMAutomation(setup_signal_handler=False)
            
            def gui_status_callback(username, status):
                self.log_message(f"🔄 Получен callback: @{username} -> {status}", "INFO")
                for target in self.target_accounts:
                    if target["username"].lower() == username.lower():
                        target["status"] = status
                        target["date"] = datetime.now().isoformat()
                        break
                self.settings_manager.set("target_accounts", self.target_accounts)
                self.root.after(0, self.refresh_targets_table)
                self.save_status_to_excel()
                self.log_message(f"✅ Статус @{username} обновлён на {status}", "SUCCESS")
            
            core.status_update_callback = gui_status_callback
            
            if self.use_100_messages.get():
                core.beat_messages = self.msg_manager
            
            total_accounts = len(accounts_to_process)
            processed_count = 0
            
            def log_handler(msg, lvl="info"):
                lvl_map = {"info": "INFO", "success": "SUCCESS", "warning": "WARNING", "error": "ERROR"}
                self.log_queue.put((msg, lvl_map.get(lvl, "INFO")))
                
                nonlocal processed_count
                
                if "отправлено" in msg.lower() or "success" in msg.lower():
                    self.stats_queue.put({"type": "sent"})
                    processed_count += 1
                    self.root.after(0, lambda: self.update_progress(processed_count, total_accounts, "Отправка сообщений"))
                elif "ошибк" in msg.lower() or "failed" in msg.lower() or "error" in msg.lower():
                    self.stats_queue.put({"type": "failed"})
                    processed_count += 1
                    self.root.after(0, lambda: self.update_progress(processed_count, total_accounts, "Обработка профилей"))
                elif "пропущен" in msg.lower() or "skipped" in msg.lower():
                    self.stats_queue.put({"type": "skipped"})
                    processed_count += 1
                    self.root.after(0, lambda: self.update_progress(processed_count, total_accounts, "Пропуск"))
                elif "начало" in msg.lower() or "запуск" in msg.lower():
                    self.root.after(0, lambda: self.update_progress(0, total_accounts, "Запуск..."))
                elif "@" in msg and ("обработк" in msg.lower() or "профиль" in msg.lower()):
                    import re
                    match = re.search(r'@(\w+)', msg)
                    if match:
                        self.current_profile_username = match.group(1)
                        self.root.after(0, lambda: self.update_progress(processed_count, total_accounts, f"Обработка @{self.current_profile_username}"))
            
            core.print_status = log_handler
            self.automation_instance = core
            
            from csv_processor import CSVProcessor
            core.csv_processor = CSVProcessor(temp_csv)
            
            original_process_profile = core.process_profile
            
            def process_profile_with_skip(profile_url, profile_data=None):
                if self.skip_current:
                    username = profile_url.split('/')[-2] if profile_url.endswith('/') else profile_url.split('/')[-1]
                    self.log_message(f"⏭️ ПРОПУСК @{username} ПО ЗАПРОСУ ПОЛЬЗОВАТЕЛЯ", "WARNING")
                    core.csv_processor.mark_profile_processed(
                        profile_url, "skipped", "Skipped by user",
                        error_type="User Skipped"
                    )
                    core.update_target_account_status(username, "skipped")
                    self.skip_current = False
                    return True
                return original_process_profile(profile_url, profile_data)
            
            core.process_profile = process_profile_with_skip
            
            core.run_automation()
            self.root.after(0, self.animate_progress_complete)
            
        except Exception as e:
            self.log_message(f"❌ Ошибка: {str(e)}", "ERROR")
            import traceback
            traceback.print_exc()
        finally:
            self.is_running = False
            self.skip_current = False
            try:
                if os.path.exists("temp_targets.csv"):
                    os.remove("temp_targets.csv")
            except:
                pass
            if hasattr(self, 'start_btn') and self.start_btn.winfo_exists():
                self.root.after(0, lambda: self.start_btn.config(text="▶ ЗАПУСТИТЬ АВТОМАТИЗАЦИЮ", bg=COLORS["button"]))
            if hasattr(self, 'status_text') and self.status_text.winfo_exists():
                self.root.after(0, lambda: self.status_text.config(text="ГОТОВ"))
            if hasattr(self, 'status_canvas') and self.status_canvas.winfo_exists():
                self.root.after(0, lambda: self.status_canvas.itemconfig(1, fill=COLORS["green"]))

    def process_queues(self):
        try:
            while True:
                m, l = self.log_queue.get_nowait()
                self.log_message(m, l)
        except:
            pass
        try:
            while True:
                s = self.stats_queue.get_nowait()
                if s.get("type") == "sent":
                    self.total_sent += 1
                elif s.get("type") == "failed":
                    self.total_failed += 1
                elif s.get("type") == "skipped":
                    pass
                self.update_stats()
        except:
            pass
        self.root.after(100, self.process_queues)

    def update_stats(self):
        try:
            if "Отправлено" in self.stats_labels:
                label = self.stats_labels["Отправлено"]
                if label and label.winfo_exists():
                    label.config(text=str(self.total_sent))
            if "Ошибки" in self.stats_labels:
                label = self.stats_labels["Ошибки"]
                if label and label.winfo_exists():
                    label.config(text=str(self.total_failed))
            if "Пропущено" in self.stats_labels:
                label = self.stats_labels["Пропущено"]
                if label and label.winfo_exists():
                    skipped_count = sum(1 for t in self.target_accounts if t.get('status') == 'skipped')
                    label.config(text=str(skipped_count))
            
            total = self.total_sent + self.total_failed
            if total > 0 and "Успешность" in self.stats_labels:
                label = self.stats_labels["Успешность"]
                if label and label.winfo_exists():
                    label.config(text=f"{(self.total_sent/total)*100:.1f}%")
            if self.start_time and "Скорость" in self.stats_labels:
                elapsed = (datetime.now() - self.start_time).total_seconds() / 3600
                speed = self.total_sent / elapsed if elapsed > 0 else 0
                label = self.stats_labels["Скорость"]
                if label and label.winfo_exists():
                    label.config(text=f"{speed:.1f}/ч")
            if "Целевых" in self.stats_labels:
                label = self.stats_labels["Целевых"]
                if label and label.winfo_exists():
                    label.config(text=str(len(self.target_accounts)))
        except:
            pass

    def on_closing(self):
        if self.is_running and messagebox.askokcancel("Выход", "Автоматизация работает. Остановить и выйти?"):
            self.stop_automation()
            self.root.destroy()
        elif not self.is_running:
            self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = ModernInstagramAutomation(root)
    root.mainloop()