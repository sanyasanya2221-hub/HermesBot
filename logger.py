"""
Система оповещений для Instagram Automation
С эмодзи, цветами и группировкой по типам
"""

import time
from datetime import datetime
from colorama import init, Fore, Style

# Инициализация colorama
init(autoreset=True)


class Logger:
    """Универсальный логгер с цветами и эмодзи"""
    
    # Цвета для разных уровней
    COLORS = {
        'success': Fore.GREEN,
        'error': Fore.RED,
        'warning': Fore.YELLOW,
        'info': Fore.CYAN,
        'debug': Fore.LIGHTBLACK_EX,
        'highlight': Fore.WHITE,
        'green': Fore.GREEN,
        'red': Fore.RED,
        'yellow': Fore.YELLOW,
        'blue': Fore.BLUE,
        'cyan': Fore.CYAN,
        'magenta': Fore.MAGENTA,
    }
    
    def __init__(self, enabled=True, show_debug=False):
        self.enabled = enabled
        self.show_debug = show_debug
        self.last_message = ""
        self.last_time = 0
        self.indent = 0
    
    def _format(self, message, emoji=None, color=None):
        """Форматирует сообщение с эмодзи и цветом"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        
        # Индентация
        indent_str = "  " * self.indent
        
        # Выбираем цвет
        color_str = self.COLORS.get(color, Fore.WHITE)
        
        # Форматируем
        if emoji:
            return f"{Fore.LIGHTBLACK_EX}[{timestamp}]{Style.RESET_ALL} {color_str}{emoji} {indent_str}{message}{Style.RESET_ALL}"
        else:
            return f"{Fore.LIGHTBLACK_EX}[{timestamp}]{Style.RESET_ALL} {color_str}{indent_str}{message}{Style.RESET_ALL}"
    
    def log(self, message, category="info", emoji=None, color=None, debug=False, indent=None):
        """Основной метод логирования"""
        if not self.enabled:
            return
        
        # Пропускаем debug сообщения если они отключены
        if debug and not self.show_debug:
            return
        
        # Устанавливаем индентацию
        if indent is not None:
            old_indent = self.indent
            self.indent = indent
        
        formatted = self._format(message, emoji, color)
        print(formatted)
        
        # Восстанавливаем индентацию
        if indent is not None:
            self.indent = old_indent
        
        # Сохраняем последнее сообщение
        self.last_message = message
        self.last_time = time.time()
    
    # =========================================================
    # ПРОФИЛЬ
    # =========================================================
    
    def profile(self, message, status="info", indent=None):
        """Оповещения о профиле"""
        emoji_map = {
            'open': '📂',
            'loading': '⏳',
            'loaded': '✅',
            'private': '🔒',
            'not_found': '❌',
            'error': '❌',
            'warning': '⚠️',
            'info': '👤',
            'stats': '📊'
        }
        color_map = {
            'loaded': 'green',
            'error': 'red',
            'not_found': 'red',
            'warning': 'yellow',
            'private': 'yellow',
            'open': 'cyan',
            'stats': 'blue'
        }
        emoji = emoji_map.get(status, '👤')
        color = color_map.get(status, None)
        self.log(message, 'profile', emoji, color, indent=indent)
    
    # =========================================================
    # ЛАЙКИ
    # =========================================================
    
    def like(self, message, status="info", indent=None):
        """Оповещения о лайках"""
        emoji_map = {
            'decision': '🎲',
            'search': '🔍',
            'found': '✅',
            'not_found': '⚠️',
            'click': '👆',
            'liked': '❤️',
            'already': '⏭️',
            'error': '❌',
            'stats': '📊',
            'open': '📸',
            'close': '📸',
            'skip': '⏭️',
            'limit': '🛡️',
            'loading': '⏳'
        }
        color_map = {
            'liked': 'green',
            'found': 'green',
            'error': 'red',
            'warning': 'yellow',
            'not_found': 'yellow',
            'limit': 'yellow',
            'decision': 'magenta',
            'stats': 'blue',
            'open': 'cyan',
            'close': 'cyan'
        }
        emoji = emoji_map.get(status, '❤️')
        color = color_map.get(status, None)
        self.log(message, 'like', emoji, color, indent=indent)
    
    def like_post(self, num, message, status="info", indent=1):
        """Оповещения о конкретном посте"""
        emoji_map = {
            'open': '📸',
            'loading': '⏳',
            'search': '🔍',
            'found': '✅',
            'click': '👆',
            'liked': '❤️',
            'already': '⏭️',
            'error': '❌',
            'close': '📸',
            'warning': '⚠️',
            'not_found': '⚠️'
        }
        color_map = {
            'liked': 'green',
            'found': 'green',
            'error': 'red',
            'warning': 'yellow',
            'already': 'yellow',
            'not_found': 'yellow'
        }
        emoji = emoji_map.get(status, '📸')
        color = color_map.get(status, None)
        self.log(f"Пост #{num}: {message}", 'like', emoji, color, indent=indent)
    
    # =========================================================
    # ПОДПИСКИ
    # =========================================================
    
    def follow(self, message, status="info", indent=None):
        """Оповещения о подписках"""
        emoji_map = {
            'decision': '🎲',
            'search': '🔍',
            'found': '✅',
            'not_found': '⚠️',
            'click': '👆',
            'followed': '🔔',
            'already': '⏭️',
            'error': '❌',
            'limit': '🛡️',
            'skip': '⏭️',
            'disabled': '🚫',
            'warning': '⚠️'
        }
        color_map = {
            'followed': 'green',
            'found': 'green',
            'error': 'red',
            'warning': 'yellow',
            'not_found': 'yellow',
            'limit': 'yellow',
            'decision': 'magenta',
            'disabled': 'yellow'
        }
        emoji = emoji_map.get(status, '🔔')
        color = color_map.get(status, None)
        self.log(message, 'follow', emoji, color, indent=indent)
    
    # =========================================================
    # СООБЩЕНИЯ
    # =========================================================
    
    def message(self, message, status="info", indent=None):
        """Оповещения о сообщениях"""
        emoji_map = {
            'select': '📝',
            'search': '🔍',
            'found': '✅',
            'not_found': '⚠️',
            'click': '👆',
            'typing': '⌨️',
            'send': '📤',
            'sent': '✅',
            'error': '❌',
            'warning': '⚠️',
            'limit': '🛡️',
            'loading': '⏳'
        }
        color_map = {
            'sent': 'green',
            'found': 'green',
            'error': 'red',
            'warning': 'yellow',
            'not_found': 'yellow',
            'limit': 'yellow',
            'typing': 'cyan',
            'send': 'magenta'
        }
        emoji = emoji_map.get(status, '📨')
        color = color_map.get(status, None)
        self.log(message, 'message', emoji, color, indent=indent)
    
    # =========================================================
    # ЧАТ
    # =========================================================
    
    def chat(self, message, status="info", indent=None):
        """Оповещения о чате"""
        emoji_map = {
            'open': '📂',
            'check': '🔍',
            'exists': 'ℹ️',
            'new': '🆕',
            'found': '✅',
            'not_found': '⚠️',
            'click': '👆',
            'loading': '⏳',
            'ready': '✅',
            'error': '❌',
            'warning': '⚠️',
            'scroll': '📜',
            'search': '🔍'
        }
        color_map = {
            'found': 'green',
            'ready': 'green',
            'new': 'green',
            'error': 'red',
            'warning': 'yellow',
            'not_found': 'yellow',
            'exists': 'yellow',
            'open': 'cyan',
            'scroll': 'cyan',
            'check': 'blue'
        }
        emoji = emoji_map.get(status, '💬')
        color = color_map.get(status, None)
        self.log(message, 'chat', emoji, color, indent=indent)
    
    # =========================================================
    # БРАУЗЕР
    # =========================================================
    
    def browser(self, message, status="info", indent=None):
        """Оповещения о браузере"""
        emoji_map = {
            'start': '🚀',
            'ready': '✅',
            'error': '❌',
            'warning': '⚠️',
            'info': 'ℹ️',
            'loading': '⏳'
        }
        color_map = {
            'ready': 'green',
            'error': 'red',
            'warning': 'yellow',
            'start': 'magenta'
        }
        emoji = emoji_map.get(status, '🌐')
        color = color_map.get(status, None)
        self.log(message, 'browser', emoji, color, indent=indent)
    
    # =========================================================
    # СЕТЬ
    # =========================================================
    
    def network(self, message, status="info", indent=None):
        """Оповещения о сети"""
        emoji_map = {
            'check': '🔍',
            'ok': '✅',
            'slow': '⚠️',
            'error': '❌',
            'reconnect': '🔄',
            'loading': '⏳'
        }
        color_map = {
            'ok': 'green',
            'error': 'red',
            'slow': 'yellow',
            'reconnect': 'yellow'
        }
        emoji = emoji_map.get(status, '📡')
        color = color_map.get(status, None)
        self.log(message, 'network', emoji, color, indent=indent)
    
    # =========================================================
    # БЕЗОПАСНОСТЬ
    # =========================================================
    
    def security(self, message, status="info", indent=None):
        """Оповещения о безопасности"""
        emoji_map = {
            'check': '🔍',
            'block': '🛡️',
            'captcha': '🤖',
            '2fa': '🔐',
            'warning': '⚠️',
            'ok': '✅',
            'error': '❌'
        }
        color_map = {
            'ok': 'green',
            'error': 'red',
            'warning': 'yellow',
            'block': 'yellow',
            'captcha': 'yellow'
        }
        emoji = emoji_map.get(status, '🔐')
        color = color_map.get(status, None)
        self.log(message, 'security', emoji, color, indent=indent)
    
    # =========================================================
    # ПРОГРЕСС
    # =========================================================
    
    def progress(self, message, status="info", indent=None):
        """Оповещения о прогрессе"""
        emoji_map = {
            'stats': '📊',
            'time': '⏱️',
            'speed': '📈',
            'quality': '📊',
            'estimate': '⏱️'
        }
        emoji = emoji_map.get(status, '📊')
        color = 'blue' if status == 'stats' else 'cyan' if status == 'time' else 'green' if status == 'speed' else None
        self.log(message, 'progress', emoji, color, indent=indent)
    
    # =========================================================
    # ФАЙЛЫ
    # =========================================================
    
    def file(self, message, status="info", indent=None):
        """Оповещения о файлах"""
        emoji_map = {
            'load': '📂',
            'save': '💾',
            'error': '❌',
            'ok': '✅',
            'warning': '⚠️',
            'create': '📁'
        }
        color_map = {
            'ok': 'green',
            'error': 'red',
            'warning': 'yellow',
            'load': 'cyan',
            'save': 'magenta'
        }
        emoji = emoji_map.get(status, '📁')
        color = color_map.get(status, None)
        self.log(message, 'file', emoji, color, indent=indent)
    
    # =========================================================
    # СИСТЕМА
    # =========================================================
    
    def system(self, message, status="info", indent=None):
        """Оповещения о системе"""
        emoji_map = {
            'start': '🚀',
            'stop': '⏹️',
            'warning': '⚠️',
            'error': '❌',
            'ok': '✅',
            'info': '⚙️'
        }
        color_map = {
            'ok': 'green',
            'error': 'red',
            'warning': 'yellow',
            'start': 'magenta',
            'stop': 'yellow'
        }
        emoji = emoji_map.get(status, '⚙️')
        color = color_map.get(status, None)
        self.log(message, 'system', emoji, color, indent=indent)
    
    # =========================================================
    # СОВЕТЫ
    # =========================================================
    
    def tip(self, message, indent=None):
        """Оповещения-советы"""
        self.log(f"💡 {message}", 'tip', None, 'yellow', indent=indent)
    
    # =========================================================
    # ПОВТОРЫ
    # =========================================================
    
    def retry(self, message, status="info", indent=None):
        """Оповещения о повторных попытках"""
        emoji_map = {
            'attempt': '🔄',
            'success': '✅',
            'error': '❌',
            'skip': '⏭️',
            'warning': '⚠️'
        }
        color_map = {
            'success': 'green',
            'error': 'red',
            'warning': 'yellow',
            'skip': 'yellow'
        }
        emoji = emoji_map.get(status, '🔄')
        color = color_map.get(status, None)
        self.log(message, 'retry', emoji, color, indent=indent)
    
    # =========================================================
    # БАЗА ДАННЫХ
    # =========================================================
    
    def database(self, message, status="info", indent=None):
        """Оповещения о базе данных"""
        emoji_map = {
            'save': '💾',
            'load': '📂',
            'update': '🔄',
            'error': '❌',
            'ok': '✅',
            'warning': '⚠️'
        }
        color_map = {
            'ok': 'green',
            'error': 'red',
            'warning': 'yellow',
            'save': 'magenta'
        }
        emoji = emoji_map.get(status, '💾')
        color = color_map.get(status, None)
        self.log(message, 'database', emoji, color, indent=indent)
    
    # =========================================================
    # ВРЕМЯ
    # =========================================================
    
    def time(self, message, status="info", indent=None):
        """Оповещения о времени"""
        emoji_map = {
            'start': '⏰',
            'end': '⏰',
            'remaining': '⏱️',
            'estimate': '⏱️'
        }
        emoji = emoji_map.get(status, '⏰')
        self.log(message, 'time', emoji, None, indent=indent)
    
    # =========================================================
    # GUI
    # =========================================================
    
    def gui(self, message, indent=None):
        """Оповещения о GUI"""
        self.log(message, 'gui', '👆', None, indent=indent)
    
    # =========================================================
    # АККАУНТ
    # =========================================================
    
    def account(self, message, status="info", indent=None):
        """Оповещения об аккаунте"""
        emoji_map = {
            'check': '🔍',
            'active': '✅',
            'private': '🔒',
            'blocked': '🚫',
            'shadowban': '⚠️',
            'stats': '📊',
            'created': '📅',
            'info': '👤'
        }
        color_map = {
            'active': 'green',
            'blocked': 'red',
            'private': 'yellow',
            'shadowban': 'yellow'
        }
        emoji = emoji_map.get(status, '👤')
        color = color_map.get(status, None)
        self.log(message, 'account', emoji, color, indent=indent)
    
    # =========================================================
    # ТАРГЕТИНГ
    # =========================================================
    
    def target(self, message, status="info", indent=None):
        """Оповещения о таргетинге"""
        emoji_map = {
            'filter': '🔍',
            'stats': '📊',
            'priority': '🎯'
        }
        emoji = emoji_map.get(status, '🎯')
        self.log(message, 'target', emoji, None, indent=indent)
    
    # =========================================================
    # ЗАГРУЗКА СТРАНИЦ
    # =========================================================
    
    def loading(self, message, status="info", indent=None):
        """Оповещения о загрузке страниц"""
        emoji_map = {
            'start': '📄',
            'loading': '⏳',
            'done': '✅',
            'slow': '⚠️',
            'timeout': '❌'
        }
        color_map = {
            'done': 'green',
            'timeout': 'red',
            'slow': 'yellow'
        }
        emoji = emoji_map.get(status, '📄')
        color = color_map.get(status, None)
        self.log(message, 'loading', emoji, color, indent=indent)
    
    # =========================================================
    # СТАТИСТИКА
    # =========================================================
    
    def stats(self, message, indent=None):
        """Оповещения о статистике"""
        self.log(message, 'stats', '📊', 'blue', indent=indent)
    
    # =========================================================
    # ПАМЯТЬ И РЕСУРСЫ
    # =========================================================
    
    def memory(self, message, indent=None):
        """Оповещения о памяти"""
        self.log(message, 'memory', '💻', None, indent=indent)
    
    # =========================================================
    # ЛОГИ
    # =========================================================
    
    def log_file(self, message, status="info", indent=None):
        """Оповещения о логах"""
        emoji_map = {
            'write': '📝',
            'read': '📂',
            'error': '❌',
            'ok': '✅'
        }
        color_map = {
            'ok': 'green',
            'error': 'red'
        }
        emoji = emoji_map.get(status, '📝')
        color = color_map.get(status, None)
        self.log(message, 'log', emoji, color, indent=indent)
    
    # =========================================================
    # РАЗДЕЛИТЕЛИ
    # =========================================================
    
    def separator(self, char="━", length=60):
        """Печатает разделитель"""
        print(f"{Fore.LIGHTBLACK_EX}{char * length}{Style.RESET_ALL}")
    
    def header(self, title, char="━", length=70):
        """Печатает заголовок"""
        print(f"{Fore.LIGHTBLACK_EX}{char * length}{Style.RESET_ALL}")
        print(f"{Fore.WHITE}{Style.BRIGHT}  {title}{Style.RESET_ALL}")
        print(f"{Fore.LIGHTBLACK_EX}{char * length}{Style.RESET_ALL}")
    
    def account_header(self, username, num, total):
        """Печатает заголовок для аккаунта"""
        self.separator()
        self.log(f"АККАУНТ #{num}/{total}: @{username}", 'profile', '🎯', 'highlight')
        self.separator()
    
    def account_footer(self, username, success=True, stats=None):
        """Печатает подвал для аккаунта"""
        if success:
            self.log(f"АККАУНТ @{username} ОБРАБОТАН УСПЕШНО ✅", 'profile', '✅', 'green')
        else:
            self.log(f"АККАУНТ @{username} НЕ УДАЛОСЬ ОБРАБОТАТЬ ❌", 'profile', '❌', 'red')
        if stats:
            self.log(f"📊 Статистика: {stats}", 'profile', None, 'blue')
        self.separator()
    
    def step_header(self, step_num, total_steps, description):
        """Печатает заголовок шага"""
        self.log(f"[{step_num}/{total_steps}] {description}", 'info', f'🔹', 'cyan')
    
    def step_success(self, step_num, description):
        """Печатает успешный шаг"""
        self.log(f"[{step_num}] {description} ✅", 'info', None, 'green')
    
    def step_error(self, step_num, description, error=None):
        """Печатает шаг с ошибкой"""
        msg = f"[{step_num}] {description} ❌"
        if error:
            msg += f" ({error})"
        self.log(msg, 'info', None, 'red')
    
    # =========================================================
    # ОБЩИЕ МЕТОДЫ
    # =========================================================
    
    def info(self, message, indent=None):
        """Информационное сообщение"""
        self.log(message, 'info', 'ℹ️', None, indent=indent)
    
    def success(self, message, indent=None):
        """Сообщение об успехе"""
        self.log(message, 'success', '✅', 'green', indent=indent)
    
    def warning(self, message, indent=None):
        """Предупреждение"""
        self.log(message, 'warning', '⚠️', 'yellow', indent=indent)
    
    def error(self, message, indent=None):
        """Сообщение об ошибке"""
        self.log(message, 'error', '❌', 'red', indent=indent)
    
    def debug(self, message, indent=None):
        """Отладочное сообщение"""
        self.log(message, 'debug', '🔍', 'lightblack_ex', debug=True, indent=indent)
    
    # =========================================================
    # ПРОКСИ-МЕТОД ДЛЯ СОВМЕСТИМОСТИ
    # =========================================================
    
    def print_status(self, message, status="info"):
        """Совместимость со старым кодом"""
        self.log(message, status)


# Создаём глобальный экземпляр для удобства
log = Logger()