import sqlite3
import time

class Database:
    def __init__(self, db_path='darkweb_monitor.db'):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Tabela de palavras-chave
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS keywords (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                keyword TEXT UNIQUE NOT NULL
            )
        ''')
        
        # Tabela de URLs
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS urls (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT UNIQUE NOT NULL,
                active INTEGER DEFAULT 1
            )
        ''')
        
        # Tabela de resultados
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT NOT NULL,
                keyword TEXT NOT NULL,
                context TEXT,
                timestamp REAL
            )
        ''')
        
        conn.commit()
        conn.close()

    def add_keyword(self, keyword):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        try:
            cursor.execute('INSERT INTO keywords (keyword) VALUES (?)', (keyword,))
            conn.commit()
        except sqlite3.IntegrityError:
            pass  # Palavra-chave já existe
        finally:
            conn.close()

    def get_all_keywords(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT id, keyword FROM keywords ORDER BY keyword')
        keywords = [{'id': row[0], 'keyword': row[1]} for row in cursor.fetchall()]
        conn.close()
        return keywords

    def delete_keyword(self, keyword_id):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('DELETE FROM keywords WHERE id = ?', (keyword_id,))
        conn.commit()
        conn.close()

    def add_url(self, url):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        try:
            cursor.execute('INSERT INTO urls (url) VALUES (?)', (url,))
            conn.commit()
        except sqlite3.IntegrityError:
            pass  # URL já existe
        finally:
            conn.close()

    def get_all_urls(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT id, url, active FROM urls ORDER BY url')
        urls = [{'id': row[0], 'url': row[1], 'active': row[2]} for row in cursor.fetchall()]
        conn.close()
        return urls

    def get_active_urls(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT id, url FROM urls WHERE active = 1 ORDER BY url')
        urls = [{'id': row[0], 'url': row[1]} for row in cursor.fetchall()]
        conn.close()
        return urls

    def toggle_url_status(self, url_id):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('UPDATE urls SET active = NOT active WHERE id = ?', (url_id,))
        conn.commit()
        conn.close()

    def delete_url(self, url_id):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('DELETE FROM urls WHERE id = ?', (url_id,))
        conn.commit()
        conn.close()

    def add_result(self, result):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO results (url, keyword, context, timestamp) VALUES (?, ?, ?, ?)',
            (result['url'], result['keyword'], result['context'], result['timestamp'])
        )
        conn.commit()
        conn.close()

    def get_recent_results(self, limit=20):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            'SELECT id, url, keyword, context, timestamp FROM results ORDER BY timestamp DESC LIMIT ?',
            (limit,)
        )
        results = [
            {
                'id': row[0],
                'url': row[1],
                'keyword': row[2],
                'context': row[3],
                'timestamp': time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(row[4]))
            }
            for row in cursor.fetchall()
        ]
        conn.close()
        return results

    def get_all_results(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT id, url, keyword, context, timestamp FROM results ORDER BY timestamp DESC')
        results = [
            {
                'id': row[0],
                'url': row[1],
                'keyword': row[2],
                'context': row[3],
                'timestamp': time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(row[4]))
            }
            for row in cursor.fetchall()
        ]
        conn.close()
        return results