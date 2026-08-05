"""
Browser manager with anti-detection features
Автоматически определяет версию ChromeDriver
"""
import undetected_chromedriver as uc
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
import random
import os
import json
import time

# Пытаемся импортировать webdriver-manager для автоопределения
try:
    from webdriver_manager.chrome import ChromeDriverManager
    USE_MANAGER = True
except ImportError:
    USE_MANAGER = False
    print("⚠️ webdriver-manager не установлен. Установите: pip install webdriver-manager")


class BrowserManager:
    def __init__(self, headless=False, use_running_chrome=False, debug_port=9222):
        self.headless = headless
        self.use_running_chrome = False  # ВСЕГДА False - всегда запускаем новый
        self.debug_port = debug_port
        self.driver = None
        self.is_attached = False
        
    def create_driver(self):
        """
        Создает новый драйвер с автоматическим определением версии
        Всегда запускает новый браузер
        """
        print("🚀 Запуск нового браузера...")
        
        try:
            # =========================================================
            # НАСТРОЙКА ОПЦИЙ
            # =========================================================
            options = uc.ChromeOptions()
            
            # Антидетект
            options.add_argument('--disable-blink-features=AutomationControlled')
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--disable-gpu')
            
            # Размер окна (случайный)
            width = random.randint(1200, 1920)
            height = random.randint(800, 1080)
            options.add_argument(f'--window-size={width},{height}')
            
            # Язык (случайный)
            languages = ['en-US', 'en-GB', 'ru-RU']
            options.add_argument(f'--lang={random.choice(languages)}')
            
            # Отключение уведомлений
            prefs = {
                'credentials_enable_service': False,
                'profile.password_manager_enabled': False,
                'profile.default_content_setting_values.notifications': 2,
            }
            options.add_experimental_option('prefs', prefs)
            
            # Headless режим
            if self.headless:
                options.add_argument('--headless=new')
            
            # =========================================================
            # СОЗДАНИЕ ДРАЙВЕРА (2 способа)
            # =========================================================
            
            # СТРАТЕГИЯ 1: ЧЕРЕЗ WEBDRIVER-MANAGER (РЕКОМЕНДУЕТСЯ)
            if USE_MANAGER:
                print("📦 Использую webdriver-manager для автоопределения версии...")
                try:
                    service = Service(ChromeDriverManager().install())
                    self.driver = webdriver.Chrome(service=service, options=options)
                    print("✅ Браузер запущен через webdriver-manager")
                except Exception as e:
                    print(f"⚠️ webdriver-manager ошибка: {e}")
                    print("🔄 Пробую undetected-chromedriver...")
                    self.driver = uc.Chrome(options=options)
            
            # СТРАТЕГИЯ 2: UNDETECTED-CHROMEDRIVER (БЕЗ УКАЗАНИЯ ВЕРСИИ)
            else:
                print("📦 Использую undetected-chromedriver (автоопределение)...")
                # version_main=None означает "автоматически определить"
                self.driver = uc.Chrome(options=options, version_main=None)
                print("✅ Браузер запущен через undetected-chromedriver")
            
            # =========================================================
            # АНТИДЕТЕКТ
            # =========================================================
            self.driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
                'source': '''
                    Object.defineProperty(navigator, 'webdriver', {
                        get: () => undefined
                    });
                    window.chrome = { runtime: {} };
                '''
            })
            
            print("✅ Новый браузер запущен и готов к работе")
            return self.driver
            
        except Exception as e:
            print(f"❌ Ошибка запуска: {e}")
            print("")
            print("🛠️ ПОПРОБУЙТЕ:")
            print("1. Обновите библиотеки:")
            print("   pip install --upgrade undetected-chromedriver webdriver-manager")
            print("2. Очистите кэш:")
            print("   rmdir /s /q C:\\Users\\%USERNAME%\\.cache\\selenium")
            print("3. Убедитесь, что Chrome установлен")
            raise
    
    def close(self):
        """Закрывает браузер"""
        if self.driver:
            print("🌐 Закрытие браузера...")
            try:
                self.driver.quit()
                print("✅ Браузер закрыт")
            except:
                pass
            finally:
                self.driver = None
    
    def save_cookies(self, filename='instagram_cookies.json'):
        """Сохраняет cookies"""
        try:
            cookies = self.driver.get_cookies()
            with open(filename, 'w') as f:
                json.dump(cookies, f, indent=2)
            print("🍪 Сессия сохранена!")
            return True
        except Exception as e:
            print(f"❌ Ошибка сохранения: {e}")
            return False

    def load_cookies(self, filename='instagram_cookies.json'):
        """Загружает cookies"""
        try:
            if os.path.exists(filename):
                with open(filename, 'r') as f:
                    cookies = json.load(f)
                    for cookie in cookies:
                        try:
                            self.driver.add_cookie(cookie)
                        except:
                            pass
                print("🍪 Сессия загружена!")
                return True
        except Exception as e:
            print(f"❌ Ошибка загрузки: {e}")
        return False