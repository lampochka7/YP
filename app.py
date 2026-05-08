from flask import Flask, render_template, request, redirect, url_for, session, flash
from database import init_db, get_db
from functools import wraps

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-it-in-production'

# Инициализация базы данных при старте
init_db()

# Декоратор для проверки авторизации
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Пожалуйста, войдите в систему', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Декоратор для проверки прав преподавателя
def teacher_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'teacher':
            flash('Доступ запрещен. Требуются права преподавателя.', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

# Главная страница - список тестов
@app.route('/')
def index():
    db = get_db()
    tests = db.execute('SELECT * FROM tests ORDER BY id DESC').fetchall()
    db.close()
    return render_template('index.html', tests=tests)

# Страница входа
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        db = get_db()
        user = db.execute('SELECT * FROM users WHERE username = ? AND password = ?', 
                          (username, password)).fetchone()
        db.close()
        
        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            flash(f'Добро пожаловать, {username}!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Неверное имя пользователя или пароль', 'danger')
    
    return render_template('login.html')

# Выход из системы
@app.route('/logout')
def logout():
    session.clear()
    flash('Вы вышли из системы', 'info')
    return redirect(url_for('login'))

# Страница прохождения теста
@app.route('/test/<int:test_id>', methods=['GET', 'POST'])
def take_test(test_id):
    db = get_db()
    test = db.execute('SELECT * FROM tests WHERE id = ?', (test_id,)).fetchone()
    
    if not test:
        db.close()
        flash('Тест не найден', 'danger')
        return redirect(url_for('index'))
    
    questions = db.execute('SELECT * FROM questions WHERE test_id = ? ORDER BY id', 
                          (test_id,)).fetchall()
    
    if request.method == 'POST':
        score = 0
        total = len(questions)
        student_name = request.form.get('student_name', 'Аноним')
        
        for q in questions:
            user_answer = request.form.get(f'q{q["id"]}')
            if user_answer and user_answer == q['correct_answer']:
                score += 1
        
        # Сохраняем результат
        db.execute(
            'INSERT INTO results (student_name, test_id, score, total) VALUES (?, ?, ?, ?)',
            (student_name, test_id, score, total)
        )
        db.commit()
        
        result = {'score': score, 'total': total}
        db.close()
        return render_template('result.html', result=result)
    
    db.close()
    return render_template('test.html', test=test, questions=questions)

# Админ-панель создания тестов
@app.route('/admin', methods=['GET', 'POST'])
@login_required
@teacher_required
def admin():
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description', '')
        
        if not title:
            flash('Название теста обязательно', 'danger')
            return redirect(url_for('admin'))
        
        db = get_db()
        cursor = db.cursor()
        
        # Создаем тест
        cursor.execute('INSERT INTO tests (title, description) VALUES (?, ?)',
                       (title, description))
        test_id = cursor.lastrowid
        
        # Добавляем вопросы
        question_num = 1
        while True:
            question_text = request.form.get(f'question_{question_num}')
            if not question_text:
                break
                
            option_a = request.form.get(f'q{question_num}_a')
            option_b = request.form.get(f'q{question_num}_b')
            option_c = request.form.get(f'q{question_num}_c')
            option_d = request.form.get(f'q{question_num}_d')
            correct_answer = request.form.get(f'q{question_num}_correct')
            
            if all([question_text, option_a, option_b, option_c, option_d, correct_answer]):
                cursor.execute('''
                    INSERT INTO questions (test_id, question_text, option_a, option_b, option_c, option_d, correct_answer)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (test_id, question_text, option_a, option_b, option_c, option_d, correct_answer))
            
            question_num += 1
        
        db.commit()
        db.close()
        
        flash('Тест успешно создан!', 'success')
        return redirect(url_for('index'))
    
    return render_template('admin.html')

# Страница статистики
@app.route('/statistics')
@login_required
@teacher_required
def statistics():
    db = get_db()
    results = db.execute('''
        SELECT r.*, t.title as test_title 
        FROM results r
        JOIN tests t ON r.test_id = t.id
        ORDER BY r.date DESC
    ''').fetchall()
    
    # Преобразуем результаты в список словарей с процентами
    results_list = []
    for result in results:
        result_dict = {
            'id': result['id'],
            'student_name': result['student_name'],
            'test_id': result['test_id'],
            'test_title': result['test_title'],
            'score': result['score'],
            'total': result['total'],
            'date': result['date'],
            'percentage': (result['score'] / result['total'] * 100) if result['total'] > 0 else 0
        }
        results_list.append(result_dict)
    
    db.close()
    return render_template('statistics.html', results=results_list)

if __name__ == '__main__':
    app.run(debug=True)