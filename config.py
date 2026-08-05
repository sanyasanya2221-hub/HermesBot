"""
Configuration settings for Instagram automation
"""
import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except:
    pass

class Config:
    # Instagram credentials
    INSTAGRAM_USERNAME = os.getenv("INSTAGRAM_USERNAME", "")
    INSTAGRAM_PASSWORD = os.getenv("INSTAGRAM_PASSWORD", "")
    
    # Message settings
    DEFAULT_MESSAGE = """Hey,
Love the cars in your line-up - awesome machines! 

A close friend told me about your rental company. 
I just checked your Instagram and, man, you're losing money without a site that generates you bookings.  

So, I created a live website w/ your cars for you. I can send you the link and, if you like it, we can work together. If no, no problem.

Reply "yes" to this message if you want to see your new luxurious website, tailored just to your rental company."""
    
    # =========================================================
    # ВСЕ ТАЙМИНГИ (можно регулировать в GUI)
    # =========================================================
    
    # 1. Задержка перед открытием браузера (сек)
    PRE_BROWSER_DELAY = 2
    
    # 2. Задержки между сообщениями (сек)
    MIN_DELAY_BETWEEN_MESSAGES = 45
    MAX_DELAY_BETWEEN_MESSAGES = 90
    
    # 3. Задержка после входа в Instagram (сек)
    POST_LOGIN_DELAY = 3
    
    # 4. Задержка после открытия профиля (сек)
    POST_PROFILE_LOAD_DELAY = 2
    
    # 5. Задержка перед набором сообщения (сек)
    PRE_TYPING_DELAY = 1
    
    # 6. Задержка после набора сообщения (сек)
    POST_TYPING_DELAY = 2
    
    # 7. Задержка перед отправкой (сек)
    PRE_SEND_DELAY = 1
    
    # 8. Задержка после отправки (сек)
    POST_SEND_DELAY = 2
    
    # 9. Задержка имитации просмотра профиля (сек)
    PROFILE_VIEW_DELAY_MIN = 2
    PROFILE_VIEW_DELAY_MAX = 5
    
    # 10. Задержка перед поиском кнопки Message (сек)
    PRE_MESSAGE_BUTTON_SEARCH_DELAY = 1
    
    # 11. Задержка после клика на кнопку Message (сек)
    POST_MESSAGE_BUTTON_CLICK_DELAY = 2
    
    # 12. Задержка перед повторной попыткой при ошибке (сек)
    RETRY_DELAY = 10
    
    # 13. Таймаут загрузки страницы (сек)
    PAGE_LOAD_TIMEOUT = 30
    
    # 14. Таймаут ожидания элемента (сек)
    ELEMENT_WAIT_TIMEOUT = 15
    
    # 15. Пауза между сессиями (минут)
    SESSION_BREAK_DURATION = 5
    
    # 16. Сообщений за сессию
    MESSAGES_PER_SESSION = 60
    
    # 17. Дневной лимит сообщений
    DAILY_MESSAGE_LIMIT = 100
    
    # 18. Задержка после входа в Direct (сек)
    POST_DIRECT_ENTER_DELAY = 3
    
    # 19. Задержка при поиске пользователя (сек)
    SEARCH_DELAY = 2
    
    # 20. Пауза между кликами (сек)
    CLICK_DELAY = 0.5
    
    # Максимальное количество попыток для failed аккаунтов
    MAX_RETRIES = 3
    
    # Session settings (для совместимости)
    SESSION_BREAK_MIN = 300000
    SESSION_BREAK_MAX = 600000
    
    # Browser settings
    HEADLESS_MODE = False
    
    # Retry settings
    MAX_DATABASE_RETRIES = 3
    RETRY_COOLDOWN_MINUTES = 10
    
    # Anti-detection settings
    ENABLE_RANDOM_ACTIONS = True
    RANDOM_ACTION_PROBABILITY = 0.3
    
    # Follow settings
    ENABLE_FOLLOW = False
    FOLLOW_ONLY_ON_FIRST_CONTACT = True
    
    # File paths
    CSV_FILE = "instagram_accounts.xlsx"  # ← ИЗМЕНЕНО!
    LOG_FILE = "instagram_automation.log"
    COOKIES_FILE = "instagram_cookies.json"
    
    # Feature flags
    SAVE_COOKIES = True
    USE_SAVED_COOKIES = True
    CHECK_FOR_BLOCKS = True

    @classmethod
    def validate(cls):
        if not cls.INSTAGRAM_USERNAME or not cls.INSTAGRAM_PASSWORD:
            print("Warning: Instagram credentials not set")
            return False
        return True
    
    @classmethod
    def get_message_variations(cls):
        return [cls.DEFAULT_MESSAGE]