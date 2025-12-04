import sqlite3
import json
from datetime import datetime
import logging

# 配置日志
logger = logging.getLogger(__name__)

class ChatDatabase:
    def __init__(self, db_path='chat.db'):
        """初始化数据库连接"""
        self.db_path = db_path
        self.conn = None
        self.cursor = None
        self.init_db()
    
    def init_db(self):
        """初始化数据库，创建必要的表"""
        try:
            self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
            self.cursor = self.conn.cursor()
            
            # 先删除现有的表（如果存在），确保表结构是最新的
            self.cursor.execute("DROP TABLE IF EXISTS events")
            self.cursor.execute("DROP TABLE IF EXISTS messages")
            self.cursor.execute("DROP TABLE IF EXISTS users")
            
            # 创建新表
            create_users_table = """
            CREATE TABLE users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                nickname TEXT UNIQUE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
            create_messages_table = """
            CREATE TABLE messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                nickname TEXT NOT NULL,
                content TEXT NOT NULL,
                message_type TEXT DEFAULT 'message',
                metadata TEXT DEFAULT '{}',  -- 存储额外的JSON数据
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
            """
            create_events_table = """
            CREATE TABLE events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT NOT NULL,  -- 'user_joined', 'user_left', 'system_message'
                user_id INTEGER,
                nickname TEXT,
                metadata TEXT DEFAULT '{}',  -- 存储额外信息
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
            """
            
            self.cursor.execute(create_users_table)
            self.cursor.execute(create_messages_table)
            self.cursor.execute(create_events_table)
            
            # 创建索引以提高查询性能
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_messages_created_at ON messages (created_at)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_messages_user_id ON messages (user_id)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_events_created_at ON events (created_at)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_users_nickname ON users (nickname)')
            
            self.conn.commit()
            logger.info("数据库初始化成功")
            
        except Exception as e:
            logger.error(f"数据库初始化失败: {e}")
            if self.conn:
                self.conn.rollback()
    
    def register_user(self, username, password, nickname):
        """注册新用户"""
        try:
            # 检查用户名是否已存在
            self.cursor.execute('SELECT id FROM users WHERE username = ?', (username,))
            if self.cursor.fetchone():
                return False, "用户名已存在"
            
            # 检查昵称是否已存在
            self.cursor.execute('SELECT id FROM users WHERE nickname = ?', (nickname,))
            if self.cursor.fetchone():
                return False, "昵称已存在"
            
            # 添加新用户
            self.cursor.execute(
                'INSERT INTO users (username, password, nickname) VALUES (?, ?, ?)', 
                (username, password, nickname)
            )
            self.conn.commit()
            return True, "注册成功"
            
        except Exception as e:
            logger.error(f"注册用户失败: {e}")
            return False, "注册失败，请稍后重试"
    
    def authenticate_user(self, username, password):
        """用户认证"""
        try:
            self.cursor.execute(
                'SELECT id, nickname FROM users WHERE username = ? AND password = ?', 
                (username, password)
            )
            user = self.cursor.fetchone()
            if user:
                # 更新最后登录时间
                self.cursor.execute(
                    'UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?', 
                    (user[0],)
                )
                self.conn.commit()
                return True, user[0], user[1]  # 认证成功，返回用户ID和昵称
            return False, None, None  # 认证失败
            
        except Exception as e:
            logger.error(f"用户认证失败: {e}")
            return False, None, None
    
    def get_user_by_nickname(self, nickname):
        """通过昵称获取用户信息"""
        try:
            self.cursor.execute('SELECT id, username, nickname FROM users WHERE nickname = ?', (nickname,))
            return self.cursor.fetchone()
        except Exception as e:
            logger.error(f"通过昵称获取用户失败: {e}")
            return None
    
    def update_user_nickname(self, user_id, new_nickname):
        """更新用户昵称"""
        try:
            self.cursor.execute(
                'UPDATE users SET nickname = ? WHERE id = ?', 
                (new_nickname, user_id)
            )
            self.conn.commit()
            return True
        except Exception as e:
            logger.error(f"更新用户昵称失败: {e}")
            return False
            if self.conn:
                self.conn.rollback()
            return None
    
    def save_message(self, user_id, nickname, content, message_type='message', metadata=None):
        """保存聊天消息"""
        try:
            if metadata is None:
                metadata = {}
            
            metadata_str = json.dumps(metadata)
            
            self.cursor.execute(
                '''INSERT INTO messages (user_id, nickname, content, message_type, metadata) 
                   VALUES (?, ?, ?, ?, ?)''',
                (user_id, nickname, content, message_type, metadata_str)
            )
            
            self.conn.commit()
            return self.cursor.lastrowid
            
        except Exception as e:
            logger.error(f"保存消息失败: {e}")
            if self.conn:
                self.conn.rollback()
            return None
    
    def save_event(self, event_type, user_id=None, nickname=None, metadata=None):
        """保存聊天室事件"""
        try:
            if metadata is None:
                metadata = {}
            
            metadata_str = json.dumps(metadata)
            
            self.cursor.execute(
                '''INSERT INTO events (event_type, user_id, nickname, metadata) 
                   VALUES (?, ?, ?, ?)''',
                (event_type, user_id, nickname, metadata_str)
            )
            
            self.conn.commit()
            return self.cursor.lastrowid
            
        except Exception as e:
            logger.error(f"保存事件失败: {e}")
            if self.conn:
                self.conn.rollback()
            return None
    
    def get_messages(self, limit=100, offset=0):
        """获取历史消息"""
        try:
            self.cursor.execute(
                '''SELECT id, nickname, content, message_type, metadata, created_at 
                   FROM messages 
                   ORDER BY created_at DESC 
                   LIMIT ? OFFSET ?''',
                (limit, offset)
            )
            
            messages = []
            for row in self.cursor.fetchall():
                message = {
                    'id': row[0],
                    'nickname': row[1],
                    'content': row[2],
                    'message_type': row[3],
                    'metadata': json.loads(row[4]),
                    'created_at': row[5]
                }
                messages.append(message)
            
            # 反转顺序，使最新的消息在最后
            return messages[::-1]
            
        except Exception as e:
            logger.error(f"获取历史消息失败: {e}")
            return []
    
    def get_events(self, limit=100, offset=0):
        """获取历史事件"""
        try:
            self.cursor.execute(
                '''SELECT id, event_type, nickname, metadata, created_at 
                   FROM events 
                   ORDER BY created_at DESC 
                   LIMIT ? OFFSET ?''',
                (limit, offset)
            )
            
            events = []
            for row in self.cursor.fetchall():
                event = {
                    'id': row[0],
                    'event_type': row[1],
                    'nickname': row[2],
                    'metadata': json.loads(row[3]),
                    'created_at': row[4]
                }
                events.append(event)
            
            # 反转顺序，使最新的事件在最后
            return events[::-1]
            
        except Exception as e:
            logger.error(f"获取历史事件失败: {e}")
            return []
    
    def get_combined_history(self, limit=100):
        """获取消息和事件的组合历史记录，按时间排序"""
        try:
            # 获取最近的消息
            messages = self.get_messages(limit=limit)
            # 获取最近的事件
            events = self.get_events(limit=limit)
            
            # 为每条记录添加类型标识
            for msg in messages:
                msg['record_type'] = 'message'
            for event in events:
                event['record_type'] = 'event'
            
            # 合并并按时间排序
            combined = messages + events
            combined.sort(key=lambda x: x['created_at'])
            
            # 返回限制数量的记录
            return combined[-limit:]
            
        except Exception as e:
            logger.error(f"获取组合历史记录失败: {e}")
            return []
    
    def close(self):
        """关闭数据库连接"""
        if self.conn:
            self.conn.close()
            self.conn = None
            self.cursor = None
            logger.info("数据库连接已关闭")

# 创建全局数据库实例
chat_db = None

def get_db():
    """获取数据库实例"""
    global chat_db
    if chat_db is None:
        chat_db = ChatDatabase()
    return chat_db

# 初始化数据库
def init_database():
    """初始化数据库"""
    return get_db()
