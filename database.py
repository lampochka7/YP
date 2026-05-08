import sqlite3
import os

DATABASE = 'instance/tests.db'

def get_db():
    """Получение соединения с базой данных"""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Инициализация базы данных и создание таблиц"""
    # Создаем директорию instance, если её нет
    if not os.path.exists('instance'):
        os.makedirs('instance')
    
    conn = get_db()
    cursor = conn.cursor()
    
    # Таблица пользователей
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT DEFAULT 'student'
        )
    ''')
    
    # Таблица тестов
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Таблица вопросов
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            test_id INTEGER,
            question_text TEXT,
            option_a TEXT,
            option_b TEXT,
            option_c TEXT,
            option_d TEXT,
            correct_answer TEXT,
            FOREIGN KEY (test_id) REFERENCES tests (id) ON DELETE CASCADE
        )
    ''')
    
    # Таблица результатов
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_name TEXT,
            test_id INTEGER,
            score INTEGER,
            total INTEGER,
            date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (test_id) REFERENCES tests (id) ON DELETE CASCADE
        )
    ''')
    
    # Создаем тестового преподавателя, если таблица users пуста
    cursor.execute('SELECT COUNT(*) FROM users')
    user_count = cursor.fetchone()[0]
    if user_count == 0:
        cursor.execute('INSERT INTO users (username, password, role) VALUES (?, ?, ?)',
                       ('teacher', 'teacher123', 'teacher'))
        cursor.execute('INSERT INTO users (username, password, role) VALUES (?, ?, ?)',
                       ('student', 'student123', 'student'))
    
    # Добавляем демо-тест, если таблица tests пуста
    cursor.execute('SELECT COUNT(*) FROM tests')
    test_count = cursor.fetchone()[0]
    if test_count == 0:
        cursor.execute('INSERT INTO tests (title, description) VALUES (?, ?)',
                       ('Основы Python', 'Проверьте свои знания по языку программирования Python'))
        test_id = cursor.lastrowid  # Теперь lastrowid у курсора, а не у соединения
        
        demo_questions = [
            ('Что такое Python?', 'Змея', 'Язык программирования', 'Фреймворк', 'База данных', 'B'),
            ('Какой оператор выводит данные на экран?', 'input()', 'print()', 'output()', 'write()', 'B'),
            ('Как создать функцию в Python?', 'func my_func():', 'def my_func():', 'create my_func():', 'new my_func():', 'B'),
            ('Какой тип данных используется для хранения целых чисел?', 'str', 'float', 'int', 'bool', 'C'),
            ('Что делает оператор "=="?', 'Присваивание', 'Сравнение', 'Сложение', 'Умножение', 'B')
        ]
        
        for q in demo_questions:
            cursor.execute('''
                INSERT INTO questions (test_id, question_text, option_a, option_b, option_c, option_d, correct_answer)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (test_id, q[0], q[1], q[2], q[3], q[4], q[5]))
    
    conn.commit()
    conn.close()