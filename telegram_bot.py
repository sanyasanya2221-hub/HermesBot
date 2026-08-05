"""
Telegram Bot для полного управления Instagram Automation
С возможностью автоматического входа
"""
import requests
import time
import threading
import os
import sqlite3
import subprocess
import sys
import json
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

class InstagramBot:
    def __init__(self, token=None, chat_id=None):
        self.token = token or os.getenv('TELEGRAM_BOT_TOKEN')
        self.chat_id = chat_id or os.getenv('TELEGRAM_CHAT_ID')
        self.base_url = f"https://api.telegram.org/bot{self.token}"
        self.last_update_id = 0
        self.running = False
        self.automation_process = None
        self.db_path = "automation_history.db"

        # Загружаем данные аккаунта
        self.account_username = ""
        self.account_password = ""
        self.load_account_data()

        self.stats = {
            'sent': 0,
            'failed': 0,
            'current_profile': '',
            'status': 'stopped',
            'last_update': None
        }

        self.menu_message_id = None

    def load_account_data(self):
        """Загружает данные аккаунта из secrets.json"""
        secrets_file = "secrets.json"
        if os.path.exists(secrets_file):
            try:
                with open(secrets_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    accounts = data.get("accounts", [])
                    if accounts and len(accounts) > 0:
                        self.account_username = accounts[0].get("username", "")
                        self.account_password = accounts[0].get("password", "")
                        print(f"✅ Загружены данные аккаунта: {self.account_username}")
            except Exception as e:
                print(f"Ошибка загрузки: {e}")

    def send_message(self, text, chat_id=None, reply_markup=None):
        """Отправляет сообщение"""
        if not chat_id:
            chat_id = self.chat_id
        if not chat_id:
            return False

        url = f"{self.base_url}/sendMessage"
        data = {
            'chat_id': chat_id,
            'text': text,
            'parse_mode': 'HTML',
            'disable_web_page_preview': True
        }

        if reply_markup:
            import json as json_module
            data['reply_markup'] = json_module.dumps(reply_markup)

        try:
            response = requests.post(url, data=data, timeout=10)
            return response.ok
        except:
            return False

    def send_notification(self, message, level='info'):
        """Отправляет уведомление"""
        emoji = {'info': 'ℹ️', 'success': '✅', 'warning': '⚠️', 'error': '❌', 'start': '🚀', 'stop': '⏹️'}.get(level, '📢')
        timestamp = datetime.now().strftime("%H:%M:%S")
        text = f"{emoji} <b>{level.upper()}</b> [{timestamp}]\n{message}"
        return self.send_message(text)

    # ========== КЛАВИАТУРЫ ==========

    def get_main_keyboard(self):
        """Главная клавиатура"""
        return {
            "inline_keyboard": [
                [
                    {"text": "🚀 ЗАПУСТИТЬ", "callback_data": "start_bot"},
                    {"text": "⏹ ОСТАНОВИТЬ", "callback_data": "stop_bot"}
                ],
                [
                    {"text": "📊 СТАТИСТИКА", "callback_data": "stats"},
                    {"text": "📈 ПРОГРЕСС", "callback_data": "progress"}
                ],
                [
                    {"text": "❌ ОШИБКИ", "callback_data": "errors"},
                    {"text": "📅 ЗА СЕГОДНЯ", "callback_data": "daily"}
                ],
                [
                    {"text": "📋 ПОЛНЫЙ ОТЧЕТ", "callback_data": "report"},
                    {"text": "📝 ЛОГИ", "callback_data": "logs"}
                ],
                [
                    {"text": "🔄 СТАТУС", "callback_data": "status"},
                    {"text": "❓ ПОМОЩЬ", "callback_data": "help"}
                ]
            ]
        }

    def get_back_keyboard(self):
        return {"inline_keyboard": [[{"text": "⬅️ НАЗАД В МЕНЮ", "callback_data": "menu"}]]}

    # ========== ПОЛУЧЕНИЕ СТАТИСТИКИ ==========

    def get_profiles_stats(self):
        """Получает статистику из БД"""
        if not os.path.exists(self.db_path):
            return None

        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            cursor.execute("""
                SELECT 
                    COUNT(*) as total,
                    SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END) as successful,
                    SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed,
                    SUM(CASE WHEN status = 'pending' OR status IS NULL THEN 1 ELSE 0 END) as pending
                FROM profiles
            """)
            total_stats = cursor.fetchone()

            cursor.execute("""
                SELECT username, status, timestamp
                FROM profiles
                WHERE timestamp IS NOT NULL
                ORDER BY timestamp DESC
                LIMIT 5
            """)
            recent = cursor.fetchall()

            cursor.execute("""
                SELECT error_type, COUNT(*) as count
                FROM profiles
                WHERE status = 'failed' AND error_type IS NOT NULL
                GROUP BY error_type
                ORDER BY count DESC
                LIMIT 5
            """)
            errors = cursor.fetchall()

            conn.close()

            return {
                'total': dict(total_stats) if total_stats else {},
                'recent': [dict(r) for r in recent],
                'errors': [dict(e) for e in errors]
            }
        except:
            return None

    def get_daily_stats(self):
        """Статистика за сегодня"""
        if not os.path.exists(self.db_path):
            return None

        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("""
                SELECT 
                    COUNT(*) as total,
                    SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END) as success,
                    SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed
                FROM profiles
                WHERE DATE(timestamp) = DATE('now')
            """)
            row = cursor.fetchone()
            conn.close()

            return {
                'total': row[0] or 0,
                'success': row[1] or 0,
                'failed': row[2] or 0
            }
        except:
            return None

    # ========== ЗАПУСК АВТОМАТИЗАЦИИ С АВТОВХОДОМ ==========

    def start_automation(self):
        """Запускает автоматизацию с отображением окна"""
        if self.automation_process and self.automation_process.poll() is None:
            return False, "⚠️ Автоматизация уже запущена!"

        # Проверяем наличие данных для входа
        if not self.account_username or not self.account_password:
            return False, "❌ Нет данных для входа! Добавьте логин и пароль в secrets.json"

        self.send_notification(f"🚀 Запуск автоматизации для @{self.account_username}...", "start")
        self.stats['status'] = 'running'

        try:
            # ВАЖНО: используем START без флагов, чтобы окно появилось
            if sys.platform == 'win32':
                # Для Windows: запускаем python с обычным окном (не скрытым)
                cmd = f'start "" "{sys.executable}" "gui_modern.py"'
                self.automation_process = subprocess.Popen(
                    cmd,
                    shell=True,
                    cwd=os.getcwd()
                )
            else:
                # Для Linux/Mac
                self.automation_process = subprocess.Popen(
                    [sys.executable, "gui_modern.py"],
                    stdout=None,
                    stderr=None
                )

            time.sleep(3)

            self.send_notification(
                f"✅ Автоматизация запущена!\n\n"
                f"📱 Аккаунт: @{self.account_username}\n"
                f"🖥️ Должно открыться окно программы\n"
                f"🔐 Если окно не открылось - запустите вручную: python gui_modern.py",
                "success"
            )

            return True, "✅ Автоматизация запущена!"

        except Exception as e:
            return False, f"❌ Ошибка: {str(e)}"

    def stop_automation(self):
        """Останавливает автоматизацию"""
        if self.automation_process and self.automation_process.poll() is None:
            self.automation_process.terminate()
            self.send_notification("⏹️ Автоматизация остановлена", "stop")
            self.stats['status'] = 'stopped'
            return True, "✅ Автоматизация остановлена!"
        else:
            return False, "❌ Автоматизация не запущена"

    # ========== ОТПРАВКА СТАТИСТИКИ ==========

    def send_main_menu(self, chat_id, message_id=None):
        """Отправляет главное меню"""
        is_running = self.automation_process and self.automation_process.poll() is None
        status_text = "🟢 АКТИВНА" if is_running else "🔴 ОСТАНОВЛЕНА"

        text = f"""🤖 <b>INSTAGRAM AUTOMATION PRO</b>

<b>Главное меню управления рассылкой</b>

📊 <i>Текущий статус: {status_text}</i>
👤 <i>Аккаунт: @{self.account_username or "не настроен"}</i>

Выберите действие с помощью кнопок ниже:"""

        if message_id:
            self.edit_message(chat_id, message_id, text, self.get_main_keyboard())
        else:
            self.send_message(text, chat_id, self.get_main_keyboard())

    def edit_message(self, chat_id, message_id, text, reply_markup=None):
        """Редактирует сообщение"""
        url = f"{self.base_url}/editMessageText"
        data = {
            'chat_id': chat_id,
            'message_id': message_id,
            'text': text,
            'parse_mode': 'HTML'
        }

        if reply_markup:
            import json as json_module
            data['reply_markup'] = json_module.dumps(reply_markup)

        try:
            requests.post(url, data=data, timeout=10)
            return True
        except:
            return False

    def send_stats(self, chat_id, message_id=None):
        """Отправляет статистику"""
        stats = self.get_profiles_stats()
        if not stats:
            text = "📊 Нет данных для статистики"
        else:
            total = stats['total']
            success_rate = round(total.get('successful', 0) / max(1, total.get('total', 1)) * 100, 1)

            text = f"""📊 <b>СТАТИСТИКА РАССЫЛКИ</b>
━━━━━━━━━━━━━━━━━━━━━

✅ <b>Успешно:</b> {total.get('successful', 0)}
❌ <b>Ошибок:</b> {total.get('failed', 0)}
⏳ <b>В очереди:</b> {total.get('pending', 0)}
📊 <b>Всего:</b> {total.get('total', 0)}

📈 <b>Успешность:</b> {success_rate}%

<b>📋 Последние 5 профилей:</b>
"""
            for r in stats['recent'][:5]:
                emoji = "✅" if r['status'] == 'success' else "❌"
                text += f"  {emoji} @{r['username']}\n"

        if message_id:
            self.edit_message(chat_id, message_id, text, self.get_back_keyboard())
        else:
            self.send_message(text, chat_id, self.get_back_keyboard())

    def send_progress(self, chat_id, message_id=None):
        """Отправляет прогресс"""
        stats = self.get_profiles_stats()
        if not stats:
            text = "📊 Нет данных"
        else:
            total = stats['total']
            success = total.get('successful', 0)
            failed = total.get('failed', 0)
            pending = total.get('pending', 0)
            total_count = total.get('total', 1)

            percent = (success / total_count * 100) if total_count > 0 else 0

            bar_length = 15
            filled = int(bar_length * percent / 100)
            bar = '█' * filled + '░' * (bar_length - filled)

            text = f"""📊 <b>ПРОГРЕСС РАССЫЛКИ</b>
━━━━━━━━━━━━━━━━━━━━━

<code>{bar}</code> {percent:.1f}%

✅ <b>Готово:</b> {success}
❌ <b>Ошибок:</b> {failed}
⏳ <b>Осталось:</b> {pending}
📊 <b>Всего:</b> {total_count}
"""

        if message_id:
            self.edit_message(chat_id, message_id, text, self.get_back_keyboard())
        else:
            self.send_message(text, chat_id, self.get_back_keyboard())

    def send_errors(self, chat_id, message_id=None):
        """Отправляет ошибки"""
        stats = self.get_profiles_stats()
        if not stats or not stats['errors']:
            text = "✅ <b>Ошибок не обнаружено!</b>"
        else:
            text = f"❌ <b>ТИПЫ ОШИБОК</b>\n━━━━━━━━━━━━━━━━━━━━━\n\n"
            for err in stats['errors']:
                text += f"• {err['error_type']}: {err['count']}\n"

        if message_id:
            self.edit_message(chat_id, message_id, text, self.get_back_keyboard())
        else:
            self.send_message(text, chat_id, self.get_back_keyboard())

    def send_daily(self, chat_id, message_id=None):
        """Отправляет статистику за сегодня"""
        daily = self.get_daily_stats()
        if not daily:
            text = "📊 Нет данных за сегодня"
        else:
            success_rate = round(daily['success'] / max(1, daily['total']) * 100, 1)
            text = f"""📅 <b>СТАТИСТИКА ЗА СЕГОДНЯ</b>
━━━━━━━━━━━━━━━━━━━━━

✅ <b>Успешно:</b> {daily['success']}
❌ <b>Ошибок:</b> {daily['failed']}
📊 <b>Всего:</b> {daily['total']}
📈 <b>Успешность:</b> {success_rate}%

⏱ Время: {datetime.now().strftime('%H:%M:%S')}
"""

        if message_id:
            self.edit_message(chat_id, message_id, text, self.get_back_keyboard())
        else:
            self.send_message(text, chat_id, self.get_back_keyboard())

    def send_status(self, chat_id, message_id=None):
        """Отправляет статус"""
        is_running = self.automation_process and self.automation_process.poll() is None
        status_emoji = "🟢" if is_running else "🔴"
        status_text = "РАБОТАЕТ" if is_running else "ОСТАНОВЛЕНА"

        text = f"""🤖 <b>СТАТУС АВТОМАТИЗАЦИИ</b>
━━━━━━━━━━━━━━━━━━━━━

{status_emoji} <b>Статус:</b> {status_text}

👤 <b>Аккаунт:</b> @{self.account_username or "не настроен"}

⏱ <b>Последнее обновление:</b> {self.stats['last_update'] or 'нет'}

<i>Используйте кнопки для управления</i>
"""

        if message_id:
            self.edit_message(chat_id, message_id, text, self.get_back_keyboard())
        else:
            self.send_message(text, chat_id, self.get_back_keyboard())

    def send_report(self, chat_id, message_id=None):
        """Отправляет полный отчет"""
        stats = self.get_profiles_stats()
        if not stats:
            text = "📊 Нет данных для отчета"
        else:
            total = stats['total']
            success_rate = round(total.get('successful', 0) / max(1, total.get('total', 1)) * 100, 1)

            text = f"""📋 <b>ПОЛНЫЙ ОТЧЕТ</b>
━━━━━━━━━━━━━━━━━━━━━

📅 <b>Дата:</b> {datetime.now().strftime('%d.%m.%Y %H:%M')}

<b>Общая статистика:</b>
✅ Успешно: {total.get('successful', 0)}
❌ Ошибок: {total.get('failed', 0)}
⏳ Ожидают: {total.get('pending', 0)}
📊 Всего: {total.get('total', 0)}
📈 Успешность: {success_rate}%

<b>Последние операции:</b>
"""
            for r in stats['recent'][:3]:
                emoji = "✅" if r['status'] == 'success' else "❌"
                text += f"  {emoji} @{r['username']}\n"

        if message_id:
            self.edit_message(chat_id, message_id, text, self.get_back_keyboard())
        else:
            self.send_message(text, chat_id, self.get_back_keyboard())

    def send_logs(self, chat_id, message_id=None):
        """Отправляет логи"""
        log_file = "instagram_automation.log"
        if os.path.exists(log_file):
            with open(log_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()[-15:]
                text = "📝 <b>ПОСЛЕДНИЕ ЛОГИ</b>\n━━━━━━━━━━━━━━━━━━━━━\n\n<code>"
                text += "".join(lines[-10:])
                text += "</code>"
                if len(text) > 4000:
                    text = text[:4000] + "..."
        else:
            text = "📝 Лог-файл не найден"

        if message_id:
            self.edit_message(chat_id, message_id, text, self.get_back_keyboard())
        else:
            self.send_message(text, chat_id, self.get_back_keyboard())

    def send_help(self, chat_id, message_id=None):
        """Отправляет помощь"""
        text = """📋 <b>ДОСТУПНЫЕ КОМАНДЫ</b>

<b>🚀 УПРАВЛЕНИЕ:</b>
• Запустить/остановить рассылку
• Проверить статус

<b>📊 СТАТИСТИКА:</b>
• Общая статистика
• Прогресс рассылки
• Статистика за сегодня
• Список ошибок

<b>📨 ОТЧЕТЫ:</b>
• Полный отчет
• Последние логи

<i>Используйте кнопки в меню</i>
"""

        if message_id:
            self.edit_message(chat_id, message_id, text, self.get_back_keyboard())
        else:
            self.send_message(text, chat_id, self.get_back_keyboard())

    # ========== ОБРАБОТКА КОМАНД ==========

    def handle_callback(self, data, chat_id, message_id):
        """Обрабатывает нажатия на кнопки"""
        if data == 'menu':
            self.send_main_menu(chat_id, message_id)
        elif data == 'start_bot':
            success, msg = self.start_automation()
            self.send_notification(msg, 'success' if success else 'error')
            self.send_main_menu(chat_id, message_id)
        elif data == 'stop_bot':
            success, msg = self.stop_automation()
            self.send_notification(msg, 'success' if success else 'error')
            self.send_main_menu(chat_id, message_id)
        elif data == 'stats':
            self.send_stats(chat_id, message_id)
        elif data == 'progress':
            self.send_progress(chat_id, message_id)
        elif data == 'errors':
            self.send_errors(chat_id, message_id)
        elif data == 'daily':
            self.send_daily(chat_id, message_id)
        elif data == 'status':
            self.send_status(chat_id, message_id)
        elif data == 'report':
            self.send_report(chat_id, message_id)
        elif data == 'logs':
            self.send_logs(chat_id, message_id)
        elif data == 'help':
            self.send_help(chat_id, message_id)

    def get_updates(self):
        """Получает новые сообщения"""
        url = f"{self.base_url}/getUpdates"
        params = {'offset': self.last_update_id + 1, 'timeout': 30}

        try:
            response = requests.get(url, params=params, timeout=35)
            if response.ok:
                data = response.json()
                if data['ok'] and data['result']:
                    return data['result']
            return []
        except:
            return []

    def process_updates(self, updates):
        """Обрабатывает сообщения"""
        for update in updates:
            self.last_update_id = update['update_id']

            if 'callback_query' in update:
                callback = update['callback_query']
                chat_id = callback['message']['chat']['id']
                message_id = callback['message']['message_id']
                data = callback['data']

                try:
                    requests.post(f"{self.base_url}/answerCallbackQuery", json={'callback_query_id': callback['id']})
                except:
                    pass

                self.handle_callback(data, chat_id, message_id)

            elif 'message' in update:
                msg = update['message']
                chat_id = msg['chat']['id']
                text = msg.get('text', '')

                if not self.chat_id:
                    self.chat_id = chat_id
                    self.send_message("✅ Этот чат будет получать уведомления!", chat_id)

                if text == '/start':
                    self.send_main_menu(chat_id)
                elif text == '/menu':
                    self.send_main_menu(chat_id)
                else:
                    self.send_main_menu(chat_id)

    def start_polling(self):
        """Запускает прослушивание"""
        self.running = True
        print("🤖 Telegram бот запущен!")
        print("📱 Откройте бота и нажмите /start")

        while self.running:
            try:
                updates = self.get_updates()
                if updates:
                    self.process_updates(updates)
                time.sleep(1)
            except Exception as e:
                print(f"Ошибка: {e}")
                time.sleep(5)

    def start(self):
        """Запускает бота"""
        thread = threading.Thread(target=self.start_polling, daemon=True)
        thread.start()
        return self


def create_bot():
    """Создает и запускает бота"""
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    chat_id = os.getenv('TELEGRAM_CHAT_ID')

    if not token:
        print("❌ TELEGRAM_BOT_TOKEN не найден в .env файле!")
        return None

    bot = InstagramBot(token, chat_id)
    bot.start()

    time.sleep(2)
    if bot.chat_id:
        bot.send_notification("🤖 Бот запущен и готов к работе!", 'success')

    return bot


if __name__ == "__main__":
    print("=" * 50)
    print("🤖 ЗАПУСК TELEGRAM БОТА")
    print("=" * 50)

    bot = create_bot()

    if bot:
        print("\n✅ Бот работает! Нажмите Ctrl+C для остановки")

        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n👋 Бот остановлен")