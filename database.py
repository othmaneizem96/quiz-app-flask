import sqlite3

conn = sqlite3.connect('quiz.db')
cursor = conn.cursor()

# 1. Table 'users' (Inchangée)
cursor.execute('''
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT_NULL UNIQUE,
    password_hash TEXT NOT_NULL
)
''')

# 2. Table 'results' (Inchangée)
cursor.execute('''
CREATE TABLE IF NOT EXISTS results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject TEXT NOT NULL,
    grade_level INTEGER NOT NULL,
    difficulty_level TEXT NOT NULL,
    score INTEGER NOT NULL,
    total_questions INTEGER NOT NULL,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    user_id INTEGER NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users (id)
)
''')

# 3. Table 'user_answers' (Inchangée)
cursor.execute('''
CREATE TABLE IF NOT EXISTS user_answers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    result_id INTEGER NOT NULL,
    question_text TEXT NOT NULL,
    user_answer TEXT NOT NULL,
    correct_answer TEXT NOT NULL,
    is_correct BOOLEAN NOT NULL,
    FOREIGN KEY (result_id) REFERENCES results (id)
)
''')

# --- NOUVEAUTÉ : Tables pour les Badges ---

# 4. Table 'badges' (Liste de tous les badges possibles)
# 'id' est le code du badge (ex: 'math_10_correct')
# 'name' est le nom (ex: "Génie des Maths")
# 'description' explique comment l'obtenir
# 'icon' est l'icône Bootstrap (ex: 'bi-star-fill')
cursor.execute('''
CREATE TABLE IF NOT EXISTS badges (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT NOT NULL,
    icon TEXT NOT NULL,
    color TEXT NOT NULL
)
''')

# 5. Table 'user_badges' (Quels badges l'utilisateur a débloqués)
# 'user_id' et 'badge_id' forment une clé unique
cursor.execute('''
CREATE TABLE IF NOT EXISTS user_badges (
    user_id INTEGER NOT NULL,
    badge_id TEXT NOT NULL,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, badge_id),
    FOREIGN KEY (user_id) REFERENCES users (id),
    FOREIGN KEY (badge_id) REFERENCES badges (id)
)
''')

# --- NOUVEAUTÉ : Insérer les badges par défaut ---
# Nous ajoutons quelques badges pour commencer
default_badges = [
    ('math_genius', 'Génie des Maths', 'Obtenir un score parfait (10/10) en Maths.', 'bi-calculator-fill', 'text-primary'),
    ('french_master', 'Maître du Français', 'Obtenir un score parfait (10/10) en Français.', 'bi-translate', 'text-info'),
    ('arabic_scholar', 'Expert en Arabe', 'Obtenir un score parfait (10/10) en Arabe.', 'bi-book-half', 'text-success'),
    ('dictation_perfect', 'Plume d\'Or', 'Terminer une dictée sans aucune faute.', 'bi-pencil-square', 'text-warning'),
    ('first_quiz', 'Premiers Pas', 'Terminer votre tout premier quiz.', 'bi-play-circle-fill', 'text-secondary'),
    ('streaker', 'Sérieux', 'Terminer 5 quiz au total.', 'bi-trophy-fill', 'text-danger')
]

try:
    cursor.executemany('INSERT INTO badges (id, name, description, icon, color) VALUES (?, ?, ?, ?, ?)', default_badges)
    print("Badges par défaut insérés.")
except sqlite3.IntegrityError:
    print("Badges par défaut déjà insérés.")


print("Base de données 'quiz.db' (avec Gamification) est prête.")
conn.commit()
conn.close()
