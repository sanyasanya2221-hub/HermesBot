"""
CSV/Excel file processor for Instagram profiles
"""
import pandas as pd
import os
from datetime import datetime
import json
from database import AutomationDatabase

class CSVProcessor:
    def __init__(self, csv_file="instagram_accounts.xlsx"):
        self.csv_file = csv_file
        self.profiles_df = None
        self.processed_file = "processed_profiles.json"
        self.processed_profiles = self.load_processed_profiles()
        self.db = AutomationDatabase()

    def reset_failed_profiles(self):
        reset_count = 0
        max_retries = 3
        
        for url, data in list(self.processed_profiles.items()):
            if data.get('status') == 'failed':
                retry_count = data.get('retry_count', 0)
                
                if retry_count < max_retries:
                    self.processed_profiles[url]['status'] = 'pending'
                    self.processed_profiles[url]['retry_count'] = retry_count + 1
                    reset_count += 1
                    print(f"🔄 Сброшен статус для {url} (попытка {retry_count + 1}/{max_retries})")
        
        if reset_count > 0:
            self.save_processed_profiles()
            print(f"🔄 Сброшено {reset_count} failed профилей для повторной обработки")
        
        return reset_count

    def sync_status_from_app_settings(self, target_accounts):
        synced_count = 0
        for target in target_accounts:
            username = target.get("username")
            status = target.get("status", "pending")
            profile_url = f"https://www.instagram.com/{username}/"
            
            if status == "success":
                if profile_url not in self.processed_profiles:
                    self.mark_profile_processed(profile_url, "success", "Synced from settings")
                    synced_count += 1
            elif status == "failed":
                if profile_url not in self.processed_profiles:
                    self.mark_profile_processed(profile_url, "failed", "Synced from settings", "Sync")
                    synced_count += 1
            elif status == "pending":
                if profile_url in self.processed_profiles:
                    del self.processed_profiles[profile_url]
                    self.save_processed_profiles()
                    synced_count += 1
        
        if synced_count > 0:
            print(f"🔄 Синхронизировано {synced_count} записей между app_settings.json и processed_profiles.json")
        return synced_count
        
    def load_csv(self):
        """Load Excel or CSV file with Instagram profile usernames"""
        try:
            if not os.path.exists(self.csv_file):
                print(f"❌ Файл не найден: {self.csv_file}")
                return False
            
            print(f"📂 Загружаю файл: {self.csv_file}")
            
            # =========================================================
            # ОПРЕДЕЛЯЕМ ТИП ФАЙЛА
            # =========================================================
            file_ext = os.path.splitext(self.csv_file)[1].lower()
            
            if file_ext == '.xlsx':
                # Читаем Excel файл
                print("📊 Читаю Excel файл...")
                self.profiles_df = pd.read_excel(self.csv_file, engine='openpyxl')
                print(f"   ✅ Прочитано {len(self.profiles_df)} строк")
                
            elif file_ext == '.csv':
                # Читаем CSV файл
                print("📊 Читаю CSV файл...")
                
                # Определяем разделитель
                with open(self.csv_file, 'r', encoding='utf-8') as f:
                    first_line = f.readline()
                    
                    if ';' in first_line and ',' not in first_line:
                        sep = ';'
                        print(f"🔍 Обнаружен разделитель: ';' (точка с запятой)")
                    else:
                        sep = ','
                        print(f"🔍 Обнаружен разделитель: ',' (запятая)")
                
                try:
                    self.profiles_df = pd.read_csv(self.csv_file, encoding='utf-8', sep=sep)
                    print(f"   ✅ Прочитано с utf-8: {len(self.profiles_df)} строк")
                except Exception as e:
                    print(f"   ❌ utf-8 ошибка: {e}")
                    try:
                        self.profiles_df = pd.read_csv(self.csv_file, encoding='cp1251', sep=sep)
                        print(f"   ✅ Прочитано с cp1251: {len(self.profiles_df)} строк")
                    except:
                        self.profiles_df = pd.read_csv(self.csv_file, encoding='latin1', sep=sep)
                        print(f"   ✅ Прочитано с latin1: {len(self.profiles_df)} строк")
            else:
                print(f"❌ Неподдерживаемый формат: {file_ext}")
                return False
            
            print(f"   Колонки в DataFrame: {list(self.profiles_df.columns)}")
            print(f"   Форма DataFrame: {self.profiles_df.shape}")
            
            print("\n🔍 Первые 5 строк:")
            print(self.profiles_df.head())
            
            # =========================================================
            # ПОИСК КОЛОНКИ С USERNAME
            # =========================================================
            # Для instagram_accounts.xlsx колонка называется "Имя пользователя"
            possible_columns = [
                'username', 'user', 'login', 'name', 
                'Username', 'USERNAME', 'User',
                'Имя пользователя', 'Имя', 'Логин'
            ]
            
            username_column = None
            for col in possible_columns:
                if col in self.profiles_df.columns:
                    username_column = col
                    print(f"\n✅ Найдена колонка: '{username_column}'")
                    break
            
            if username_column is None:
                print(f"\n❌ Не найдена колонка с username!")
                print(f"   Доступные колонки: {list(self.profiles_df.columns)}")
                print(f"   Использую первую колонку как username")
                username_column = self.profiles_df.columns[0]
            
            # =========================================================
            # ОЧИСТКА ДАННЫХ
            # =========================================================
            # Приводим к строке и удаляем пробелы
            self.profiles_df[username_column] = self.profiles_df[username_column].astype(str).str.strip()
            
            # Удаляем @ в начале
            self.profiles_df[username_column] = self.profiles_df[username_column].str.replace('@', '', regex=False)
            
            # Удаляем пустые строки
            self.profiles_df = self.profiles_df[self.profiles_df[username_column].notna()]
            self.profiles_df = self.profiles_df[self.profiles_df[username_column] != '']
            self.profiles_df = self.profiles_df[self.profiles_df[username_column] != 'nan']
            self.profiles_df = self.profiles_df[self.profiles_df[username_column] != 'None']
            self.profiles_df = self.profiles_df[self.profiles_df[username_column].str.len() > 0]
            
            print(f"\n📊 После очистки: {len(self.profiles_df)} username'ов")
            
            if len(self.profiles_df) == 0:
                print("❌ Нет валидных username в файле!")
                return False
            
            # =========================================================
            # СОЗДАНИЕ ССЫЛОК
            # =========================================================
            self.profiles_df['link'] = self.profiles_df[username_column].apply(
                lambda x: f"https://www.instagram.com/{x}/"
            )
            
            # Если есть колонка со статусом - используем её
            status_columns = ['status', 'Статус', 'STATUS']
            for col in status_columns:
                if col in self.profiles_df.columns:
                    self.profiles_df['status'] = self.profiles_df[col]
                    break
            
            print(f"\n✅ Успешно загружено {len(self.profiles_df)} Instagram профилей")
            print(f"   Первые 5 ссылок:")
            for i, link in enumerate(self.profiles_df['link'].head()):
                print(f"      {i+1}. {link}")
            
            return True
            
        except Exception as e:
            print(f"❌ Ошибка загрузки: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def get_all_profiles_from_csv(self):
        if self.profiles_df is None:
            if not self.load_csv():
                return []
        
        all_profiles = self.profiles_df['link'].tolist()
        print(f"📊 Всего профилей: {len(all_profiles)}")
        return all_profiles

    def get_profiles_by_status(self, status_filter="pending"):
        if self.profiles_df is None:
            if not self.load_csv():
                return []
        
        # Проверяем, есть ли колонка status
        if 'status' not in self.profiles_df.columns:
            print("⚠️ В таблице нет колонки 'status', обрабатываю все профили")
            return self.get_all_profiles_from_csv()
        
        # Фильтруем по статусу
        filtered_df = self.profiles_df[self.profiles_df['status'].str.lower() == status_filter.lower()]
        profiles = filtered_df['link'].tolist()
        
        print(f"📊 Найдено {len(profiles)} профилей со статусом '{status_filter}'")
        return profiles

    def update_status_in_csv(self, username, new_status):
        try:
            file_ext = os.path.splitext(self.csv_file)[1].lower()
            
            if file_ext == '.xlsx':
                # Обновляем Excel
                df = pd.read_excel(self.csv_file, engine='openpyxl')
                
                # Ищем колонку с username
                username_col = None
                for col in df.columns:
                    if col.lower() in ['username', 'user', 'имя пользователя']:
                        username_col = col
                        break
                
                if username_col is None:
                    username_col = df.columns[0]
                
                # Ищем колонку со статусом
                status_col = None
                for col in df.columns:
                    if col.lower() in ['status', 'статус']:
                        status_col = col
                        break
                
                if status_col is None:
                    # Добавляем колонку статуса
                    df['Статус'] = "pending"
                    status_col = 'Статус'
                
                # Обновляем статус
                df.loc[df[username_col] == username, status_col] = new_status
                
                # Сохраняем
                df.to_excel(self.csv_file, index=False, engine='openpyxl')
                print(f"💾 Обновлён статус @{username} → {new_status} в Excel")
                return True
                
            else:
                # Обновляем CSV
                with open(self.csv_file, 'r', encoding='utf-8') as f:
                    first_line = f.readline()
                    if ';' in first_line and ',' not in first_line:
                        sep = ';'
                    else:
                        sep = ','
                
                df = pd.read_csv(self.csv_file, sep=sep)
                
                # Ищем колонку с username
                username_col = None
                for col in df.columns:
                    if col.lower() in ['username', 'user']:
                        username_col = col
                        break
                
                if username_col is None:
                    username_col = df.columns[0]
                
                # Ищем колонку со статусом
                status_col = None
                for col in df.columns:
                    if col.lower() in ['status', 'статус']:
                        status_col = col
                        break
                
                if status_col is None:
                    df['status'] = "pending"
                    status_col = 'status'
                
                df.loc[df[username_col] == username, status_col] = new_status
                df.to_csv(self.csv_file, index=False, sep=sep)
                print(f"💾 Обновлён статус @{username} → {new_status} в CSV")
                return True
                
        except Exception as e:
            print(f"❌ Ошибка обновления: {e}")
            return False
    
    def get_profiles(self):
        if self.profiles_df is None:
            if not self.load_csv():
                return []
        return self.profiles_df['link'].tolist()
    
    def get_unprocessed_profiles(self):
        all_profiles = self.get_profiles()
        print(f"\n📊 Всего профилей: {len(all_profiles)}")
        
        if len(all_profiles) == 0:
            print("⚠️ ВНИМАНИЕ: файл пуст!")
            return []
        
        print(f"📊 Уже обработано: {len(self.processed_profiles)}")
        
        unprocessed = [p for p in all_profiles if p not in self.processed_profiles]
        print(f"📊 Осталось обработать: {len(unprocessed)}")
        
        if unprocessed:
            print(f"📊 Первые 5 ссылок:")
            for i, link in enumerate(unprocessed[:5]):
                username = link.split('/')[-2]
                print(f"   {i+1}. @{username} -> {link}")
        
        return unprocessed
    
    def mark_profile_processed(self, profile_url, status="success", message="", error_type=None):
        timestamp = datetime.now()
        
        if profile_url not in self.processed_profiles:
            self.processed_profiles[profile_url] = {
                "timestamp": timestamp.isoformat(),
                "status": status,
                "message": message,
                "error_type": error_type if status == "failed" else None,
                "retry_count": 0
            }
        else:
            self.processed_profiles[profile_url]["timestamp"] = timestamp.isoformat()
            self.processed_profiles[profile_url]["status"] = status
            self.processed_profiles[profile_url]["message"] = message
            self.processed_profiles[profile_url]["error_type"] = error_type if status == "failed" else None
        
        self.save_processed_profiles()
        
        username = profile_url.split('/')[-2] if profile_url.endswith('/') else profile_url.split('/')[-1]
        self.db.add_profile_result(
            username=username,
            profile_url=profile_url,
            status=status,
            message_sent=message if status == "success" else None,
            error_type=error_type,
            error_details=message if status == "failed" else None,
            timestamp=timestamp
        )
        
        self.db.update_daily_stats()
    
    def categorize_error(self, error_message):
        error_message_lower = error_message.lower()
        
        if "login" in error_message_lower or "credentials" in error_message_lower:
            return "Login Failed"
        elif "message button" in error_message_lower or "button not found" in error_message_lower:
            return "Message Button Not Found"
        elif "follow button" in error_message_lower:
            return "Follow Button Not Found"
        elif "navigate" in error_message_lower or "navigation" in error_message_lower:
            return "Navigation Error"
        elif "message input" in error_message_lower or "text field" in error_message_lower:
            return "Message Input Field Not Found"
        elif "private" in error_message_lower:
            return "Private Account"
        elif "block" in error_message_lower or "restricted" in error_message_lower:
            return "Account Blocked/Restricted"
        elif "timeout" in error_message_lower:
            return "Timeout Error"
        elif "network" in error_message_lower or "connection" in error_message_lower:
            return "Network Error"
        elif "not found" in error_message_lower:
            return "User Not Found"
        else:
            return "Other Error"
    
    def load_processed_profiles(self):
        if os.path.exists(self.processed_file):
            try:
                with open(self.processed_file, 'r') as f:
                    return json.load(f)
            except:
                return {}
        return {}
    
    def save_processed_profiles(self):
        with open(self.processed_file, 'w') as f:
            json.dump(self.processed_profiles, f, indent=2)
    
    def get_statistics(self):
        total = len(self.get_profiles())
        processed = len(self.processed_profiles)
        successful = sum(1 for p in self.processed_profiles.values() if p.get('status') == 'success')
        failed = sum(1 for p in self.processed_profiles.values() if p.get('status') == 'failed')
        skipped = sum(1 for p in self.processed_profiles.values() if p.get('status') == 'skipped')
        
        return {
            "total": total,
            "processed": processed,
            "remaining": total - processed,
            "successful": successful,
            "failed": failed,
            "skipped": skipped
        }
    
    def reset_processed(self):
        self.processed_profiles = {}
        if os.path.exists(self.processed_file):
            os.remove(self.processed_file)
        print("Processed profiles have been reset")
    
    def export_report(self, filename="message_report.csv"):
        if not self.processed_profiles:
            print("No processed profiles to export")
            return
        
        report_data = []
        for url, data in self.processed_profiles.items():
            report_data.append({
                "profile_url": url,
                "timestamp": data.get("timestamp", ""),
                "status": data.get("status", ""),
                "message": data.get("message", "")
            })
        
        df = pd.DataFrame(report_data)
        df.to_csv(filename, index=False)
        print(f"Report exported to {filename}")
    
    def export_last_run_results(self):
        from datetime import datetime, timedelta
        cutoff_time = datetime.now() - timedelta(hours=24)
        
        successful = []
        unsuccessful = []
        
        for url, data in self.processed_profiles.items():
            try:
                timestamp = datetime.fromisoformat(data.get("timestamp", ""))
                if timestamp > cutoff_time:
                    username = url.split('/')[-2] if url.endswith('/') else url.split('/')[-1]
                    
                    if data.get("status") == "success":
                        successful.append({
                            "username": username,
                            "profile_url": url,
                            "timestamp": data.get("timestamp", ""),
                            "message_sent": data.get("message", "")
                        })
                    else:
                        error_msg = data.get("message", "")
                        error_type = data.get("error_type") or self.categorize_error(error_msg)
                        unsuccessful.append({
                            "username": username,
                            "profile_url": url,
                            "timestamp": data.get("timestamp", ""),
                            "error_type": error_type,
                            "error_details": error_msg
                        })
            except:
                continue
        
        success_file = f"successful_sends_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        if successful:
            df_success = pd.DataFrame(successful)
            df_success.to_csv(success_file, index=False)
            print(f"✅ Successful sends exported to {success_file} ({len(successful)} profiles)")
        else:
            success_file = None
        
        fail_file = f"unsuccessful_sends_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        if unsuccessful:
            df_fail = pd.DataFrame(unsuccessful)
            df_fail.to_csv(fail_file, index=False)
            print(f"❌ Unsuccessful sends exported to {fail_file} ({len(unsuccessful)} profiles)")
        else:
            fail_file = None
        
        return success_file, fail_file