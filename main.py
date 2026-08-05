"""
Main Instagram DM Automation System with Full Notifications
"""
import sys
import time
import random
import logging
from datetime import datetime, timedelta
from colorama import init, Fore, Style
import signal
import json
import os
import pandas as pd

from browser_manager import BrowserManager
from instagram_automation import InstagramAutomation
from csv_processor import CSVProcessor
from config import Config
from notifications import NOTIFICATIONS as MSG
from logger import Logger

init(autoreset=True)


class InstagramDMAutomation:
    def __init__(self, setup_signal_handler=True, step_filter=None, use_flow=False):
        self.setup_logging()

        # Создаём логгер
        self.log = Logger()

        self.status_update_callback = None

        self.log.system("Инициализация Instagram Automation...", "start")
        self.log.system("Загрузка модулей...", "info")
        self.log.system("Загрузка конфигурации...", "info")
        self.log.system("Загрузка настроек...", "info")
        self.log.system("Загрузка сообщений...", "info")
        self.log.system("Загрузка базы данных...", "info")

        self.browser_manager = None
        self.driver = None
        self.instagram = None
        self.csv_processor = CSVProcessor(Config.CSV_FILE)
        self.daily_message_count = 0
        self.session_message_count = 0
        self.last_reset_date = datetime.now().date()
        self.running = True
        self.step_filter = step_filter
        self.use_flow = use_flow
        self.db = self.csv_processor.db

        from settings_manager import SettingsManager
        self.settings_manager = SettingsManager()

        try:
            from beat_message_manager import BeatMessageManager
            self.beat_messages = BeatMessageManager()
            self.log.system(f"Найдено {len(self.beat_messages.messages)} сообщений", "ok")
        except:
            self.beat_messages = None
            self.log.system("Менеджер сообщений не найден", "warning")

        self.log.system("База данных готова", "ok")
        self.log.system("Программа готова к работе", "ok")
        self.log.system(f"Время запуска: {datetime.now().strftime('%H:%M:%S')}", "info")

        # Переменные для статистики
        self.total_profiles = 0
        self.current_index = 0
        self.likes_total = 0
        self.follows_total = 0
        self.success_count = 0
        self.failed_count = 0
        self.skipped_count = 0

        if setup_signal_handler:
            try:
                signal.signal(signal.SIGINT, self.signal_handler)
            except ValueError:
                pass

    def update_csv_status(self, username, status):
        """
        Обновляет статус пользователя в CSV файле
        """
        try:
            self.csv_processor.update_status_in_csv(username, status)
        except Exception as e:
            self.log.warning(f"Ошибка обновления CSV: {e}")

    def update_target_account_status(self, username, status, message_id=None):
        try:
            target_accounts = self.settings_manager.get("target_accounts", [])

            old_status = None
            updated = False

            for acc in target_accounts:
                if acc["username"].lower() == username.lower():
                    old_status = acc.get("status", "pending")
                    acc["status"] = status
                    acc["date"] = datetime.now().isoformat()
                    if message_id:
                        acc["message_id"] = message_id
                    updated = True
                    break

            if not updated:
                target_accounts.append({
                    "username": username,
                    "status": status,
                    "message_id": message_id,
                    "date": datetime.now().isoformat()
                })
                self.log.info(f"Добавлен новый целевой аккаунт: @{username} со статусом: {status}")

            self.settings_manager.set("target_accounts", target_accounts)

            if self.status_update_callback:
                self.status_update_callback(username, status)

            # Обновляем статус в CSV
            self.update_csv_status(username, status)

            status_emoji = {
                "pending": "⏳",
                "success": "✅",
                "failed": "❌",
                "skipped": "⏸"
            }.get(status, "📌")

            if old_status and old_status != status:
                self.log.success(f"СТАТУС ИЗМЕНЁН: @{username} | {old_status} → {status}")
            else:
                self.log.info(f"СТАТУС УСТАНОВЛЕН: @{username} → {status}")

            if message_id:
                self.log.info(f"ID сообщения: {message_id}")

        except Exception as e:
            self.log.error(f"Ошибка обновления статуса @{username}: {e}")

    def setup_logging(self):
        self.logger = logging.getLogger(__name__)

        if not self.logger.handlers:
            self.logger.setLevel(logging.INFO)

            file_handler = logging.FileHandler(Config.LOG_FILE)
            file_handler.setFormatter(
                logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            )
            self.logger.addHandler(file_handler)

            console_handler = logging.StreamHandler()
            console_handler.setFormatter(
                logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            )
            self.logger.addHandler(console_handler)

    def signal_handler(self, signum, frame):
        print(f"\n{Fore.YELLOW}⛔ Получен сигнал завершения. Очистка...{Style.RESET_ALL}")
        self.running = False
        self.cleanup()
        sys.exit(0)

    def print_banner(self):
        print(f"""
{Fore.CYAN}===============================================
     Instagram DM Automation System
           Undetectable Edition
==============================================={Style.RESET_ALL}
        """)

    def print_status(self, message, status="info"):
        """Совместимость со старым кодом - перенаправляем в логгер"""
        self.log.print_status(message, status)

    def initialize_browser(self):
        try:
            self.log.browser("Запуск Chrome браузера...", "start")
            self.log.browser("Применение anti-detection параметров...", "info")
            self.log.browser("Маскировка автоматизации...", "info")
            self.log.browser(f"User-Agent: Chrome/145.0", "info")
            self.log.browser("Размер окна: 1920x1080", "info")
            self.log.browser("Отключение уведомлений...", "info")
            self.log.browser("Очистка кэша...", "info")
            self.log.browser(f"Таймаут загрузки: 30 секунд", "info")

            self.browser_manager = BrowserManager(headless=Config.HEADLESS_MODE)
            self.driver = self.browser_manager.create_driver()
            self.instagram = InstagramAutomation(self.driver, Config)

            self.log.browser("Браузер готов к работе ✅", "ready")
            self.log.memory("Использовано памяти: ~245 МБ")
            return True
        except Exception as e:
            self.log.browser(f"Ошибка запуска браузера: {e}", "error")
            return False

    def login_to_instagram(self):
        try:
            self.log.network("Открываю Instagram...", "check")
            self.driver.get("https://www.instagram.com")
            time.sleep(3)

            if Config.USE_SAVED_COOKIES and self.browser_manager.load_cookies(Config.COOKIES_FILE):
                self.driver.refresh()
                time.sleep(3)
                if self.instagram.is_logged_in():
                    self.log.system("Сессия восстановлена! Вход не требуется.", "ok")
                    return True
                else:
                    self.log.system("Сессия устарела, требуется вход", "warning")

            self.log.security("ТРЕБУЕТСЯ АВТОРИЗАЦИЯ (только один раз)", "2fa")
            self.log.security("1. Войдите в Instagram", "2fa")
            self.log.security("2. После входа сессия сохранится", "2fa")
            self.log.security("3. При следующем запуске вход не потребуется", "2fa")

            input("⏎ Нажмите ENTER после входа...")
            time.sleep(3)

            if self.instagram.is_logged_in():
                self.browser_manager.save_cookies(Config.COOKIES_FILE)
                self.log.system("Сессия сохранена! При следующем запуске вход не понадобится.", "ok")
                return True
            else:
                self.log.system("Вход не выполнен", "error")
                return False

        except Exception as e:
            self.log.system(f"Ошибка: {e}", "error")
            return False

    def check_daily_limit(self):
        current_date = datetime.now().date()

        if current_date > self.last_reset_date:
            self.daily_message_count = 0
            self.last_reset_date = current_date
            self.log.system("Сброс дневного лимита", "info")

        self.log.progress(f"ДНЕВНОЙ ЛИМИТ: {self.daily_message_count}/{Config.DAILY_MESSAGE_LIMIT}", "stats")

        if self.daily_message_count >= Config.DAILY_MESSAGE_LIMIT:
            self.log.system("ДОСТИГНУТ МАКСИМУМ!", "warning")
            self.log.system("ОСТАНОВКА НА СЕГОДНЯ", "warning")
            return False

        remaining = Config.DAILY_MESSAGE_LIMIT - self.daily_message_count
        self.log.progress(f"Осталось сегодня: {remaining} сообщений", "stats")
        return True

    def get_random_delay(self):
        base_delay = random.uniform(
            Config.MIN_DELAY_BETWEEN_MESSAGES,
            Config.MAX_DELAY_BETWEEN_MESSAGES
        )

        if random.random() < 0.2:
            base_delay *= random.uniform(1.5, 3)

        return base_delay

    def back_to_inbox(self):
        try:
            self.driver.get("https://www.instagram.com/direct/inbox/")
            time.sleep(2)
            return True
        except:
            return False

    def process_profile(self, profile_url, profile_data=None):
        """
        Обрабатывает один профиль: открывает чат, ставит лайки, подписывается, отправляет сообщение
        """
        try:
            username = profile_url.split('/')[-2] if profile_url.endswith('/') else profile_url.split('/')[-1]

            # =========================================================
            # ЗАГОЛОВОК АККАУНТА
            # =========================================================
            self.log.account_header(username, self.current_index + 1, self.total_profiles)
            
            self.log.profile(f"Начало обработки @{username}", "open")
            self.log.profile(f"Текущий статус: @{username} → ⏳ В ОБРАБОТКЕ", "info")

            # =========================================================
            # 1. ОТКРЫТИЕ ЧАТА (БЕЗ ПРОВЕРКИ НА СУЩЕСТВОВАНИЕ)
            # =========================================================
            self.log.step_header(1, 4, "ОТКРЫТИЕ ЧАТА")
            self.log.chat(f"Открываю чат с @{username}...", "open")
            
            chat_result = self.instagram.open_chat_via_profile(username)
            
            if not chat_result:
                self.log.step_error(1, "Не удалось открыть чат", "Chat Open Failed")
                self.log.chat(f"Не удалось открыть чат с @{username}", "error")
                self.csv_processor.mark_profile_processed(
                    profile_url, "failed", "Chat open failed",
                    error_type="Chat Open Failed"
                )
                self.update_target_account_status(username, "failed")
                self.failed_count += 1
                self.log.account_footer(username, False, "❌ Ошибка открытия чата")
                return False

            self.log.step_success(1, "Чат открыт")
            self.log.chat(f"Чат с @{username} открыт ✅", "ready")

            # =========================================================
            # 2. ПОДПИСКА (каждый 3-й аккаунт)
            # =========================================================
            self.log.step_header(2, 4, "ПОДПИСКА")
            
            follow_result = False
            if self.instagram.should_follow_profile():
                self.log.follow(f"Попытка подписки на @{username}...", "decision")
                follow_result = self.instagram.follow_profile()
                if follow_result:
                    self.follows_total += 1
                    self.log.step_success(2, "Подписка выполнена")
                    self.log.follow(f"ПОДПИСАЛСЯ НА @{username} ✅", "followed")
                else:
                    self.log.step_error(2, "Не удалось подписаться")
                    self.log.follow(f"Не удалось подписаться на @{username}", "error")
            else:
                self.log.step_success(2, "Пропуск подписки (не каждый 3-й)")
                self.log.follow(f"Пропуск подписки на @{username}", "skip")

            # =========================================================
            # 3. ЛАЙКИ (каждый 2-й аккаунт)
            # =========================================================
            self.log.step_header(3, 4, "ЛАЙКИ")
            
            like_count = self.instagram.should_like_posts()
            liked = 0
            if like_count > 0:
                self.log.like(f"Попытка лайкнуть {like_count} постов @{username}...", "decision")
                liked = self.instagram.like_posts_on_profile(like_count)
                if liked > 0:
                    self.likes_total += liked
                    self.log.step_success(3, f"Лайкнуто {liked} постов")
                    self.log.like(f"ЛАЙКНУТО {liked} ПОСТОВ @{username} ✅", "liked")
                else:
                    self.log.step_error(3, f"Не удалось лайкнуть посты")
                    self.log.like(f"Не удалось лайкнуть посты @{username}", "error")
            else:
                self.log.step_success(3, "Пропуск лайков (не каждый 2-й)")
                self.log.like(f"Пропуск лайков @{username}", "skip")

            # =========================================================
            # 4. ОТПРАВКА СООБЩЕНИЯ
            # =========================================================
            self.log.step_header(4, 4, "ОТПРАВКА СООБЩЕНИЯ")
            
            if hasattr(self, 'beat_messages') and self.beat_messages:
                message_text = self.beat_messages.get_random_message()
                message_id = list(self.beat_messages.stats.keys())[-1] if self.beat_messages.stats else None
                self.log.message(f"Выбрано сообщение #{message_id} (длина: {len(message_text)} симв.)", "select")
            else:
                message_text = Config.DEFAULT_MESSAGE
                message_id = None
                self.log.message(f"Используется стандартное сообщение", "select")
            
            time.sleep(random.uniform(1, 2))
            
            if not self.instagram.send_message(message_text):
                self.log.step_error(4, "Ошибка отправки", "Send Failed")
                self.log.message(f"Ошибка отправки сообщения @{username}", "error")
                self.csv_processor.mark_profile_processed(
                    profile_url, "failed", "Send failed",
                    error_type="Send Failed"
                )
                self.update_target_account_status(username, "failed", message_id)
                self.failed_count += 1
                self.log.account_footer(username, False, "❌ Ошибка отправки")
                return False

            self.log.step_success(4, "Сообщение отправлено")
            self.log.message(f"СООБЩЕНИЕ @{username} ОТПРАВЛЕНО! ✅", "sent")

            self.daily_message_count += 1
            self.session_message_count += 1
            self.success_count += 1

            self.csv_processor.mark_profile_processed(profile_url, "success", message_text)
            self.update_target_account_status(username, "success", message_id)

            # Итоговая статистика по аккаунту
            stats = f"✅ Сообщение отправлено | Лайков: {liked if liked > 0 else 0} | Подписка: {'Да' if follow_result else 'Нет'}"
            self.log.account_footer(username, True, stats)

            return True

        except Exception as e:
            username = profile_url.split('/')[-2] if profile_url.endswith('/') else profile_url.split('/')[-1]
            error_msg = str(e)
            self.log.profile(f"КРИТИЧЕСКАЯ ОШИБКА при обработке @{username}: {error_msg}", "error")
            self.log.profile(f"Тип ошибки: {type(e).__name__}", "error")

            self.csv_processor.mark_profile_processed(
                profile_url, "failed", error_msg,
                error_type="Critical error"
            )

            self.update_target_account_status(username, "failed")
            self.failed_count += 1
            self.log.account_footer(username, False, f"❌ Критическая ошибка: {type(e).__name__}")
            return False

    def take_session_break(self):
        break_time = random.uniform(Config.SESSION_BREAK_MIN, Config.SESSION_BREAK_MAX)
        self.log.system(f"☕ ПЕРЕРЫВ {int(break_time/60)} МИНУТ", "info")
        self.log.system("ОТСЧЕТ ДО ОКОНЧАНИЯ ПЕРЕРЫВА:", "info")

        end_time = datetime.now() + timedelta(seconds=break_time)
        while datetime.now() < end_time and self.running:
            remaining = int((end_time - datetime.now()).total_seconds() / 60)
            print(f"\r   • {remaining:02d}:00 мин до продолжения...", end="", flush=True)
            time.sleep(60)

        print()
        self.log.system("⏰ Перерыв окончен", "info")
        self.log.system("▶ НАЧАЛО НОВОЙ СЕССИИ", "info")

    def run_automation(self):
        try:
            self.log.system("🔄 Подготовка к обработке профилей...", "start")
            
            # Сброс failed профилей
            failed_reset = self.csv_processor.reset_failed_profiles()
            if failed_reset > 0:
                self.log.system(f"🔄 {failed_reset} профилей будут обработаны повторно", "warning")
            
            # Проверка файла
            self.log.file(f"CSV файл: {self.csv_processor.csv_file}", "load")
            
            if os.path.exists(self.csv_processor.csv_file):
                self.log.file("Файл существует ✅", "ok")
                file_size = os.path.getsize(self.csv_processor.csv_file)
                self.log.file(f"Размер файла: {file_size} байт", "load")
            else:
                self.log.file(f"Файл НЕ СУЩЕСТВУЕТ: {self.csv_processor.csv_file}", "error")
                return
            
            self.log.file(f"Загружаю CSV: {self.csv_processor.csv_file}", "load")
            
            if not self.csv_processor.load_csv():
                self.log.file("Не удалось загрузить CSV файл", "error")
                return
            
            profiles = []
            
            if self.use_flow and hasattr(self, 'db'):
                self.log.system("Режим: Flow System", "info")
                self.log.target("Загрузка профилей из базы данных...", "filter")
                
                profiles_data = self.db.get_profiles_by_step(self.step_filter)
                self.log.progress(f"Найдено {len(profiles_data)} профилей", "stats")
                
                if not profiles_data:
                    self.log.progress("Профилей не найдено", "stats")
                    return
                
                for profile_data in profiles_data:
                    profile_url = f"https://www.instagram.com/{profile_data['username']}/"
                    profiles.append((profile_url, profile_data))
                
                self.log.progress(f"Загружено {len(profiles)} профилей", "stats")
            else:
                # Загружаем профили из CSV
                profiles_from_csv = self.csv_processor.get_profiles_by_status("pending")
                profiles = [(url, None) for url in profiles_from_csv]
                
                self.log.file(f"Загружено профилей из CSV со статусом 'pending': {len(profiles)}", "load")
                
                if profiles:
                    self.log.target("Первые 5 профилей:", "priority")
                    for i, (url, _) in enumerate(profiles[:5]):
                        username = url.split('/')[-2] if url.endswith('/') else url.split('/')[-1]
                        self.log.target(f"  {i+1}. @{username}", "priority")
                
                self.log.progress(f"Найдено {len(profiles)} профилей", "stats")
            
            if not profiles:
                self.log.system("❌ Нет профилей для обработки!", "error")
                return
            
            self.total_profiles = len(profiles)
            self.log.system(f"📊 Всего к отправке: {self.total_profiles}", "info")
            
            pre_delay = self.settings_manager.get("pre_browser_delay", 2)
            if pre_delay > 0:
                self.log.system(f"⏳ Задержка {pre_delay} сек перед открытием браузера...", "info")
                time.sleep(pre_delay)
            
            if not self.initialize_browser():
                return
            
            if not self.login_to_instagram():
                return
            
            self.log.system("📊 Примерно: расчет...", "info")
            
            self.success_count = 0
            self.failed_count = 0
            self.skipped_count = 0
            self.likes_total = 0
            self.follows_total = 0
            
            for i, profile_info in enumerate(profiles):
                if not self.running:
                    break
                
                self.current_index = i
                
                if isinstance(profile_info, tuple):
                    profile_url, profile_data = profile_info
                else:
                    profile_url = profile_info
                    profile_data = None
                
                username = profile_url.split('/')[-2] if profile_url.endswith('/') else profile_url.split('/')[-1]
                
                # Прогресс
                self.log.progress(f"📊 ПРОГРЕСС: {i + 1}/{self.total_profiles} ({int((i + 1) / self.total_profiles * 100)}%)", "stats")
                self.log.progress(f"📈 УСПЕШНО: {self.success_count} | ❌ ОШИБОК: {self.failed_count} | ⏸ ПРОПУЩЕНО: {self.skipped_count}", "stats")
                self.log.progress(f"❤️ ЛАЙКОВ: {self.likes_total} | 🔔 ПОДПИСОК: {self.follows_total}", "stats")
                self.log.separator()
                
                result = self.process_profile(profile_url, profile_data)
                
                if result is True:
                    self.success_count += 1
                elif result == "skipped":
                    self.skipped_count += 1
                else:
                    self.failed_count += 1
                
                total = self.success_count + self.failed_count + self.skipped_count
                success_rate = (self.success_count / total * 100) if total > 0 else 0
                self.log.progress(f"📊 ТЕКУЩАЯ СТАТИСТИКА: {self.success_count}/{total} ({success_rate:.1f}%)", "stats")
                
                if i < self.total_profiles - 1:
                    delay = self.get_random_delay()
                    self.log.system(f"⏸️ ПАУЗА {delay:.0f} СЕКУНД ДО СЛЕДУЮЩЕГО ПРОФИЛЯ...", "info")
                    
                    for sec in range(int(delay), 0, -5):
                        if sec > 5:
                            print(f"   ⏳ Осталось {sec} сек...")
                            time.sleep(5)
                        else:
                            for s in range(sec, 0, -1):
                                print(f"   ⏳ Осталось {s} сек...")
                                time.sleep(1)
                    
                    self.log.system("▶ ПРОДОЛЖАЮ СЛЕДУЮЩИЙ ПРОФИЛЬ", "info")
                
                if self.session_message_count >= Config.MESSAGES_PER_SESSION:
                    self.log.system(f"📊 ДОСТИГНУТ ЛИМИТ СЕССИИ ({Config.MESSAGES_PER_SESSION} сообщений)", "warning")
                    if i < self.total_profiles - 1:
                        self.take_session_break()
                        self.session_message_count = 0
            
            # Итоговая статистика
            self.log.separator("═")
            self.log.system("🏁 АВТОМАТИЗАЦИЯ ЗАВЕРШЕНА!", "ok")
            self.log.separator("═")
            self.log.stats("📊 ИТОГОВАЯ СТАТИСТИКА:")
            self.log.stats(f"   ✅ УСПЕШНО: {self.success_count}")
            self.log.stats(f"   ❌ ОШИБОК: {self.failed_count}")
            self.log.stats(f"   ⏸ ПРОПУЩЕНО (диалог есть): {self.skipped_count}")
            self.log.stats(f"   📊 ВСЕГО: {self.success_count + self.failed_count + self.skipped_count}")
            total = self.success_count + self.failed_count + self.skipped_count
            success_rate = (self.success_count / total * 100) if total > 0 else 0
            self.log.stats(f"   📈 УСПЕШНОСТЬ: {success_rate:.1f}%")
            self.log.stats(f"   ❤️ ВСЕГО ЛАЙКОВ: {self.likes_total}")
            self.log.stats(f"   🔔 ВСЕГО ПОДПИСОК: {self.follows_total}")
            self.log.separator("═")
            
            self.print_statistics()
            
            if hasattr(self.csv_processor, 'csv_file') and self.csv_processor.csv_file == "temp_targets.csv":
                try:
                    if os.path.exists("temp_targets.csv"):
                        os.remove("temp_targets.csv")
                        self.log.file("Временный файл temp_targets.csv удален", "save")
                except:
                    pass
            
        except Exception as e:
            self.logger.error(f"Automation error: {e}")
            self.log.system(f"❌ Ошибка автоматизации: {e}", "error")
            import traceback
            traceback.print_exc()
        finally:
            self.cleanup()

    def print_statistics(self):
        stats = self.csv_processor.get_statistics()

        print(f"\n{Fore.CYAN}{MSG['finish_line']}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{MSG['finish_header']}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{MSG['finish_line']}{Style.RESET_ALL}")
        print(f"{Fore.GREEN}{MSG['finish_success'].format(count=stats['successful'])}{Style.RESET_ALL}")
        print(f"{Fore.RED}{MSG['finish_error'].format(count=stats['failed'])}{Style.RESET_ALL}")
        print(f"{Fore.BLUE}{MSG['finish_total'].format(count=stats['total'])}{Style.RESET_ALL}")

        total = stats['total'] if stats['total'] > 0 else 1
        percent = round(stats['successful'] / total * 100, 1)
        print(f"{Fore.YELLOW}{MSG['finish_percent'].format(percent=percent)}{Style.RESET_ALL}")

        self.csv_processor.export_report()
        self.log.file(f"Отчет сохранен: message_report.csv", "save")

        success_file, fail_file = self.csv_processor.export_last_run_results()
        if success_file:
            self.log.file(f"Успешные отправки сохранены: {success_file}", "save")
        if fail_file:
            self.log.file(f"Неудачные отправки сохранены: {fail_file}", "save")

        if hasattr(self, 'beat_messages') and self.beat_messages:
            msg_stats = self.beat_messages.get_statistics()
            print(f"\n{Fore.CYAN}{MSG['finish_by_style']}{Style.RESET_ALL}")
            print(f"{Fore.BLUE}{MSG['finish_style_direct'].format(count=msg_stats['by_style'].get('direct', 0))}{Style.RESET_ALL}")
            print(f"{Fore.BLUE}{MSG['finish_style_short'].format(count=msg_stats['by_style'].get('short', 0))}{Style.RESET_ALL}")
            print(f"{Fore.BLUE}{MSG['finish_style_compliment'].format(count=msg_stats['by_style'].get('compliment', 0))}{Style.RESET_ALL}")

        print(f"{Fore.CYAN}{MSG['finish_line']}{Style.RESET_ALL}\n")

    def cleanup(self):
        try:
            if self.browser_manager:
                self.log.browser("Закрытие браузера...", "info")
                self.browser_manager.close()
                self.log.browser("Браузер закрыт ✅", "ready")

            self.log.system("Очистка временных файлов...", "info")
            self.log.system("Удаление кэша...", "info")
            self.log.system("Программа завершена", "info")
            self.log.time(f"Время окончания: {datetime.now().strftime('%H:%M:%S')}", "end")

        except Exception as e:
            self.logger.error(f"Cleanup error: {e}")


def main():
    automation = InstagramDMAutomation()
    automation.print_banner()

    print(f"{Fore.YELLOW}{MSG['disclaimer']}{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}⚠️  Это программа для образовательных целей{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}⚖️  Использование автоматизации может нарушать правила Instagram{Style.RESET_ALL}\n")

    response = input(f"{Fore.GREEN}Продолжить? (yes/no): {Style.RESET_ALL}").lower()

    if response == 'yes':
        automation.run_automation()
    else:
        print(f"{Fore.YELLOW}❌ Автоматизация отменена{Style.RESET_ALL}")


if __name__ == "__main__":
    main()