"""
Message Manager - управление сообщениями
"""
import json
import random
import os
from datetime import datetime

class MessageManager:
    def __init__(self, messages_file="messages.json"):
        self.messages_file = messages_file
        self.messages = self.load_messages()
        self.stats = self.load_stats()
        
    def load_messages(self):
        """Загружает сообщения из JSON файла"""
        if os.path.exists(self.messages_file):
            try:
                with open(self.messages_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    return data.get('messages', [])
            except:
                return self.get_default_messages()
        else:
            self.create_default_messages()
            return self.get_default_messages()
    
    def load_stats(self):
        """Загружает статистику"""
        stats_file = "message_stats.json"
        if os.path.exists(stats_file):
            try:
                with open(stats_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return {}
        return {}
    
    def save_stats(self):
        """Сохраняет статистику"""
        with open("message_stats.json", 'w', encoding='utf-8') as f:
            json.dump(self.stats, f, indent=2, ensure_ascii=False)
    
    def get_default_messages(self):
        """Сообщения по умолчанию"""
        return [
            {"id": 1, "text": "Yo I got hella fire for u whats ur # I'll send u some exclusive joints rn", "category": "direct", "active": True},
            {"id": 2, "text": "Wsp gang whats ur number for beats", "category": "short", "active": True},
            {"id": 3, "text": "Yo bro whats ur number for beats u hard", "category": "compliment", "active": True},
        ]
    
    def create_default_messages(self):
        """Создает файл с сообщениями по умолчанию"""
        with open(self.messages_file, 'w', encoding='utf-8') as f:
            json.dump({"messages": self.get_default_messages()}, f, indent=2, ensure_ascii=False)
    
    def get_all_messages(self):
        """Возвращает все сообщения"""
        return self.messages
    
    def get_message_by_id(self, msg_id):
        """Возвращает сообщение по ID"""
        for msg in self.messages:
            if msg['id'] == msg_id:
                return msg
        return None
    
    def add_message(self, text, category="other"):
        """Добавляет новое сообщение"""
        new_id = max([m['id'] for m in self.messages] + [0]) + 1
        new_msg = {
            "id": new_id,
            "text": text,
            "category": category,
            "active": True
        }
        self.messages.append(new_msg)
        self.save_messages()
        return new_id
    
    def update_message(self, msg_id, text=None, category=None, active=None):
        """Обновляет сообщение"""
        for msg in self.messages:
            if msg['id'] == msg_id:
                if text is not None:
                    msg['text'] = text
                if category is not None:
                    msg['category'] = category
                if active is not None:
                    msg['active'] = active
                self.save_messages()
                return True
        return False
    
    def delete_message(self, msg_id):
        """Удаляет сообщение"""
        self.messages = [m for m in self.messages if m['id'] != msg_id]
        self.save_messages()
    
    def save_messages(self):
        """Сохраняет сообщения в файл"""
        with open(self.messages_file, 'w', encoding='utf-8') as f:
            json.dump({"messages": self.messages}, f, indent=2, ensure_ascii=False)
    
    def get_random_message(self):
        """Возвращает случайное активное сообщение"""
        active = [m for m in self.messages if m.get('active', True)]
        if not active:
            return "Yo whats good"
        
        selected = random.choice(active)
        
        # Статистика
        msg_id = str(selected['id'])
        if msg_id not in self.stats:
            self.stats[msg_id] = {"sent": 0, "last_sent": None}
        self.stats[msg_id]["sent"] += 1
        self.stats[msg_id]["last_sent"] = datetime.now().isoformat()
        self.save_stats()
        
        return selected['text']
    
    def get_statistics(self):
        """Возвращает статистику"""
        total_sent = sum(s.get("sent", 0) for s in self.stats.values())
        return {
            "total_messages": len(self.messages),
            "active_messages": len([m for m in self.messages if m.get('active', True)]),
            "total_sent": total_sent,
            "stats": self.stats
        }