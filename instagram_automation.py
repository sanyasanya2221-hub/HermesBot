"""
Instagram automation module for sending messages with full notifications
"""
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import time
import random
from human_behavior import HumanBehavior
import logging
from notifications import NOTIFICATIONS as MSG
from logger import Logger


class InstagramAutomation:
    def __init__(self, driver, config):
        self.driver = driver
        self.config = config
        self.human = HumanBehavior(driver)
        self.logger = logging.getLogger(__name__)
        self.base_url = "https://www.instagram.com"
        self.print_status = None
        
        # Создаём логгер
        self.log = Logger()

    # =========================================================
    # МЕТОДЫ ДЛЯ ЛАЙКОВ
    # =========================================================
    
    def verify_like_status(self):
        """
        Проверяет, лайкнут ли пост (2 способами)
        Способ 1: По aria-label
        Способ 2: По цвету сердечка (КРАСНЫЙ = лайкнут)
        Возвращает: True - лайкнут, False - не лайкнут
        """
        try:
            # =========================================================
            # СПОСОБ 1: Проверка по aria-label
            # =========================================================
            result = self.driver.execute_script("""
                var svgs = document.querySelectorAll('svg');
                for (var svg of svgs) {
                    var ariaLabel = svg.getAttribute('aria-label');
                    if (ariaLabel === 'Unlike' || ariaLabel === 'Не нравится') {
                        return true;
                    }
                    if (ariaLabel === 'Like' || ariaLabel === 'Нравится') {
                        return false;
                    }
                }
                return null;
            """)
            
            if result is True:
                return True
            if result is False:
                return False
            
            # =========================================================
            # СПОСОБ 2: Проверка по цвету сердечка (КРАСНЫЙ = лайкнут)
            # =========================================================
            result = self.driver.execute_script("""
                var svgs = document.querySelectorAll('svg');
                var redColors = ['#ed4956', '#ff3040', 'rgb(237, 73, 86)', 'rgb(255, 48, 64)'];
                
                for (var svg of svgs) {
                    var ariaLabel = svg.getAttribute('aria-label');
                    if (ariaLabel === 'Like' || ariaLabel === 'Нравится' || 
                        ariaLabel === 'Unlike' || ariaLabel === 'Не нравится') {
                        
                        // Проверяем fill у path
                        var paths = svg.querySelectorAll('path');
                        for (var path of paths) {
                            var fill = path.getAttribute('fill');
                            if (redColors.includes(fill)) {
                                return true;
                            }
                        }
                        
                        // Проверяем стиль
                        var style = svg.getAttribute('style') || '';
                        if (style.includes('red') || style.includes('#ed4956') || style.includes('#ff3040')) {
                            return true;
                        }
                    }
                }
                return false;
            """)
            
            return result
            
        except Exception as e:
            self.log.debug(f"Ошибка проверки лайка: {e}")
            return False

    def find_like_button(self):
        """
        Находит КНОПКУ лайка в открытом посте
        Возвращает: элемент кнопки или None
        """
        try:
            # Способ 1: Поиск SVG с aria-label и подъем к кликабельному родителю
            like_element = self.driver.execute_script("""
                var svgs = document.querySelectorAll('svg');
                for (var svg of svgs) {
                    var ariaLabel = svg.getAttribute('aria-label');
                    if (ariaLabel === 'Like' || ariaLabel === 'Нравится') {
                        // Поднимаемся к кликабельному элементу
                        var parent = svg;
                        for (var i = 0; i < 5; i++) {
                            parent = parent.parentElement;
                            if (!parent) break;
                            var role = parent.getAttribute('role');
                            var tag = parent.tagName.toLowerCase();
                            if (role === 'button' || tag === 'button') {
                                return parent;
                            }
                        }
                        return svg.parentElement;
                    }
                }
                return null;
            """)
            
            if like_element:
                return like_element
            
            # Способ 2: Поиск по XPath селекторам
            selectors = [
                "//button[@aria-label='Like']",
                "//button[@aria-label='Нравится']",
                "//div[@role='button']//*[local-name()='svg'][@aria-label='Like']/..",
                "//div[@role='button']//*[local-name()='svg'][@aria-label='Нравится']/..",
                "//button//*[local-name()='svg'][@aria-label='Like']/..",
                "//button//*[local-name()='svg'][@aria-label='Нравится']/..",
                "//span//*[local-name()='svg'][@aria-label='Like']/ancestor::button",
                "//span//*[local-name()='svg'][@aria-label='Нравится']/ancestor::button",
            ]
            
            for selector in selectors:
                try:
                    button = self.driver.find_element(By.XPATH, selector)
                    if button and button.is_displayed():
                        return button
                except:
                    continue
            
            # Способ 3: Поиск по CSS селекторам
            css_selectors = [
                "button[aria-label='Like']",
                "button[aria-label='Нравится']",
                "div[role='button'] svg[aria-label='Like']",
                "div[role='button'] svg[aria-label='Нравится']",
            ]
            
            for selector in css_selectors:
                try:
                    element = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if element and element.is_displayed():
                        return element
                except:
                    continue
            
            return None
            
        except Exception as e:
            self.log.debug(f"Ошибка поиска кнопки лайка: {e}")
            return None
    
    def click_like(self):
        """
        Ставит лайк на открытый пост
        Возвращает: True - лайк поставлен, False - не удалось
        """
        try:
            # =========================================================
            # СПОСОБ 1: Поиск кнопки Like и клик по ней (САМЫЙ НАДЁЖНЫЙ)
            # =========================================================
            self.log.like(f"Способ 1: Поиск кнопки Like...", "click")
            
            # Ищем кнопку Like
            like_button = None
            
            # 1.1 По aria-label
            try:
                like_button = self.driver.find_element(By.CSS_SELECTOR, "button[aria-label='Like'], button[aria-label='Нравится']")
                if like_button and like_button.is_displayed():
                    self.log.like(f"✅ Найдена кнопка Like (aria-label)", "found")
            except:
                pass
            
            # 1.2 По SVG внутри button
            if not like_button:
                try:
                    like_button = self.driver.execute_script("""
                        var buttons = document.querySelectorAll('button, div[role="button"]');
                        for (var btn of buttons) {
                            var svg = btn.querySelector('svg');
                            if (svg) {
                                var ariaLabel = svg.getAttribute('aria-label');
                                if (ariaLabel === 'Like' || ariaLabel === 'Нравится') {
                                    return btn;
                                }
                            }
                        }
                        return null;
                    """)
                    if like_button:
                        self.log.like(f"✅ Найдена кнопка Like (через SVG)", "found")
                except:
                    pass
            
            # 1.3 По тексту
            if not like_button:
                try:
                    like_button = self.driver.execute_script("""
                        var elements = document.querySelectorAll('button, div[role="button"]');
                        for (var el of elements) {
                            var text = el.textContent || '';
                            var aria = el.getAttribute('aria-label') || '';
                            if (text === 'Like' || text === 'Нравится' || 
                                aria === 'Like' || aria === 'Нравится') {
                                return el;
                            }
                        }
                        return null;
                    """)
                    if like_button:
                        self.log.like(f"✅ Найдена кнопка Like (по тексту)", "found")
                except:
                    pass
            
            # Если нашли кнопку - кликаем
            if like_button:
                try:
                    # Прокручиваем к кнопке
                    self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", like_button)
                    time.sleep(0.3)
                    
                    # Кликаем через JavaScript (самый надёжный способ)
                    self.driver.execute_script("arguments[0].click();", like_button)
                    time.sleep(0.5)
                    
                    # Проверяем результат
                    if self.verify_like_status():
                        self.log.like(f"✅ Лайк поставлен (клик по кнопке)", "liked")
                        return True
                except Exception as e:
                    self.log.like(f"⚠️ Ошибка клика по кнопке: {e}", "warning")
            
            # =========================================================
            # СПОСОБ 2: Клик по родителю SVG (через JavaScript)
            # =========================================================
            self.log.like(f"Способ 2: Клик по родителю SVG...", "click")
            
            try:
                result = self.driver.execute_script("""
                    var svgs = document.querySelectorAll('svg');
                    for (var svg of svgs) {
                        var ariaLabel = svg.getAttribute('aria-label');
                        if (ariaLabel === 'Like' || ariaLabel === 'Нравится') {
                            // Находим кликабельного родителя
                            var parent = svg;
                            for (var i = 0; i < 5; i++) {
                                parent = parent.parentElement;
                                if (!parent) break;
                                var role = parent.getAttribute('role');
                                var tag = parent.tagName.toLowerCase();
                                if (role === 'button' || tag === 'button') {
                                    parent.click();
                                    return true;
                                }
                            }
                            // Если не нашли кнопку, кликаем по родителю
                            if (svg.parentElement) {
                                svg.parentElement.click();
                                return true;
                            }
                        }
                    }
                    return false;
                """)
                
                if result:
                    time.sleep(0.5)
                    if self.verify_like_status():
                        self.log.like(f"✅ Лайк поставлен (клик по родителю)", "liked")
                        return True
            except Exception as e:
                self.log.like(f"⚠️ Ошибка клика по родителю: {e}", "warning")
            
            # =========================================================
            # СПОСОБ 3: Клик по координатам
            # =========================================================
            self.log.like(f"Способ 3: Клик по координатам...", "click")
            
            try:
                from selenium.webdriver.common.action_chains import ActionChains
                
                # Находим позицию SVG
                pos = self.driver.execute_script("""
                    var svgs = document.querySelectorAll('svg');
                    for (var svg of svgs) {
                        var ariaLabel = svg.getAttribute('aria-label');
                        if (ariaLabel === 'Like' || ariaLabel === 'Нравится') {
                            var rect = svg.getBoundingClientRect();
                            return {x: rect.left + rect.width/2, y: rect.top + rect.height/2};
                        }
                    }
                    return null;
                """)
                
                if pos:
                    actions = ActionChains(self.driver)
                    actions.move_by_offset(pos['x'], pos['y']).click().perform()
                    actions.move_by_offset(-pos['x'], -pos['y']).perform()
                    time.sleep(0.5)
                    
                    if self.verify_like_status():
                        self.log.like(f"✅ Лайк поставлен (по координатам)", "liked")
                        return True
            except Exception as e:
                self.log.like(f"⚠️ Ошибка клика по координатам: {e}", "warning")
            
            # =========================================================
            # СПОСОБ 4: Через ActionChains по SVG
            # =========================================================
            self.log.like(f"Способ 4: ActionChains по SVG...", "click")
            
            try:
                from selenium.webdriver.common.action_chains import ActionChains
                
                svg_element = self.driver.execute_script("""
                    var svgs = document.querySelectorAll('svg');
                    for (var svg of svgs) {
                        var ariaLabel = svg.getAttribute('aria-label');
                        if (ariaLabel === 'Like' || ariaLabel === 'Нравится') {
                            return svg;
                        }
                    }
                    return null;
                """)
                
                if svg_element:
                    actions = ActionChains(self.driver)
                    actions.move_to_element(svg_element).click().perform()
                    time.sleep(0.5)
                    
                    if self.verify_like_status():
                        self.log.like(f"✅ Лайк поставлен (ActionChains)", "liked")
                        return True
            except Exception as e:
                self.log.like(f"⚠️ Ошибка ActionChains: {e}", "warning")
            
            return False
            
        except Exception as e:
            self.log.like(f"❌ Ошибка при клике лайка: {e}", "error")
            return False
    
    def should_like_posts(self):
        """
        Определяет, нужно ли лайкать посты на этом аккаунте
        Возвращает количество постов для лайка (0, 1, 2)
        """
        
        
        # Вероятность лайка: 50% (каждый 2-й аккаунт)
        like_probability = 0.75
        roll = random.random()
        
        if roll < like_probability:
            count = random.randint(1, 2)
            self.log.like(f"РЕШЕНИЕ: ЛАЙКАТЬ {count} поста (выпало {int(roll*100)}%)", "decision")
            return count
        else:
            self.log.like(f"РЕШЕНИЕ: НЕ ЛАЙКАТЬ (выпало {int(roll*100)}%)", "decision")
            return 0

    def like_posts_on_profile(self, count=2):
        """
        Лайкает указанное количество последних постов на профиле
        С полной проверкой результата
        """
        if count <= 0:
            return 0
        
        try:
            self.log.like(f"🔍 Поиск постов на профиле...", "search")
            
            # Находим посты на странице
            posts = self.driver.find_elements(By.XPATH, "//a[contains(@href, '/p/')]")
            
            if not posts:
                self.log.like(f"❌ Посты не найдены на профиле", "not_found")
                return 0
            
            # Фильтруем посты - убираем дубликаты и ссылки на reels
            unique_posts = []
            seen_urls = set()
            for post in posts:
                url = post.get_attribute('href')
                if url and '/p/' in url and url not in seen_urls:
                    seen_urls.add(url)
                    unique_posts.append(post)
            
            # Берём первые N постов
            posts_to_like = unique_posts[:min(count, len(unique_posts))]
            self.log.like(f"📊 Найдено {len(unique_posts)} постов, беру {len(posts_to_like)}", "stats")
            
            liked = 0
            original_window = self.driver.current_window_handle
            
            for i, post_element in enumerate(posts_to_like):
                try:
                    post_url = post_element.get_attribute('href')
                    self.log.like_post(i+1, f"📸 Открываю пост", "open")
                    
                    # =========================================================
                    # ОТКРЫВАЕМ ПОСТ
                    # =========================================================
                    self.driver.execute_script("window.open(arguments[0], '_blank');", post_url)
                    time.sleep(1.5)
                    
                    # Переключаемся на новую вкладку
                    new_window = [w for w in self.driver.window_handles if w != original_window][0]
                    self.driver.switch_to.window(new_window)
                    
                    # Ждём загрузки поста
                    time.sleep(random.uniform(1.5, 3))
                    
                    # =========================================================
                    # ПРОВЕРЯЕМ: уже лайкнут?
                    # =========================================================
                    already_liked = self.verify_like_status()
                    
                    if already_liked:
                        self.log.like_post(i+1, f"⏭️ Уже лайкнут, пропускаем", "already")
                        self.driver.close()
                        self.driver.switch_to.window(original_window)
                        time.sleep(0.5)
                        continue
                    
                    # =========================================================
                    # СТАВИМ ЛАЙК (всеми способами)
                    # =========================================================
                    self.log.like_post(i+1, f"❤️ Ставлю лайк...", "click")
                    
                    # Пробуем все способы
                    like_success = self.click_like()
                    
                    # =========================================================
                    # ПРОВЕРЯЕМ РЕЗУЛЬТАТ
                    # =========================================================
                    if like_success:
                        # Дополнительная проверка
                        time.sleep(0.5)
                        if self.verify_like_status():
                            liked += 1
                            self.log.like_post(i+1, f"✅ ЛАЙК ПОДТВЕРЖДЁН! ❤️", "liked")
                        else:
                            self.log.like_post(i+1, f"⚠️ Лайк не подтверждён, но попытка была", "warning")
                    else:
                        self.log.like_post(i+1, f"❌ ЛАЙК НЕ СТАВИТСЯ!", "error")
                    
                    # =========================================================
                    # ЗАКРЫВАЕМ ВКЛАДКУ
                    # =========================================================
                    self.driver.close()
                    self.driver.switch_to.window(original_window)
                    time.sleep(random.uniform(0.5, 1.5))
                    
                except Exception as e:
                    self.log.like_post(i+1, f"❌ Ошибка: {e}", "error")
                    try:
                        if len(self.driver.window_handles) > 1:
                            self.driver.close()
                            self.driver.switch_to.window(original_window)
                    except:
                        pass
                    continue
            
            # Прокрутка наверх
            self.driver.execute_script("window.scrollTo(0, 0);")
            time.sleep(1)
            
            self.log.like(f"📊 ИТОГ: Лайкнуто {liked}/{len(posts_to_like)} постов (подтверждено)", "stats")
            return liked
            
        except Exception as e:
            self.log.like(f"❌ Ошибка при лайке постов: {e}", "error")
            try:
                self.driver.execute_script("window.scrollTo(0, 0);")
            except:
                pass
            return 0

    def is_post_liked(self, like_button):
        """
        Проверяет, лайкнут ли пост (старый метод для совместимости)
        """
        return self.verify_like_status()

    # =========================================================
    # МЕТОДЫ ДЛЯ ПОДПИСОК
    # =========================================================

    def should_follow_profile(self):
        """
        Определяет, нужно ли подписаться на аккаунт
        Вероятность: ~33% (каждый 3-й аккаунт)
        """
        
        
        follow_probability = 0.33
        roll = random.random()
        
        if roll < follow_probability:
            self.log.follow(f"РЕШЕНИЕ: ПОДПИСАТЬСЯ (выпало {int(roll*100)}%)", "decision")
            return True
        else:
            self.log.follow(f"РЕШЕНИЕ: НЕ ПОДПИСЫВАТЬСЯ (выпало {int(roll*100)}%)", "decision")
            return False

    def follow_profile(self):
        """
        Подписывается на профиль
        """
        try:
            if not self.config.ENABLE_FOLLOW:
                self.log.follow(f"Следование отключено в настройках", "disabled")
                if self.print_status:
                    self.print_status(f"⏭️ Следование отключено в настройках", "info")
                return False

            time.sleep(2)
            self.log.follow(f"Ищу кнопку Follow...", "search")
            if self.print_status:
                self.print_status(f"🔍 Ищу кнопку Follow...", "info")

            follow_button = self.driver.execute_script("""
                var elements = document.querySelectorAll('*');
                for (var elem of elements) {
                    var text = elem.textContent.trim();
                    if (text === 'Follow' && elem.offsetWidth > 0 && elem.offsetHeight > 0) {
                        var tagName = elem.tagName.toLowerCase();
                        var role = elem.getAttribute('role');
                        if (tagName === 'button' || tagName === 'div' || role === 'button') {
                            if (!elem.textContent.includes('Following') && !elem.textContent.includes('Back')) {
                                var rect = elem.getBoundingClientRect();
                                if (rect.top > 100) {
                                    return elem;
                                }
                            }
                        }
                    }
                }
                return null;
            """)

            if not follow_button:
                self.log.follow(f"Кнопка Follow не найдена - возможно уже подписан", "not_found")
                if self.print_status:
                    self.print_status(f"ℹ️ Кнопка Follow не найдена - возможно уже подписан", "info")
                return False

            self.log.follow(f"Кнопка Follow найдена!", "found")
            if self.print_status:
                self.print_status(f"✅ Кнопка Follow найдена!", "success")
            
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", follow_button)
            time.sleep(0.5)

            is_enabled = self.driver.execute_script("return !arguments[0].disabled && arguments[0].offsetParent !== null;", follow_button)
            if not is_enabled:
                self.log.follow(f"Кнопка Follow найдена но неактивна", "warning")
                if self.print_status:
                    self.print_status(f"⚠️ Кнопка Follow найдена но неактивна", "warning")
                return False

            self.log.follow(f"Нажимаю кнопку Follow...", "click")
            if self.print_status:
                self.print_status(f"👆 Нажимаю кнопку Follow...", "info")
                
            try:
                from selenium.webdriver.common.action_chains import ActionChains
                actions = ActionChains(self.driver)
                actions.move_to_element(follow_button).click().perform()
                self.log.follow(f"Нажата кнопка Follow (ActionChains)", "click")
            except Exception as e:
                self.log.follow(f"ActionChains не сработал: {e}", "warning")
                self.driver.execute_script("""
                    var elem = arguments[0];
                    elem.click();
                    var clickEvent = new MouseEvent('click', {
                        view: window,
                        bubbles: true,
                        cancelable: true,
                        buttons: 1
                    });
                    elem.dispatchEvent(clickEvent);
                """, follow_button)
                self.log.follow(f"Нажата кнопка Follow (JavaScript)", "click")

            self.log.follow(f"ПОДПИСАЛСЯ НА @username! ✅", "followed")
            if self.print_status:
                self.print_status(f"✅ ПОДПИСАЛСЯ НА @username!", "success")
            
            self.human.random_delay(2, 3)
            
            # Прокрутка наверх после подписки
            self.log.follow(f"Прокрутка наверх после подписки...", "scroll")
            self.driver.execute_script("window.scrollTo(0, 0);")
            time.sleep(1)

            if self.check_rate_limit_popup():
                self.log.follow(f"Достигнут лимит подписок Instagram", "limit")
                if self.print_status:
                    self.print_status(f"⚠️ Достигнут лимит подписок Instagram", "warning")
                self.config.ENABLE_FOLLOW = False
                return False

            return True

        except Exception as e:
            self.log.follow(f"Ошибка при подписке: {e}", "error")
            if self.print_status:
                self.print_status(f"⚠️ Ошибка при подписке: {e}", "warning")
            self.check_rate_limit_popup()
            return False

    # =========================================================
    # МЕТОДЫ ДЛЯ ПРОВЕРКИ ЧАТА
    # =========================================================

    def check_existing_chat(self, username):
        """
        Проверяет, существует ли уже диалог с пользователем
        Использует проверку в окне сообщений (самый надёжный способ)
        Возвращает: True - чат есть, False - чата нет
        """
        try:
            self.log.chat(f"🔍 Проверка диалога с @{username}...", "check")
            
            # =========================================================
            # ШАГ 1: Открываем профиль
            # =========================================================
            profile_url = f"https://www.instagram.com/{username}/"
            self.driver.get(profile_url)
            time.sleep(3)
            
            # Проверяем, существует ли профиль
            page_source = self.driver.page_source
            if "Page Not Found" in page_source or "Страница не найдена" in page_source:
                self.log.chat(f"❌ Профиль @{username} не существует", "not_found")
                return False
            
            # Проверяем, приватный ли профиль
            if "This Account is Private" in page_source or "Этот аккаунт приватный" in page_source:
                self.log.chat(f"🔒 Профиль @{username} приватный", "private")
                return False
            
            # =========================================================
            # ШАГ 2: Ищем и нажимаем кнопку Message
            # =========================================================
            self.log.chat(f"🔍 Ищу кнопку Message на профиле @{username}...", "search")
            
            message_button = None
            
            # Все способы поиска кнопки Message
            selectors = [
                "//div[text()='Message']",
                "//span[text()='Message']",
                "//button[text()='Message']",
                "//div[contains(text(), 'Message')]",
                "//span[contains(text(), 'Message')]",
                "//button[contains(text(), 'Message')]",
                "div[aria-label='Message']",
                "button[aria-label='Message']",
                "[aria-label='Message']",
                "//div[contains(@class, 'x1i10hfl')][text()='Message']",
                "//span[contains(@class, 'x1lliihq')][text()='Message']",
            ]
            
            for selector in selectors:
                try:
                    if selector.startswith('//'):
                        message_button = self.driver.find_element(By.XPATH, selector)
                    else:
                        message_button = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if message_button and message_button.is_displayed():
                        self.log.chat(f"✅ Кнопка Message найдена", "found")
                        break
                    else:
                        message_button = None
                except:
                    continue
            
            # Если не нашли - пробуем через JavaScript
            if not message_button:
                self.log.chat(f"🔍 Поиск через JavaScript...", "search")
                message_button = self.driver.execute_script("""
                    var elements = document.querySelectorAll('div, button, span, a');
                    for (var i = 0; i < elements.length; i++) {
                        var el = elements[i];
                        var text = el.textContent || '';
                        var aria = el.getAttribute('aria-label') || '';
                        if ((text === 'Message' || aria === 'Message') && 
                            el.offsetWidth > 0 && el.offsetHeight > 0) {
                            return el;
                        }
                    }
                    return null;
                """)
                if message_button:
                    self.log.chat(f"✅ Кнопка найдена через JavaScript", "found")
            
            if not message_button:
                self.log.chat(f"❌ Кнопка Message не найдена на профиле", "not_found")
                return False
            
            # =========================================================
            # ШАГ 3: Кликаем на кнопку Message
            # =========================================================
            self.log.chat(f"👆 Нажимаю кнопку Message...", "click")
            
            try:
                self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", message_button)
                time.sleep(1)
                message_button.click()
                time.sleep(2)  # Ждём открытия окна
            except Exception as e:
                self.log.chat(f"❌ Ошибка клика: {e}", "error")
                return False
            
            # =========================================================
            # ШАГ 4: Проверяем окно сообщений (4 способа)
            # =========================================================
            self.log.chat(f"🔍 Проверка окна сообщений...", "check")
            time.sleep(1)
            
            # СПОСОБ 1: Проверка кнопки Send (активна/неактивна)
            send_check = self.driver.execute_script("""
                var buttons = document.querySelectorAll('button, div[role="button"]');
                for (var btn of buttons) {
                    var text = btn.textContent || '';
                    var aria = btn.getAttribute('aria-label') || '';
                    
                    if (text === 'Send' || aria === 'Send' || 
                        text === 'Отправить' || aria === 'Отправить') {
                        
                        // Проверяем, активна ли кнопка
                        var disabled = btn.disabled || 
                                    btn.getAttribute('aria-disabled') === 'true' ||
                                    btn.getAttribute('disabled') !== null;
                        
                        // Проверяем цвет
                        var color = btn.style.color || '';
                        var bgColor = btn.style.backgroundColor || '';
                        var isBlue = color.includes('rgb(0, 149, 246)') || 
                                    color.includes('#0095f6') ||
                                    bgColor.includes('rgb(0, 149, 246)') ||
                                    bgColor.includes('#0095f6');
                        
                        return {
                            disabled: disabled,
                            isBlue: isBlue,
                            found: true
                        };
                    }
                }
                return {found: false};
            """)
            
            # СПОСОБ 2: Проверка наличия сообщений
            has_messages = self.driver.execute_script("""
                var messages = document.querySelectorAll('div[class*="x1n2onr6"] > div > div > div > div');
                for (var msg of messages) {
                    var text = msg.textContent || '';
                    if (text.length > 0 && text !== 'Send' && text !== 'Отправить') {
                        return true;
                    }
                }
                return false;
            """)
            
            # СПОСОБ 3: Проверка имени в заголовке
            has_name = self.driver.execute_script("""
                var headers = document.querySelectorAll('div[class*="x1n2onr6"] span, header span, div[role="heading"] span');
                for (var h of headers) {
                    var text = h.textContent || '';
                    if (text.length > 0 && text.length < 50) {
                        return true;
                    }
                }
                return false;
            """)
            
            # СПОСОБ 4: Проверка поля ввода
            input_active = self.driver.execute_script("""
                var inputs = document.querySelectorAll('textarea, div[contenteditable="true"], div[role="textbox"]');
                for (var input of inputs) {
                    if (input.offsetWidth > 0 && input.offsetHeight > 0) {
                        var disabled = input.disabled || 
                                    input.getAttribute('aria-disabled') === 'true' ||
                                    input.getAttribute('contenteditable') === 'false';
                        return !disabled;
                    }
                }
                return false;
            """)
            
            # =========================================================
            # ШАГ 5: Принимаем решение
            # =========================================================
            
            # Если кнопка Send активна (не disabled) - это главный признак!
            if send_check.get('found') and not send_check.get('disabled'):
                self.log.chat(f"✅ Кнопка Send активна - чат существует!", "exists")
                # Закрываем окно
                self._close_message_window()
                return True
            
            # Если есть сообщения - чат точно есть
            if has_messages:
                self.log.chat(f"✅ Найдены сообщения - чат существует!", "exists")
                self._close_message_window()
                return True
            
            # Если есть имя в заголовке - чат открыт
            if has_name:
                self.log.chat(f"✅ Имя найдено в заголовке - чат существует!", "exists")
                self._close_message_window()
                return True
            
            # Если поле ввода активно - значит чат есть
            if input_active:
                self.log.chat(f"✅ Поле ввода активно - чат существует!", "exists")
                self._close_message_window()
                return True
            
            # =========================================================
            # ШАГ 6: Если ничего не нашли - чата нет
            # =========================================================
            self.log.chat(f"❌ Чат не обнаружен - новый диалог", "new")
            
            # Закрываем пустое окно
            self._close_message_window()
            
            return False
            
        except Exception as e:
            self.log.chat(f"⚠️ Ошибка проверки диалога: {e}", "warning")
            # Пытаемся закрыть окно если оно открыто
            try:
                self._close_message_window()
            except:
                pass
            return False

    def _close_message_window(self):
        """
        Закрывает окно сообщений (вспомогательный метод)
        """
        try:
            # Ищем кнопку закрытия
            close_btn = self.driver.find_element(By.XPATH, "//div[@aria-label='Close']")
            if close_btn and close_btn.is_displayed():
                close_btn.click()
                time.sleep(0.5)
                self.log.chat(f"📪 Окно сообщений закрыто", "info")
        except:
            # Пробуем через ESC
            try:
                from selenium.webdriver.common.keys import Keys
                self.driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
                time.sleep(0.5)
            except:
                pass

    def open_chat_via_profile(self, username):
        """
        Открывает чат с пользователем через его профиль
        БЕЗ проверки на существование диалога
        """
        try:
            self.log.chat(f"📂 Открываю профиль @{username}...", "open")
            if self.print_status:
                self.print_status(f"🔍 Открываю профиль @{username}...", "info")
            
            profile_url = f"https://www.instagram.com/{username}/"
            self.driver.get(profile_url)
            self.log.loading(f"⏳ Загрузка профиля @{username}...", "loading")
            time.sleep(4)
            
            # Проверяем, существует ли профиль
            page_source = self.driver.page_source
            if "Page Not Found" in page_source or "Страница не найдена" in page_source:
                self.log.chat(f"❌ Профиль @{username} не существует", "not_found")
                return False
            
            # Проверяем, приватный ли профиль
            if "This Account is Private" in page_source or "Этот аккаунт приватный" in page_source:
                self.log.chat(f"🔒 Профиль @{username} приватный", "private")
                return False
            
            wait = WebDriverWait(self.driver, 20)
            wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
            self.log.loading(f"✅ Профиль @{username} загружен", "done")
            time.sleep(2)
            
            # Прокрутка наверх
            self.log.chat(f"📜 Прокрутка наверх страницы @{username}...", "scroll")
            self.driver.execute_script("window.scrollTo(0, 0);")
            time.sleep(1)
            self.driver.execute_script("window.scrollTo(0, 0);")
            time.sleep(1)
            
            # =========================================================
            # ПОИСК КНОПКИ MESSAGE
            # =========================================================
            self.log.chat(f"🔍 Ищу кнопку Message на профиле @{username}...", "search")
            if self.print_status:
                self.print_status(f"🔍 Ищу кнопку Message на профиле @{username}...", "info")
            
            message_button = None
            
            # Способ 1: По тексту "Message"
            self.log.chat(f"🔍 Способ 1: Поиск по тексту 'Message'...", "search")
            selectors_text = [
                "//div[text()='Message']",
                "//span[text()='Message']",
                "//button[text()='Message']",
                "//div[contains(text(), 'Message')]",
                "//span[contains(text(), 'Message')]",
                "//button[contains(text(), 'Message')]",
                "//div[contains(@class, 'x1i10hfl')][text()='Message']",
            ]
            
            for selector in selectors_text:
                try:
                    message_button = self.driver.find_element(By.XPATH, selector)
                    if message_button and message_button.is_displayed():
                        self.log.chat(f"✅ Кнопка найдена по тексту: {selector}", "found")
                        break
                    else:
                        message_button = None
                except:
                    continue
            
            # Способ 2: По aria-label
            if not message_button:
                self.log.chat(f"🔍 Способ 2: Поиск по aria-label...", "search")
                selectors_aria = [
                    "div[aria-label='Message']",
                    "button[aria-label='Message']",
                    "span[aria-label='Message']",
                    "[aria-label='Message']",
                ]
                for selector in selectors_aria:
                    try:
                        message_button = self.driver.find_element(By.CSS_SELECTOR, selector)
                        if message_button and message_button.is_displayed():
                            self.log.chat(f"✅ Кнопка найдена по aria-label: {selector}", "found")
                            break
                        else:
                            message_button = None
                    except:
                        continue
            
            # Способ 3: По атрибуту role='button'
            if not message_button:
                self.log.chat(f"🔍 Способ 3: Поиск по role='button'...", "search")
                try:
                    buttons = self.driver.find_elements(By.CSS_SELECTOR, "div[role='button'], button")
                    for btn in buttons:
                        if btn.text == "Message" or btn.get_attribute("aria-label") == "Message":
                            message_button = btn
                            self.log.chat(f"✅ Кнопка найдена по role='button'", "found")
                            break
                except:
                    pass
            
            # Способ 4: По классам Instagram
            if not message_button:
                self.log.chat(f"🔍 Способ 4: Поиск по классам Instagram...", "search")
                try:
                    potential_buttons = self.driver.find_elements(By.CSS_SELECTOR, 
                        "div[class*='x1i10hfl'], button[class*='x1i10hfl'], div[class*='_acas'], button[class*='_acas']")
                    for btn in potential_buttons:
                        if btn.text == "Message" or btn.get_attribute("aria-label") == "Message":
                            message_button = btn
                            self.log.chat(f"✅ Кнопка найдена по классам Instagram", "found")
                            break
                except:
                    pass
            
            # Способ 5: JavaScript поиск
            if not message_button:
                self.log.chat(f"🔍 Способ 5: Поиск через JavaScript...", "search")
                try:
                    message_button = self.driver.execute_script("""
                        var elements = document.querySelectorAll('div, button, span, a');
                        for (var i = 0; i < elements.length; i++) {
                            var el = elements[i];
                            var text = el.textContent || '';
                            var aria = el.getAttribute('aria-label') || '';
                            if ((text === 'Message' || aria === 'Message') && 
                                el.offsetWidth > 0 && el.offsetHeight > 0) {
                                return el;
                            }
                        }
                        return null;
                    """)
                    if message_button:
                        self.log.chat(f"✅ Кнопка найдена через JavaScript", "found")
                except:
                    pass
            
            if not message_button:
                self.log.chat(f"❌ Кнопка Message не найдена на профиле @{username}", "not_found")
                self.log.tip(f"Проверьте: профиль публичный? Аккаунт существует?")
                if self.print_status:
                    self.print_status(f"⚠️ Кнопка Message не найдена, пропускаем @{username}", "warning")
                return False
            
            # =========================================================
            # КЛИКАЕМ ПО КНОПКЕ MESSAGE
            # =========================================================
            self.log.chat(f"👆 Нажимаю кнопку Message...", "click")
            
            try:
                # Прокручиваем к кнопке
                self.driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'smooth'});", message_button)
                time.sleep(1)
                
                # Проверяем видимость
                is_visible = self.driver.execute_script("""
                    var rect = arguments[0].getBoundingClientRect();
                    return rect.top >= 0 && rect.bottom <= window.innerHeight;
                """, message_button)
                
                if not is_visible:
                    self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", message_button)
                    time.sleep(1)
                
                # Кликаем
                try:
                    message_button.click()
                    self.log.chat(f"✅ Клик по кнопке Message (обычный)", "click")
                except:
                    try:
                        self.driver.execute_script("arguments[0].click();", message_button)
                        self.log.chat(f"✅ Клик по кнопке Message (JavaScript)", "click")
                    except Exception as e:
                        self.log.chat(f"❌ Не удалось кликнуть по кнопке: {e}", "error")
                        return False
                
                time.sleep(2)
                
                self.log.chat(f"✅ Чат с @{username} открыт ✅", "ready")
                if self.print_status:
                    self.print_status(f"✅ Чат с @{username} открыт", "success")
                return True
                
            except Exception as e:
                self.log.chat(f"❌ Ошибка при клике: {e}", "error")
                return False
            
        except Exception as e:
            self.log.chat(f"❌ Ошибка открытия чата с @{username}: {e}", "error")
            if self.print_status:
                self.print_status(f"❌ Ошибка открытия чата с @{username}: {e}", "error")
            return False
        # =========================================================
    # МЕТОДЫ ДЛЯ ОТПРАВКИ СООБЩЕНИЙ
    # =========================================================

    def send_message(self, message_text):
        """
        Отправляет сообщение
        """
        try:
            wait = WebDriverWait(self.driver, 15)

            self.human.random_delay(2, 4)
            self.log.message(f"🔍 Ищу поле ввода...", "search")
            if self.print_status:
                self.print_status(f"🔍 Ищу поле ввода...", "info")

            input_selectors = [
                "//textarea[@placeholder='Message...']",
                "//textarea[contains(@placeholder, 'Message')]",
                "//div[@role='textbox']",
                "//div[@contenteditable='true']"
            ]

            message_input = None
            for selector in input_selectors:
                try:
                    message_input = wait.until(
                        EC.presence_of_element_located((By.XPATH, selector))
                    )
                    if message_input:
                        self.log.message(f"✅ Поле ввода найдено: {selector}", "found")
                        if self.print_status:
                            self.print_status(f"✅ Поле ввода найдено", "success")
                        break
                except:
                    continue

            if not message_input:
                self.log.message(f"❌ Поле ввода не найдено", "not_found")
                if self.print_status:
                    self.print_status(f"⚠️ Поле ввода не найдено", "warning")
                return False

            self.log.message(f"👆 Клик в поле ввода...", "click")
            if self.print_status:
                self.print_status(f"👆 Клик в поле ввода...", "info")
                
            try:
                self.human.human_click(message_input)
            except:
                message_input.click()
            self.human.random_delay(0.5, 1)

            self.log.message(f"⌨️ Набор текста... ({len(message_text)} символов)", "typing")
            if self.print_status:
                self.print_status(f"⌨️ Набор текста... ({len(message_text)} символов)", "info")
                
            self.human.human_type(message_input, message_text)
            self.log.message(f"✅ Текст набран", "typing")
            if self.print_status:
                self.print_status(f"✅ Текст набран", "success")

            self.human.random_delay(1, 3)

            self.log.message(f"🔍 Ищу кнопку Send...", "search")
            if self.print_status:
                self.print_status(f"🔍 Ищу кнопку Send...", "info")
                
            send_selectors = [
                "//button[contains(text(), 'Send')]",
                "//button[@type='button'][contains(., 'Send')]",
                "//div[contains(@aria-label, 'Send')]",
                "//button[contains(@aria-label, 'Send')]"
            ]

            send_button = None
            for selector in send_selectors:
                try:
                    send_button = self.driver.find_element(By.XPATH, selector)
                    if send_button:
                        self.log.message(f"✅ Кнопка Send найдена: {selector}", "found")
                        if self.print_status:
                            self.print_status(f"✅ Кнопка Send найдена", "success")
                        break
                except:
                    continue

            if send_button:
                self.log.message(f"📤 Нажимаю кнопку Send...", "send")
                if self.print_status:
                    self.print_status(f"👆 Нажимаю кнопку Send...", "info")
                    
                try:
                    self.human.human_click(send_button)
                except Exception as e:
                    self.log.message(f"⚠️ Обычный клик не сработал: {e}", "warning")
                    self.driver.execute_script("arguments[0].click();", send_button)
            else:
                self.log.message(f"⚠️ Кнопка Send не найдена, использую Enter", "warning")
                if self.print_status:
                    self.print_status(f"ℹ️ Кнопка Send не найдена, использую Enter", "info")
                from selenium.webdriver.common.keys import Keys
                message_input.send_keys(Keys.RETURN)

            self.log.message(f"✅ СООБЩЕНИЕ ОТПРАВЛЕНО! ✅", "sent")
            if self.print_status:
                self.print_status(f"✅ Сообщение отправлено!", "success")

            time.sleep(2)
            if self.check_rate_limit_popup():
                self.log.message(f"⚠️ Обнаружен лимит после отправки", "limit")
                if self.print_status:
                    self.print_status(f"⚠️ Обнаружен лимит после отправки", "warning")

            return True

        except Exception as e:
            self.log.message(f"❌ Ошибка отправки сообщения: {e}", "error")
            if self.print_status:
                self.print_status(f"❌ Ошибка отправки сообщения: {e}", "error")
            self.check_rate_limit_popup()
            return False

    # =========================================================
    # ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ
    # =========================================================

    def check_rate_limit_popup(self):
        """
        Проверяет наличие попапа о лимите
        """
        try:
            popup_texts = [
                "Try again later",
                "Try Again Later",
                "We limit how often you can do certain things",
                "too many requests"
            ]

            for text in popup_texts:
                elements = self.driver.find_elements(By.XPATH, f"//*[contains(text(), '{text}')]")
                if elements:
                    self.log.security(f"⚠️ Обнаружен лимит Instagram!", "block")
                    if self.print_status:
                        self.print_status(f"⚠️ Обнаружен лимит Instagram!", "warning")

                    try:
                        ok_button = self.driver.find_element(By.XPATH, "//button[contains(text(), 'OK') or contains(text(), 'Ok')]")
                        ok_button.click()
                        self.log.security(f"✅ Попап с лимитом закрыт", "ok")
                        if self.print_status:
                            self.print_status(f"✅ Попап с лимитом закрыт", "success")
                        time.sleep(2)
                    except:
                        pass

                    return True

            return False

        except Exception as e:
            return False

    def login(self, username, password):
        """Выполняет вход в Instagram"""
        try:
            self.log.system(f"🔐 Вход в Instagram как @{username}...", "start")
            self.driver.get(self.base_url)
            self.human.random_delay(3, 5)

            try:
                if self.is_logged_in(wait_time=3):
                    self.log.system(f"✅ Уже авторизован как @{username}", "ok")
                    return True
            except:
                pass

            wait = WebDriverWait(self.driver, 20)

            self.log.chat(f"🔍 Поиск формы входа...", "search")
            username_input = wait.until(
                EC.presence_of_element_located((By.NAME, "username"))
            )
            self.log.chat(f"✅ Поле username найдено", "found")

            username_input.clear()
            self.human.random_delay(0.3, 0.5)

            self.log.chat(f"⌨️ Ввод username: {username}", "typing")
            self.human.human_type(username_input, username)
            self.human.random_delay(1, 2)

            self.log.chat(f"🔍 Поиск поля password...", "search")
            password_input = wait.until(
                EC.presence_of_element_located((By.NAME, "password"))
            )
            self.log.chat(f"✅ Поле password найдено", "found")

            password_input.clear()
            self.human.random_delay(0.3, 0.5)

            self.log.chat(f"⌨️ Ввод пароля...", "typing")
            self.human.human_type(password_input, password)
            self.human.random_delay(1, 2)

            self.log.chat(f"🔍 Поиск кнопки входа...", "search")
            login_button = None

            button_selectors = [
                "//button[@type='submit']",
                "//button[contains(text(), 'Log in') or contains(text(), 'Log In')]",
                "//div[@role='button' and contains(text(), 'Log in')]",
                "//button[contains(@class, 'sqdOP')]"
            ]

            for selector in button_selectors:
                try:
                    login_button = wait.until(
                        EC.element_to_be_clickable((By.XPATH, selector))
                    )
                    if login_button:
                        self.log.chat(f"✅ Кнопка входа найдена: {selector}", "found")
                        break
                except:
                    continue

            if not login_button:
                self.log.chat(f"❌ Кнопка входа не найдена", "not_found")
                return False

            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", login_button)
            self.human.random_delay(0.5, 1)

            self.log.chat(f"👆 Нажатие кнопки входа...", "click")
            try:
                self.human.human_click(login_button)
            except Exception as e:
                self.log.chat(f"⚠️ Обычный клик не сработал: {e}", "warning")
                self.driver.execute_script("arguments[0].click();", login_button)
                self.human.random_delay(0.3, 0.6)

            self.log.loading(f"⏳ Ожидание завершения входа...", "loading")
            self.human.random_delay(8, 12)

            # Проверка на challenge
            try:
                if "challenge" in self.driver.current_url or "checkpoint" in self.driver.current_url:
                    self.log.security(f"⚠️ Обнаружена проверка безопасности Instagram!", "captcha")
                    self.log.security(f"⏸ Пожалуйста, пройдите проверку в браузере вручную", "captcha")
                    if self.print_status:
                        self.print_status(f"⚠️ Обнаружена проверка безопасности!", "warning")
                        self.print_status(f"⏸ Пожалуйста, пройдите проверку в браузере вручную", "warning")
                    time.sleep(60)
            except:
                pass

            # Закрываем всплывающие окна
            self.log.chat(f"🔍 Проверка всплывающих окон...", "check")
            try:
                wait_short = WebDriverWait(self.driver, 5)
                not_now_button = wait_short.until(
                    EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Not Now') or contains(text(), 'Not now')]"))
                )
                self.log.chat(f"✅ Найдено окно 'Save Login Info', закрываю...", "exists")
                not_now_button.click()
                self.human.random_delay(2, 3)
            except:
                pass

            try:
                wait_short = WebDriverWait(self.driver, 5)
                not_now_button = wait_short.until(
                    EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Not Now') or contains(text(), 'Not now')]"))
                )
                self.log.chat(f"✅ Найдено окно 'Notifications', закрываю...", "exists")
                not_now_button.click()
                self.human.random_delay(2, 3)
            except:
                pass

            self.log.chat(f"🔍 Проверка статуса входа...", "check")
            if self.is_logged_in(wait_time=20):
                self.log.system(f"✅ Вход выполнен успешно! ✅", "ok")
                if self.print_status:
                    self.print_status(f"✅ Вход выполнен успешно!", "success")
                return True
            else:
                self.log.system(f"❌ Не удалось подтвердить вход", "error")
                return False

        except Exception as e:
            self.log.system(f"❌ Ошибка входа: {e}", "error")
            return False

    def is_logged_in(self, wait_time=15):
        """Проверяет, выполнен ли вход"""
        try:
            current_url = self.driver.current_url
            if '/accounts/login' in current_url or current_url == 'https://www.instagram.com/':
                try:
                    login_form = self.driver.find_element(By.NAME, "username")
                    if login_form:
                        return False
                except:
                    pass

            wait = WebDriverWait(self.driver, wait_time)

            login_indicators = [
                (By.XPATH, "//svg[@aria-label='Home']"),
                (By.XPATH, "//a[@href='/'][@aria-label='Home']"),
                (By.XPATH, "//a[contains(@href, '/direct/inbox')]"),
                (By.XPATH, "//svg[@aria-label='New post']"),
                (By.XPATH, "//span[contains(text(), 'Search')]"),
                (By.XPATH, "//a[@href='#']//span[text()='Home']")
            ]

            for locator_type, locator_value in login_indicators:
                try:
                    element = wait.until(
                        EC.presence_of_element_located((locator_type, locator_value))
                    )
                    if element:
                        return True
                except:
                    continue

            if '/accounts/login' not in self.driver.current_url:
                return True

            return False
        except Exception as e:
            return False