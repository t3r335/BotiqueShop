import sqlite3
import asyncio
import logging
from typing import Optional, Dict, List, Any
import json
from datetime import datetime

class Database:
    """Database management for the Discord store bot"""
    
    def __init__(self, db_path: str = "store_bot.db"):
        self.db_path = db_path
        self.lock = asyncio.Lock()
    
    async def initialize(self):
        """Initialize database tables"""
        async with self.lock:
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                # Users table for points and statistics
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS users (
                        user_id INTEGER PRIMARY KEY,
                        username TEXT,
                        points INTEGER DEFAULT 0,
                        total_spent REAL DEFAULT 0.0,
                        total_purchases INTEGER DEFAULT 0,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # Sales records table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS sales (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        customer_id INTEGER,
                        customer_username TEXT,
                        staff_id INTEGER,
                        staff_username TEXT,
                        product_name TEXT,
                        product_details TEXT,
                        price REAL,
                        commission_amount REAL DEFAULT 0.0,
                        net_amount REAL DEFAULT 0.0,
                        points_awarded INTEGER,
                        ticket_id INTEGER,
                        ticket_name TEXT,
                        payment_method TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # Add missing columns if they don't exist
                try:
                    cursor.execute('ALTER TABLE sales ADD COLUMN commission_amount REAL DEFAULT 0.0')
                except sqlite3.OperationalError:
                    pass  # Column already exists
                
                try:
                    cursor.execute('ALTER TABLE sales ADD COLUMN net_amount REAL DEFAULT 0.0')
                except sqlite3.OperationalError:
                    pass  # Column already exists
                
                # Tickets table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS tickets (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        channel_id INTEGER UNIQUE,
                        customer_id INTEGER,
                        customer_username TEXT,
                        status TEXT DEFAULT 'open',
                        product_name TEXT,
                        product_details TEXT,
                        price REAL,
                        payment_method TEXT,
                        effect_name TEXT,
                        effect_price REAL,
                        effect_image_sent INTEGER DEFAULT 0,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        closed_at TIMESTAMP,
                        closed_by INTEGER
                    )
                ''')
                
                # Add new columns for effects if they don't exist
                try:
                    cursor.execute('ALTER TABLE tickets ADD COLUMN effect_name TEXT')
                except sqlite3.OperationalError:
                    pass  # Column already exists
                
                try:
                    cursor.execute('ALTER TABLE tickets ADD COLUMN effect_price REAL')
                except sqlite3.OperationalError:
                    pass  # Column already exists
                
                try:
                    cursor.execute('ALTER TABLE tickets ADD COLUMN effect_image_sent INTEGER DEFAULT 0')
                except sqlite3.OperationalError:
                    pass  # Column already exists
                
                # Product availability table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS product_availability (
                        product_name TEXT PRIMARY KEY,
                        available BOOLEAN DEFAULT 1,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_by INTEGER
                    )
                ''')
                
                # Feedback table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS feedback (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER,
                        username TEXT,
                        content TEXT,
                        points_awarded INTEGER DEFAULT 1,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                conn.commit()
                conn.close()
                logging.info("تم تهيئة قاعدة البيانات بنجاح")
                
            except Exception as e:
                logging.error(f"خطأ في تهيئة قاعدة البيانات: {e}")
                raise
    
    async def execute_query(self, query: str, params: tuple = None, fetch: bool = False) -> Any:
        """Execute a database query safely"""
        async with self.lock:
            try:
                conn = sqlite3.connect(self.db_path)
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                if params:
                    cursor.execute(query, params)
                else:
                    cursor.execute(query)
                
                if fetch:
                    if 'SELECT' in query.upper():
                        result = cursor.fetchall()
                    else:
                        result = cursor.fetchone()
                else:
                    result = cursor.rowcount
                
                conn.commit()
                conn.close()
                return result
                
            except Exception as e:
                logging.error(f"خطأ في تنفيذ الاستعلام: {e}")
                logging.error(f"الاستعلام: {query}")
                logging.error(f"المعاملات: {params}")
                raise
    
    # User methods
    async def get_user(self, user_id: int) -> Optional[Dict]:
        """Get user data"""
        query = "SELECT * FROM users WHERE user_id = ?"
        result = await self.execute_query(query, (user_id,), fetch=True)
        return dict(result[0]) if result else None
    
    async def create_user(self, user_id: int, username: str) -> bool:
        """Create a new user"""
        try:
            query = '''
                INSERT OR IGNORE INTO users (user_id, username) 
                VALUES (?, ?)
            '''
            await self.execute_query(query, (user_id, username))
            return True
        except Exception as e:
            logging.error(f"خطأ في إنشاء المستخدم: {e}")
            return False
    
    async def update_user_points(self, user_id: int, points: int, username: str = None) -> bool:
        """Update user points"""
        try:
            # Ensure user exists
            await self.create_user(user_id, username or "Unknown")
            
            query = '''
                UPDATE users 
                SET points = points + ?, updated_at = CURRENT_TIMESTAMP
                WHERE user_id = ?
            '''
            await self.execute_query(query, (points, user_id))
            return True
        except Exception as e:
            logging.error(f"خطأ في تحديث النقاط: {e}")
            return False
    
    async def get_user_points(self, user_id: int) -> int:
        """Get user points"""
        try:
            user = await self.get_user(user_id)
            return user['points'] if user else 0
        except Exception as e:
            logging.error(f"خطأ في جلب النقاط: {e}")
            return 0
    
    # Sales methods
    async def create_sale(self, sale_data: Dict) -> bool:
        """Create a new sale record"""
        try:
            query = '''
                INSERT INTO sales (
                    customer_id, customer_username, staff_id, staff_username,
                    product_name, product_details, price, commission_amount,
                    net_amount, points_awarded, ticket_id, ticket_name, payment_method
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            '''
            params = (
                sale_data['customer_id'],
                sale_data['customer_username'],
                sale_data['staff_id'],
                sale_data['staff_username'],
                sale_data['product_name'],
                sale_data.get('product_details', ''),
                sale_data['price'],
                sale_data.get('commission_amount', 0.0),
                sale_data.get('net_amount', sale_data['price']),
                sale_data['points_awarded'],
                sale_data.get('ticket_id'),
                sale_data.get('ticket_name'),
                sale_data.get('payment_method', 'غير محدد')
            )
            await self.execute_query(query, params)
            
            # Update user statistics
            await self.update_user_stats(
                sale_data['customer_id'],
                sale_data['customer_username'],
                sale_data['price']
            )
            
            return True
        except Exception as e:
            logging.error(f"خطأ في إنشاء سجل البيع: {e}")
            return False
    
    async def update_user_stats(self, user_id: int, username: str, amount: float) -> bool:
        """Update user purchase statistics"""
        try:
            # Ensure user exists
            await self.create_user(user_id, username)
            
            query = '''
                UPDATE users 
                SET total_spent = total_spent + ?, 
                    total_purchases = total_purchases + 1,
                    updated_at = CURRENT_TIMESTAMP
                WHERE user_id = ?
            '''
            await self.execute_query(query, (amount, user_id))
            return True
        except Exception as e:
            logging.error(f"خطأ في تحديث إحصائيات المستخدم: {e}")
            return False
    
    # Ticket methods
    async def create_ticket(self, ticket_data: Dict) -> bool:
        """Create a new ticket record"""
        try:
            query = '''
                INSERT INTO tickets (
                    channel_id, customer_id, customer_username,
                    product_name, product_details, price, payment_method
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            '''
            params = (
                ticket_data['channel_id'],
                ticket_data['customer_id'],
                ticket_data['customer_username'],
                ticket_data.get('product_name'),
                ticket_data.get('product_details'),
                ticket_data.get('price'),
                ticket_data.get('payment_method')
            )
            await self.execute_query(query, params)
            return True
        except Exception as e:
            logging.error(f"خطأ في إنشاء سجل التذكرة: {e}")
            return False
    
    async def close_ticket(self, channel_id: int, closed_by: int) -> bool:
        """Close a ticket"""
        try:
            query = '''
                UPDATE tickets 
                SET status = 'closed', 
                    closed_at = CURRENT_TIMESTAMP,
                    closed_by = ?
                WHERE channel_id = ?
            '''
            await self.execute_query(query, (closed_by, channel_id))
            return True
        except Exception as e:
            logging.error(f"خطأ في إغلاق التذكرة: {e}")
            return False
    
    async def get_ticket(self, channel_id: int) -> Optional[Dict]:
        """Get ticket data"""
        query = "SELECT * FROM tickets WHERE channel_id = ?"
        result = await self.execute_query(query, (channel_id,), fetch=True)
        return dict(result[0]) if result else None
    
    # Product availability methods
    async def set_product_availability(self, product_name: str, available: bool, updated_by: int) -> bool:
        """Set product availability"""
        try:
            query = '''
                INSERT OR REPLACE INTO product_availability 
                (product_name, available, updated_at, updated_by)
                VALUES (?, ?, CURRENT_TIMESTAMP, ?)
            '''
            await self.execute_query(query, (product_name, available, updated_by))
            return True
        except Exception as e:
            logging.error(f"خطأ في تحديث توفر المنتج: {e}")
            return False
    
    async def is_product_available(self, product_name: str) -> bool:
        """Check if product is available"""
        try:
            query = "SELECT available FROM product_availability WHERE product_name = ?"
            result = await self.execute_query(query, (product_name,), fetch=True)
            return bool(result[0]['available']) if result else True  # Default to available
        except Exception as e:
            logging.error(f"خطأ في فحص توفر المنتج: {e}")
            return True
    
    # Feedback methods
    async def create_feedback(self, user_id: int, username: str, content: str) -> bool:
        """Create a feedback record"""
        try:
            query = '''
                INSERT INTO feedback (user_id, username, content)
                VALUES (?, ?, ?)
            '''
            await self.execute_query(query, (user_id, username, content))
            
            # Award point for feedback
            await self.update_user_points(user_id, 1, username)
            return True
        except Exception as e:
            logging.error(f"خطأ في إنشاء التقييم: {e}")
            return False
    
    # Statistics methods
    async def get_sales_stats(self) -> Dict:
        """Get sales statistics"""
        try:
            queries = {
                'total_sales': "SELECT COUNT(*) as count FROM sales",
                'total_revenue': "SELECT SUM(price) as total FROM sales",
                'top_customers': '''
                    SELECT customer_username, COUNT(*) as purchases, SUM(price) as spent
                    FROM sales 
                    GROUP BY customer_id 
                    ORDER BY spent DESC 
                    LIMIT 5
                '''
            }
            
            stats = {}
            for key, query in queries.items():
                result = await self.execute_query(query, fetch=True)
                if key == 'top_customers':
                    stats[key] = [dict(row) for row in result] if result else []
                else:
                    stats[key] = result[0][0] if result and result[0][0] else 0
            
            return stats
        except Exception as e:
            logging.error(f"خطأ في جلب إحصائيات المبيعات: {e}")
            return {}
