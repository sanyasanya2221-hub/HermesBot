"""
Beat Message Manager - выбирает случайные сообщения из 100+
"""
import json
import random
import os

class BeatMessageManager:
    def __init__(self, messages_file="beat_messages.json"):
        self.messages_file = messages_file
        self.messages = self.load_messages()
        self.total_sent = 0
        self.stats = {}  # для статистики
        
    def load_messages(self):
        """Загружает сообщения из JSON файла"""
        try:
            if os.path.exists(self.messages_file):
                with open(self.messages_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    messages = data.get('messages', [])
                    print(f"✅ Загружено {len(messages)} сообщений")
                    return messages
            else:
                print(f"❌ Файл {self.messages_file} не найден!")
                return self.get_default_messages()
        except Exception as e:
            print(f"❌ Ошибка загрузки: {e}")
            return self.get_default_messages()
    
    def get_default_messages(self):
        """Сообщения по умолчанию, если файл не найден"""
        return [
            {
                "id": 1,
                "text": "Yo I got hella fire for u whats ur # I'll send u some exclusive joints rn",
                "style": "direct",
                "active": True
            },
            {
                "id": 2,
                "text": "Wsp gang whats ur number for beats",
                "style": "short",
                "active": True
            }
        ]
    
    def get_random_message(self):
        """Возвращает случайное сообщение"""
        # Берем только активные сообщения
        active_messages = [m for m in self.messages if m.get('active', True)]
        
        if not active_messages:
            return "Yo whats good"  # Запасной вариант
        
        # Выбираем случайное сообщение
        selected = random.choice(active_messages)
        
        # Считаем статистику
        self.total_sent += 1
        msg_id = str(selected['id'])
        
        if msg_id not in self.stats:
            self.stats[msg_id] = {
                'sent': 0,
                'style': selected['style']
            }
        self.stats[msg_id]['sent'] += 1
        
        # Возвращаем только текст сообщения
        return selected['text']
    
    def get_statistics(self):
        """Возвращает статистику отправок"""
        return {
            'total_sent': self.total_sent,
            'by_style': {
                'direct': sum(s['sent'] for s in self.stats.values() if s['style'] == 'direct'),
                'short': sum(s['sent'] for s in self.stats.values() if s['style'] == 'short'),
                'compliment': sum(s['sent'] for s in self.stats.values() if s['style'] == 'compliment')
            }
        }