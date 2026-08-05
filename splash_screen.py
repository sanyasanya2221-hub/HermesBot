"""
Splash Screen - Загрузочный экран как в FL Studio
"""
import tkinter as tk
from PIL import Image, ImageTk
import time
import threading

class SplashScreen:
    def __init__(self):
        self.root = tk.Tk()
        self.root.overrideredirect(True)  # Убираем рамку окна
        
        # Делаем окно прозрачным
        self.root.attributes('-alpha', 0.0)
        
        # Получаем размер экрана
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        
        # Загружаем изображение
        try:
            self.image = Image.open("splash.png")
            # Масштабируем если нужно
            self.image = self.image.resize((screen_width, screen_height), Image.Resampling.LANCZOS)
            self.photo = ImageTk.PhotoImage(self.image)
        except:
            # Если нет картинки, создаем запасной вариант
            self.photo = None
        
        # Создаем Canvas
        self.canvas = tk.Canvas(
            self.root,
            width=screen_width,
            height=screen_height,
            highlightthickness=0,
            bg='#0a0a0a'
        )
        self.canvas.pack()
        
        # Размещаем изображение
        if self.photo:
            self.canvas.create_image(0, 0, image=self.photo, anchor='nw')
        else:
            # Запасной дизайн
            self.canvas.create_rectangle(0, 0, screen_width, screen_height, fill='#0a0a0a', outline='')
            self.canvas.create_text(
                screen_width//2, screen_height//2 - 50,
                text="Instagram DM Automation",
                font=('Segoe UI', 36, 'bold'),
                fill='#7c3aed'
            )
            self.canvas.create_text(
                screen_width//2, screen_height//2 + 20,
                text="Loading...",
                font=('Segoe UI', 18),
                fill='#a3a3a3'
            )
        
        # Создаем анимированный прогресс-бар
        self.progress_bar = self.canvas.create_rectangle(
            screen_width//2 - 200, screen_height - 100,
            screen_width//2 - 200, screen_height - 80,
            fill='#7c3aed',
            outline='',
            width=0
        )
        
        # Текст статуса
        self.status_text = self.canvas.create_text(
            screen_width//2, screen_height - 130,
            text="Initializing...",
            font=('Segoe UI', 12),
            fill='#a3a3a3'
        )
        
        # Версия
        self.canvas.create_text(
            20, screen_height - 30,
            text="v2.0 Professional Edition",
            font=('Segoe UI', 10),
            fill='#666666',
            anchor='w'
        )
        
        # Копирайт
        self.canvas.create_text(
            screen_width - 20, screen_height - 30,
            text="© 2024 Instagram Automation Pro",
            font=('Segoe UI', 10),
            fill='#666666',
            anchor='e'
        )
        
        # Центрируем окно
        self.root.geometry(f"{screen_width}x{screen_height}+0+0")
        
        # Плавное появление
        self.fade_in()
        
        self.progress = 0
        self.loading = True
        
    def fade_in(self, alpha=0.0):
        """Плавное появление окна"""
        if alpha < 1.0:
            alpha += 0.05
            self.root.attributes('-alpha', alpha)
            self.root.after(20, lambda: self.fade_in(alpha))
    
    def update_progress(self, value, status=""):
        """Обновляет прогресс-бар"""
        self.progress = value
        
        # Получаем размеры окна
        screen_width = self.root.winfo_screenwidth()
        
        # Обновляем прогресс-бар
        bar_width = int(400 * value / 100)
        self.canvas.coords(
            self.progress_bar,
            screen_width//2 - 200, self.root.winfo_screenheight() - 100,
            screen_width//2 - 200 + bar_width, self.root.winfo_screenheight() - 80
        )
        
        # Обновляем текст
        self.canvas.itemconfig(self.status_text, text=status)
        self.root.update()
    
    def set_status(self, text):
        """Устанавливает текст статуса"""
        self.canvas.itemconfig(self.status_text, text=text)
        self.root.update()
    
    def close(self):
        """Закрывает заставку"""
        self.fade_out()
    
    def fade_out(self, alpha=1.0):
        """Плавное исчезновение"""
        if alpha > 0.0:
            alpha -= 0.1
            self.root.attributes('-alpha', alpha)
            self.root.after(20, lambda: self.fade_out(alpha))
        else:
            self.root.destroy()
    
    def run(self):
        """Запускает цикл обработки событий"""
        self.root.mainloop()

def show_splash():
    """Показывает заставку в отдельном потоке"""
    splash = SplashScreen()
    
    # Имитация загрузки
    for i in range(101):
        if i < 20:
            status = "Loading modules..."
        elif i < 40:
            status = "Initializing database..."
        elif i < 60:
            status = "Loading messages..."
        elif i < 80:
            status = "Preparing interface..."
        else:
            status = "Almost ready..."
        
        splash.update_progress(i, status)
        time.sleep(0.03)  # Задержка для анимации
    
    splash.close()
    return splash

if __name__ == "__main__":
    show_splash()