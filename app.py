# Fichier: app.py
# VERSION MISE À JOUR (Correction du chemin de la BDD pour PythonAnywhere)

import sqlite3
import random
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort, jsonify
from fractions import Fraction
import difflib
from datetime import datetime
import os # <-- NOUVEL IMPORT

# --- Imports pour Connexion ---
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Length, EqualTo, ValidationError
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user

# --- NOUVEAU : Définition du chemin absolu de la BDD ---
# 'app.root_path' est le dossier où se trouve app.py (ex: /home/othmane96/quiz-app-flask)
APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(APP_DIR, 'quiz.db') # Chemin complet vers quiz.db
# --- FIN NOUVEAU ---

# --- Initialisation ---
app = Flask(__name__)
app.secret_key = 'votre_cle_secrete_plus_complexe_encore'

# --- NOUVELLE FONCTION : Initialisation de la BDD (Corrigée) ---
def init_db():
    """Initialise la base de données et insère les badges si nécessaire."""
    # Utilise le chemin absolu
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    print("Vérification des tables de la base de données...")

    cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT_NULL UNIQUE,
        password_hash TEXT NOT_NULL
    )
    ''')
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS results (
        id INTEGER PRIMARY KEY AUTOINCREMENT, subject TEXT NOT NULL,
        grade_level INTEGER NOT NULL, difficulty_level TEXT NOT NULL,
        score INTEGER NOT NULL, total_questions INTEGER NOT NULL,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        user_id INTEGER NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users (id)
    )
    ''')
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS user_answers (
        id INTEGER PRIMARY KEY AUTOINCREMENT, result_id INTEGER NOT NULL,
        question_text TEXT NOT NULL, user_answer TEXT NOT NULL,
        correct_answer TEXT NOT NULL, is_correct BOOLEAN NOT NULL,
        FOREIGN KEY (result_id) REFERENCES results (id)
    )
    ''')
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS badges (
        id TEXT PRIMARY KEY, name TEXT NOT NULL, description TEXT NOT NULL,
        icon TEXT NOT NULL, color TEXT NOT NULL
    )
    ''')
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS user_badges (
        user_id INTEGER NOT NULL, badge_id TEXT NOT NULL,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (user_id, badge_id),
        FOREIGN KEY (user_id) REFERENCES users (id),
        FOREIGN KEY (badge_id) REFERENCES badges (id)
    )
    ''')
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
        print("Badges par défaut déjà présents.")

    conn.commit()
    conn.close()
    print("Base de données initialisée.")
# --- FIN NOUVELLE FONCTION ---

# --- NOUVEL APPEL : Lancer l'initialisation de la BDD ---
init_db()

# --- Configuration de Flask-Login ---
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
# ... (le reste de app.py est inchangé) ...

# --- Modèle Utilisateur ---
class User(UserMixin):
# ... (le code reste inchangé) ...
    def __init__(self, id, username):
        self.id = id
        self.username = username

@login_manager.user_loader
def load_user(user_id):
# ... (le code reste inchangé) ...
    conn = get_db_connection()
    user_row = conn.execute('SELECT * FROM users WHERE id = ?', (int(user_id),)).fetchone()
    conn.close()
    if user_row:
        return User(user_row['id'], user_row['username'])
    return None

# --- Formulaires (WTF) ---
class RegisterForm(FlaskForm):
# ... (le code reste inchangé) ...
    username = StringField('Nom d\'utilisateur', validators=[DataRequired(), Length(min=4, max=25)])
    password = PasswordField('Mot de passe', validators=[DataRequired(), Length(min=6)])
    password_confirm = PasswordField('Confirmer le mot de passe', validators=[DataRequired(), EqualTo('password', message='Les mots de passe ne correspondent pas.')])
    submit = SubmitField('Créer un compte')
    def validate_username(self, username):
        conn = get_db_connection()
        user_row = conn.execute('SELECT * FROM users WHERE username = ?', (username.data,)).fetchone()
        conn.close()
        if user_row:
            raise ValidationError('Ce nom d\'utilisateur est déjà pris.')

class LoginForm(FlaskForm):
# ... (le code reste inchangé) ...
    username = StringField('Nom d\'utilisateur', validators=[DataRequired()])
    password = PasswordField('Mot de passe', validators=[DataRequired()])
    submit = SubmitField('Se connecter')

# --- (Module 1A: Générateurs Maths) ---
TOTAL_QUESTIONS_MATH = 10
# ... (Toutes les fonctions gen_... restent ici, inchangées)
def gen_4_plus_moins_entier():
    n1 = random.randint(10, 100); n2 = random.randint(1, 50); op = random.choice(['+', '-'])
    if op == '-' and n1 < n2: n1, n2 = n2, n1
    r = n1 + n2 if op == '+' else n1 - n2; q = f"{n1} {op} {n2} = ?"; return q, str(r), 'entier'
def gen_4_multiplication_table():
    n1 = random.randint(2, 9); n2 = random.randint(2, 9); r = n1 * n2; q = f"{n1} x {n2} = ?"; return q, str(r), 'entier'
def gen_4_division_simple():
    r = random.randint(2, 9); n2 = random.randint(2, 9); n1 = r * n2; q = f"{n1} ÷ {n2} = ?"; return q, str(r), 'entier'
def gen_5_plus_moins_decimal_simple():
    n1 = round(random.uniform(5.0, 50.0), 1); n2 = round(random.uniform(1.0, 20.0), 1); op = random.choice(['+', '-'])
    if op == '-' and n1 < n2: n1, n2 = n2, n1
    r = round(n1 + n2 if op == '+' else n1 - n2, 1); q = f"{n1} {op} {n2} = ?"; return q, str(r), 'decimal'
def gen_5_multi_decimal_entier():
    n1 = round(random.uniform(2.0, 10.0), 1); n2 = random.randint(2, 9); r = round(n1 * n2, 1); q = f"{n1} x {n2} = ?"; return q, str(r), 'decimal'
def gen_5_div_decimal_entier():
    n2 = random.choice([2, 4, 5, 10]); n1 = round(random.uniform(10.0, 50.0), 1); n1 = round(int(n1 * 10) / 10, 1)
    r = round(n1 / n2, 2); q = f"{n1} ÷ {n2} = ?"; return q, str(r), 'decimal'
def gen_6_plus_moins_fraction_simple():
    d = random.choice([4, 5, 8, 10]); n1 = random.randint(1, d - 1); n2 = random.randint(1, d - n1)
    f1 = Fraction(n1, d); f2 = Fraction(n2, d); op = random.choice(['+', '-'])
    if op == '-' and f1 < f2: f1, f2 = f2, f1
    r = f1 + f2 if op == '+' else f1 - f2; q = f"Calcule : {f1} {op} {f2} = ? (réponds 'a/b')"; return q, str(r), 'fraction'
def gen_6_multi_decimal():
    n1 = round(random.uniform(2.0, 15.0), 1); n2 = round(random.uniform(2.0, 9.0), 1); r = round(n1 * n2, 2)
    q = f"Calcule : {n1} x {n2} = ?"; return q, str(r), 'decimal'
def gen_6_plus_fraction_diff():
    f1 = Fraction(random.randint(1, 3), random.choice([2, 4])); f2 = Fraction(random.randint(1, 4), random.choice([3, 5]))
    r = f1 + f2; q = f"Calcule : {f1} + {f2} = ? (réponds 'a/b')"; return q, str(r), 'fraction'
def gen_6_probleme():
    t = random.choice(['achat', 'vitesse', 'pourcentage', 'aire'])
    if t == 'achat':
        p = random.randint(5, 20); qte = random.randint(3, 8); r = p * qte
        qst = f"Problème : Ahmed achète {qte} livres à {p} DH chacun. Combien paie-t-il ?"
    elif t == 'vitesse':
        d = random.choice([120, 180, 240]); tp = random.choice([2, 3, 4]); r = d // tp
        qst = f"Problème : Une voiture parcourt {d} km en {tp} heures. Quelle est sa vitesse moyenne (km/h) ?"
    elif t == 'pourcentage':
        p = random.choice([10, 20, 25, 50]); tot = random.choice([100, 200, 500, 1000]); r = int(tot * (p / 100))
        qst = f"Problème : Calcule {p}% de {tot}."
    else:
        l = random.randint(5, 10); w = random.randint(3, 8); r = l * w
        qst = f"Problème : Un champ rectangulaire mesure {l}m de long et {w}m de large. Quelle est son aire (m²) ?"
    return qst, str(r), 'entier'
question_pools_maths = {
    4: { 'facile': [gen_4_plus_moins_entier], 'moyen':  [gen_4_multiplication_table, gen_4_plus_moins_entier], 'difficile': [gen_4_multiplication_table, gen_4_division_simple] },
    5: { 'facile': [gen_5_plus_moins_decimal_simple], 'moyen':  [gen_5_multi_decimal_entier, gen_5_plus_moins_decimal_simple], 'difficile': [gen_5_multi_decimal_entier, gen_5_div_decimal_entier] },
    6: { 'facile': [gen_6_plus_moins_fraction_simple, gen_5_plus_moins_decimal_simple], 'moyen':  [gen_6_multi_decimal, gen_6_plus_fraction_diff], 'difficile': [gen_6_probleme, gen_6_multi_decimal, gen_6_plus_fraction_diff] }
}
def generer_probleme_maths(grade, difficulty):
    try: pool = question_pools_maths[grade][difficulty]; generator_func = random.choice(pool); return generator_func()
    except KeyError: return gen_4_plus_moins_entier()

# --- (Module 1B: Français Algorithmique ÉTENDU) ---
VERBES_G1 = ['parler', 'chanter', 'jouer', 'manger', 'commencer', 'aimer', 'chercher', 'trouver',
             'marcher', 'penser', 'regarder', 'donner', 'laver', 'danser', 'sauter', 'travailler', 'écouter']
VERBES_G2 = ['finir', 'choisir', 'grandir', 'rougir', 'obéir', 'réfléchir', 'bâtir', 'nourrir', 'punir', 'applaudir']
PRONOMS = ['je', 'tu', 'il', 'nous', 'vous', 'ils']
TERMINAISONS = {
    'Présent': {'G1': {'je': 'e', 'tu': 'es', 'il': 'e', 'nous': 'ons', 'vous': 'ez', 'ils': 'ent'}, 'G2': {'je': 'is', 'tu': 'is', 'il': 'it', 'nous': 'issons', 'vous': 'issez', 'ils': 'issent'}},
    'Imparfait': {'G1': {'je': 'ais', 'tu': 'ais', 'il': 'ait', 'nous': 'ions', 'vous': 'iez', 'ils': 'aient'}, 'G2': {'je': 'issais', 'tu': 'issais', 'il': 'issait', 'nous': 'issions', 'vous': 'issiez', 'ils': 'issaient'}},
    'Futur Simple': {'G1': {'je': 'erai', 'tu': 'eras', 'il': 'era', 'nous': 'erons', 'vous': 'erez', 'ils': 'eront'}, 'G2': {'je': 'irai', 'tu': 'iras', 'il': 'ira', 'nous': 'irons', 'vous': 'irez', 'ils': 'iront'}}
}
VERBES_IRREGULIERS = {
    'être': {'Présent': {'je': 'suis', 'tu': 'es', 'il': 'est', 'nous': 'sommes', 'vous': 'êtes', 'ils': 'sont'}, 'Imparfait': {'je': 'étais', 'tu': 'étais', 'il': 'était', 'nous': 'étions', 'vous': 'étiez', 'ils': 'étaient'}, 'Futur Simple': {'je': 'serai', 'tu': 'seras', 'il': 'sera', 'nous': 'serons', 'vous': 'serez', 'ils': 'seront'}},
    'avoir': {'Présent': {'je': 'ai', 'tu': 'as', 'il': 'a', 'nous': 'avons', 'vous': 'avez', 'ils': 'ont'}, 'Imparfait': {'je': 'avais', 'tu': 'avais', 'il': 'avait', 'nous': 'avions', 'vous': 'aviez', 'ils': 'avaient'}, 'Futur Simple': {'je': 'aurai', 'tu': 'auras', 'il': 'aura', 'nous': 'aurons', 'vous': 'aurez', 'ils': 'auront'}},
    'aller': {'Présent': {'je': 'vais', 'tu': 'vas', 'il': 'va', 'nous': 'allons', 'vous': 'allez', 'ils': 'vont'}, 'Imparfait': {'je': 'allais', 'tu': 'allais', 'il': 'allait', 'nous': 'allions', 'vous': 'alliez', 'ils': 'allaient'}, 'Futur Simple': {'je': 'irai', 'tu': 'iras', 'il': 'ira', 'nous': 'irons', 'vous': 'irez', 'ils': 'iront'}},
    'faire': {'Présent': {'je': 'fais', 'tu': 'fais', 'il': 'fait', 'nous': 'faisons', 'vous': 'faites', 'ils': 'font'}, 'Futur Simple': {'je': 'ferai', 'tu': 'feras', 'il': 'fera', 'nous': 'ferons', 'vous': 'ferez', 'ils': 'feront'}},
    'venir': {'Présent': {'je': 'viens', 'tu': 'viens', 'il': 'vient', 'nous': 'venons', 'vous': 'venez', 'ils': 'viennent'}, 'Futur Simple': {'je': 'viendrai', 'tu': 'viendras', 'il': 'viendra', 'nous': 'viendrons', 'vous': 'viendrez', 'ils': 'viendront'}},
    'pouvoir': {'Présent': {'je': 'peux', 'tu': 'peux', 'il': 'peut', 'nous': 'pouvons', 'vous': 'pouvez', 'ils': 'peuvent'}, 'Imparfait': {'je': 'pouvais', 'tu': 'pouvais', 'il': 'pouvait', 'nous': 'pouvions', 'vous': 'pouviez', 'ils': 'pouvaient'}, 'Futur Simple': {'je': 'pourrai', 'tu': 'pourras', 'il': 'pourra', 'nous': 'pourrons', 'vous': 'pourrez', 'ils': 'pourront'}},
    'vouloir': {'Présent': {'je': 'veux', 'tu': 'veux', 'il': 'veut', 'nous': 'voulons', 'vous': 'voulez', 'ils': 'veulent'}, 'Imparfait': {'je': 'voulais', 'tu': 'voulais', 'il': 'voulait', 'nous': 'voulions', 'vous': 'vouliez', 'ils': 'voulaient'}, 'Futur Simple': {'je': 'voudrai', 'tu': 'voudras', 'il': 'voudra', 'nous': 'voudrons', 'vous': 'voudrez', 'ils': 'voudront'}}
}
def generer_probleme_francais(grade, difficulty):
    temps_pool = ['Présent']; verbes_pool = VERBES_G1 + ['être', 'avoir']
    if grade >= 5: temps_pool.extend(['Imparfait', 'Futur Simple']); verbes_pool.extend(VERBES_G2 + ['aller', 'faire', 'venir'])
    if grade >= 6: verbes_pool.extend(['pouvoir', 'vouloir'])
    if difficulty == 'facile': temps_pool = ['Présent']; verbes_pool = VERBES_G1 + ['être', 'avoir']
    elif difficulty == 'moyen': temps_pool = ['Présent', 'Imparfait']; verbes_pool = VERBES_G1 + VERBES_G2 + ['être', 'avoir', 'aller']
    else: temps_pool = ['Présent', 'Imparfait', 'Futur Simple']; verbes_pool = VERBES_G1 + VERBES_G2 + list(VERBES_IRREGULIERS.keys())
    temps = random.choice(temps_pool); verbe = random.choice(verbes_pool); pronom = random.choice(PRONOMS); pronom_affiché = pronom
    if pronom == 'je' and verbe[0] in 'aeiouh': pronom = 'j\''; pronom_affiché = 'j\''
    reponse = ""
    if verbe in VERBES_IRREGULIERS:
        if temps in VERBES_IRREGULIERS[verbe]:
            reponse = VERBES_IRREGULIERS[verbe][temps].get(pronom)
            if pronom == 'j\'': reponse = VERBES_IRREGULIERS[verbe][temps].get('je')
    elif verbe in VERBES_G1:
        racine = verbe[:-2]; terminaison = TERMINAISONS[temps]['G1'][pronom]
        if verbe.endswith('ger') and pronom == 'nous' and temps == 'Présent': racine += 'e'
        reponse = racine + terminaison
    elif verbe in VERBES_G2:
        racine = verbe[:-2]; terminaison = TERMINAISONS[temps]['G2'][pronom]
        reponse = racine + terminaison
    if not reponse: return generer_probleme_francais(4, 'facile')
    question_text = f"Conjugue le verbe '{verbe}' au '{temps}' avec '{pronom_affiché}'."; return question_text, reponse, 'texte'

# --- (Module 1C: Arabe (Corrigé et Étendu) ---
arabic_questions = {
    4: [
        ('التراكيب', 'ما نوع هذه الجملة؟ "الجو صحو."', 'جملة اسمية'),
        ('التراكيب', 'ما نوع هذه الجملة؟ "يقرأ التلميذ القصة."', 'جملة فعلية'),
        ('التراكيب', 'أعرب (الجوُّ) في: "الجوُّ صحوٌ"', 'مبتدأ مرفوع'),
        ('التراكيب', 'أعرب (التلميذُ) في: "يقرأ التلميذُ"', 'فاعل مرفوع'),
        ('التراكيب', 'ما نوع الكلمة: (مدرسة)؟', 'اسم'),
        ('التراكيب', 'ما نوع الكلمة: (في)؟', 'حرف'),
        ('التراكيب', 'ما نوع الكلمة: (خرج)؟', 'فعل'),
        ('الصرف', 'صنف الفعل: (لعب)', 'صحيح سالم'),
        ('الصرف', 'صنف الفعل: (وجد)', 'معتل مثال'),
        ('الصرف', 'صنف الفعل: (قال)', 'معتل أجوف'),
        ('الصرف', 'صنف الفعل: (رمى)', 'معتل ناقص'),
        ('الصرف', 'صنف الفعل: (أكل)', 'صحيح مهموز'),
        ('الصرف', 'صنف الفعل: (مدّ)', 'صحيح مضعف'),
        ('الصرف', 'حول إلى المثنى: (ولد)', 'ولدان'),
        ('الصرف', 'حول إلى الجمع: (مهندس)', 'مهندسون'),
        ('الإملاء', 'اختر الإجابة الصحيحة: (سأل أو سال)', 'سأل'),
        ('الإملاء', 'أكمل بالهمزة المناسبة: (مسـ...ـؤول)', 'مسؤول'),
        ('الإملاء', 'أكمل بالهمزة المناسبة: (ر...س)', 'رأس'),
        ('الإملاء', 'أكمل بالتاء المناسبة: (بنـ...ـت)', 'بنت'),
    ],
    5: [
        ('الصرف', 'حول إلى المضارع: (هو كتب)', 'يكتب'),
        ('الصرف', 'حول إلى الأمر: (أنت كتبت)', 'اكتب'),
        ('الصرف', 'حول إلى الماضي: (هم يلعبون)', 'لعبوا'),
        ('الصرف', 'حول إلى المثنى: (جاء المعلمُ)', 'جاء المعلمان'),
        ('الصرف', 'حول إلى جمع المذكر: (جاء المعلمُ)', 'جاء المعلمون'),
        ('الصرف', 'حول إلى جمع المؤنث: (جاءت المعلمةُ)', 'جاءت المعلماتُ'),
        ('التراكيب', 'أعرب (الولدُ) في الجملة: "جاء الولدُ"', 'فاعل مرفوع'),
        ('التراكيب', 'أعرب (القصةَ) في الجملة: "قرأ الولدُ القصةَ"', 'مفعول به منصوب'),
        ('التراكيب', 'ما هو نوع الخبر في: "الحديقة أزهارها متفتحة"', 'جملة اسمية'),
        ('التراكيب', 'ما هو نوع الخبر في: "العصفور فوق الشجرة"', 'شبه جملة'),
        ('التراكيب', 'حدد الفعل اللازم: "نام الطفلُ"', 'نام'),
        ('التراكيب', 'حدد الفعل المتعدي: "أكل الولدُ التفاحةَ"', 'أكل'),
        ('التراكيب', 'أدخل (لم) على الجملة: "يسافرُ خالدٌ"', 'لم يسافرْ خالدٌ'),
        ('التراكيب', 'أدخل (لن) على الجملة: "يسافرُ خالدٌ"', 'لن يسافرَ خالدٌ'),
        ('الإملاء', 'أكمل بالهمزة المناسبة: (مـ...ـمن)', 'مؤمن'),
        ('الإملاء', 'أكمل بالتاء المناسبة: (ذهبـ...ـتْ)', 'ذهبتْ'),
        ('الإملاء', 'أكمل بالتاء المناسبة: (مدرسـ...ـة)', 'مدرسة'),
        ('الإملاء', 'اختر الإجابة الصحيحة: (بئر أو بير)', 'بئر'),
        ('الإملاء', 'أكمل بالألف المناسبة (ا أو ى): (دعا)', 'دعا'),
        ('الإملاء', 'أكمل بالألف المناسبة (ا أو ى): (رمى)', 'رمى'),
    ],
    6: [
        ('التراكيب', 'أدخل (إن) على الجملة: "القمرُ منيرٌ"', 'إن القمرَ منيرٌ'),
        ('التراكيب', 'أدخل (كان) على الجملة: "القمرُ منيرٌ"', 'كان القمرُ منيراً'),
        ('التراكيب', 'أدخل (صار) على الجملة: "الجوُّ باردٌ"', 'صار الجوُّ بارداً'),
        ('التراكيب', 'أعرب (المسلمون) في: "صلى المسلمون"', 'فاعل مرفوع بالواو'),
        ('التراكيب', 'أعرب (المعلمين) في: "رأيت المعلمين"', 'مفعول به منصوب بالياء'),
        ('التراكيب', 'استخرج جمع المؤنث السالم: "المعلماتُ مجتهداتٌ"', 'المعلماتُ'),
        ('التراكيب', 'ما هو إعراب (أخاك) في: "رأيتُ أخاك"', 'مفعول به منصوب بالألف'),
        ('التراكيب', 'استخرج التمييز: "اشتريتُ كيلوغراماً لحماً"', 'لحماً'),
        ('التراكيب', 'استخرج الحال: "جاء الولدُ ضاحكاً"', 'ضاحكاً'),
        ('الصرف', 'ما هو اسم الفاعل من الفعل (كتب)؟', 'كاتب'),
        ('الصرف', 'ما هو اسم المفعول من الفعل (شرب)؟', 'مشروب'),
        ('الصرف', 'صغ اسم الزمان من (وعد):', 'موعد'),
        ('الصرف', 'صغ اسم المكان من (لعب):', 'ملعب'),
        ('الصرف', 'صغ اسم الآلة من (فتح):', 'مفتاح'),
        ('الصرف', 'صغ اسم الآلة من (طحن):', 'مطحنة'),
        ('الصرف', 'صغ اسم التفضيل من (عظُم):', 'أعظم'),
        ('الإملاء', 'أكمل بالهمزة المناسبة: (سمـ...ـاء)', 'سماء'),
        ('الإملاء', 'أكمل بالهمزة المناسبة: (ضـ...ـوء)', 'ضوء'),
        ('الإملاء', 'لماذا كتبت الهمزة على الياء في (شاطِئ)؟', 'لأن ما قبلها مكسور'),
        ('الإмلاء', 'أكمل بابن أو بن: "عمر ... الخطاب"', 'بن'),
        ('الإмلاء', 'أكمل بابن أو بن: "... بطوطة رحالة"', 'ابن'),
    ]
}
def generer_probleme_arabe(grade, difficulty):
    questions_pool = []
    if grade >= 4: questions_pool.extend(arabic_questions[4])
    if grade >= 5: questions_pool.extend(arabic_questions[5])
    if grade >= 6: questions_pool.extend(arabic_questions[6])
    if not questions_pool: questions_pool = arabic_questions[4]
    if difficulty == 'facile': questions_pool = arabic_questions.get(grade, arabic_questions[4])
    elif difficulty == 'moyen': questions_pool.extend(arabic_questions.get(grade - 1, []))
    categorie, question, reponse = random.choice(questions_pool)
    question_text = f"({categorie}) - {question}"; return question_text, reponse, 'texte_arabe'

# --- (Module 2: Données Dictée ÉTENDUES) ---
dictations = {
    4: ["Le chat dort sur le lit.", "La petite fille mange une pomme.", "Le soleil brille aujourd'hui.", "Mon chien joue avec une balle.", "J'ai un cartable bleu.", "La lune est ronde et blanche.", "Papa lit une histoire."],
    5: ["Mon frère va à l'école chaque matin.", "Les oiseaux chantent joyeusement dans les arbres.", "Nous aimons jouer au ballon dans le parc.", "Le boulanger prépare du bon pain.", "Cette histoire est très intéressante.", "L'hiver, il porte un manteau chaud.", "La voiture rouge roule vite."],
    6: ["Hier, nous avons visité un château magnifique près de la rivière.", "Où as-tu mis les clés de la voiture ?", "L'électricité est essentielle pour la vie moderne.", "Le voyageur est fatigué après sa longue marche.", "Quel temps fait-il ? J'espère qu'il fera beau.", "Le médecin examine le patient avec attention.", "Les agriculteurs travaillent dur dans les champs."]
}

# --- (Module 2: Analyseur Dictée Inchangé) ---
def analyser_dictee(correct_sentence, user_sentence):
    correct_words = correct_sentence.strip().split(); user_words = user_sentence.strip().split()
    if not user_words: return len(correct_words), "<span style='color: red;'>Vous n'avez rien écrit.</span> La phrase correcte était : " + correct_sentence
    matcher = difflib.SequenceMatcher(None, correct_words, user_words); opcodes = matcher.get_opcodes(); feedback_parts = []; error_count = 0
    for tag, i1, i2, j1, j2 in opcodes:
        correct_segment = correct_words[i1:i2]; user_segment = user_words[j1:j2]
        if tag == 'equal': feedback_parts.append(" ".join(correct_segment))
        elif tag == 'replace':
            error_count += max(len(correct_segment), len(user_segment))
            correct_html = f"<span style='color: green; text-decoration: line-through;'>{' '.join(correct_segment)}</span>" if correct_segment else ""
            user_html = f"<span style='color: red; font-weight: bold;'>{' '.join(user_segment)}</span>" if user_segment else ""
            feedback_parts.append(f"{correct_html} {user_html}")
        elif tag == 'delete':
            error_count += len(correct_segment); feedback_parts.append(f"<span style='color: green; text-decoration: line-through;'>{' '.join(correct_segment)}</span>")
        elif tag == 'insert':
            error_count += len(user_segment); feedback_parts.append(f"<span style='color: red; font-weight: bold;'>{' '.join(user_segment)}</span>")
    feedback_html = " ".join(feedback_parts)
    if error_count == 0: message_prefix = "✅ Parfait ! Votre phrase :"
    elif error_count == 1: message_prefix = f"🔍 Presque ! Il y a {error_count} erreur. Votre phrase :"
    else: message_prefix = f"❌ Il y a {error_count} erreurs. Votre phrase :"
    return error_count, f"{message_prefix}<br><br><div style='border: 1px solid #eee; padding: 10px; background-color: #f9f9f9;'>{feedback_html}</div>"

# --- (Module 3: Données Mémorisateur Inchangées) ---
memorization_texts = { 'Al-Fatiha': ["بِسْمِ اللَّهِ الرَّحْمَنِ الرَّحِيمِ", "الْحَمْدُ لِلَّهِ رَبِّ الْعَالَمِينَ", "الرَّحْمَنِ الرَّحِيمِ", "مَالِكِ يَوْمِ الدِّينِ", "إِيَّاكَ نَعْبُدُ وَإِيَّاكَ نَسْتَعِينُ", "اهْدِنَا الصِّرَاطَ الْمُسْتَقِيمَ", "صِرَاطَ الَّذِينَ أَنْعَمْتَ عَلَيْهِمْ غَيْرِ الْمَغْضُوبِ عَلَيْهِمْ وَلَا الضَّالِّينَ"] }

# --- (Connexion BDD Inchangée) ---
def get_db_connection():
    # Utilise le chemin absolu
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# --- (Logique de Gamification - Inchangée) ---
def check_and_award_badges(user_id, quiz_result):
    conn = get_db_connection()
    try:
        user_badges_raw = conn.execute('SELECT badge_id FROM user_badges WHERE user_id = ?', (user_id,)).fetchall()
        user_badges = {row['badge_id'] for row in user_badges_raw}
        new_badges_won = []
        if 'first_quiz' not in user_badges:
            conn.execute('INSERT INTO user_badges (user_id, badge_id) VALUES (?, ?)', (user_id, 'first_quiz'))
            new_badges_won.append('first_quiz'); user_badges.add('first_quiz')
        is_perfect_score = (quiz_result['score'] == quiz_result['total_questions'])
        if is_perfect_score:
            subject = quiz_result['subject']
            if subject == 'Maths Mixte' and 'math_genius' not in user_badges:
                conn.execute('INSERT INTO user_badges (user_id, badge_id) VALUES (?, ?)', (user_id, 'math_genius')); new_badges_won.append('math_genius')
            elif subject == 'Français Conjugaison' and 'french_master' not in user_badges:
                conn.execute('INSERT INTO user_badges (user_id, badge_id) VALUES (?, ?)', (user_id, 'french_master')); new_badges_won.append('french_master')
            elif subject == 'Arabe Grammaire' and 'arabic_scholar' not in user_badges:
                conn.execute('INSERT INTO user_badges (user_id, badge_id) VALUES (?, ?)', (user_id, 'arabic_scholar')); new_badges_won.append('arabic_scholar')
            elif subject == 'Dictée Français' and 'dictation_perfect' not in user_badges:
                conn.execute('INSERT INTO user_badges (user_id, badge_id) VALUES (?, ?)', (user_id, 'dictation_perfect')); new_badges_won.append('dictation_perfect')
        if 'streaker' not in user_badges:
            total_quiz_count = conn.execute('SELECT COUNT(id) FROM results WHERE user_id = ?', (user_id,)).fetchone()[0]
            if total_quiz_count >= 5:
                conn.execute('INSERT INTO user_badges (user_id, badge_id) VALUES (?, ?)', (user_id, 'streaker')); new_badges_won.append('streaker')
        conn.commit()
    except Exception as e:
        print(f"Erreur BDD (badges) : {e}"); conn.rollback()
    finally:
        conn.close()
    return new_badges_won
def get_badge_details(badge_ids):
    if not badge_ids: return []
    conn = get_db_connection(); badges = []
    try:
        placeholders = ','.join('?' for _ in badge_ids)
        query = f'SELECT * FROM badges WHERE id IN ({placeholders})'
        badges = conn.execute(query, badge_ids).fetchall()
    except Exception as e: print(f"Erreur BDD (get_badge_details): {e}")
    finally: conn.close()
    return badges

# --- (Routes d'Authentification Inchangées) ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated: return redirect(url_for('accueil'))
    form = LoginForm()
    if form.validate_on_submit():
        conn = get_db_connection()
        user_row = conn.execute('SELECT * FROM users WHERE username = ?', (form.username.data,)).fetchone()
        conn.close()
        if user_row and check_password_hash(user_row['password_hash'], form.password.data):
            user_obj = User(user_row['id'], user_row['username'])
            login_user(user_obj)
            return redirect(url_for('accueil'))
        else:
            flash('Nom d\'utilisateur ou mot de passe incorrect.', 'danger')
    return render_template('login.html', form=form)
@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated: return redirect(url_for('accueil'))
    form = RegisterForm()
    if form.validate_on_submit():
        hashed_password = generate_password_hash(form.password.data)
        conn = get_db_connection()
        try:
            conn.execute('INSERT INTO users (username, password_hash) VALUES (?, ?)', (form.username.data, hashed_password))
            conn.commit()
        except sqlite3.IntegrityError:
             conn.close(); flash('Ce nom d\'utilisateur est déjà pris.', 'danger')
             return render_template('register.html', form=form)
        finally: conn.close()
        flash('Compte créé avec succès ! Vous pouvez vous connecter.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html', form=form)
@app.route('/logout')
@login_required
def logout():
    logout_user(); flash('Vous avez été déconnecté.', 'success'); return redirect(url_for('login'))

# --- (Route Profil Inchangée) ---
@app.route('/profile')
@login_required
def profile():
    conn = get_db_connection()
    try:
        user_badges = conn.execute('''
            SELECT b.id, b.name, b.description, b.icon, b.color, ub.timestamp
            FROM user_badges ub JOIN badges b ON ub.badge_id = b.id
            WHERE ub.user_id = ? ORDER BY ub.timestamp DESC
        ''', (current_user.id,)).fetchall()
        all_badges = conn.execute('SELECT * FROM badges').fetchall()
        user_badge_ids = {b['id'] for b in user_badges}
        locked_badges = [b for b in all_badges if b['id'] not in user_badge_ids]
    except Exception as e:
        print(f"Erreur BDD (profile): {e}"); user_badges = []; locked_badges = []
    finally:
        conn.close()
    return render_template('profile.html', user_badges=user_badges, locked_badges=locked_badges)

# --- NOUVEAU : Route Accueil (Dynamique) ---
@app.route('/')
@login_required
def accueil():
    """Affiche le tableau de bord dynamique."""
    conn = get_db_connection()
    stats = {
        'total_badges': 0,
        'avg_maths_score': 0,
        'last_quiz_subject': 'Aucun'
    }

    try:
        # 1. Compter les badges
        stats['total_badges'] = conn.execute('SELECT COUNT(badge_id) FROM user_badges WHERE user_id = ?', (current_user.id,)).fetchone()[0]

        # 2. Calculer le score moyen en Maths
        maths_scores = conn.execute(
            'SELECT score, total_questions FROM results WHERE user_id = ? AND subject = ?',
            (current_user.id, 'Maths Mixte')
        ).fetchall()

        if maths_scores:
            total_percent = 0
            for row in maths_scores:
                if row['total_questions'] > 0:
                    total_percent += (row['score'] / row['total_questions']) * 100
            stats['avg_maths_score'] = round(total_percent / len(maths_scores))

        # 3. Trouver la dernière activité
        last_activity = conn.execute(
            'SELECT subject FROM results WHERE user_id = ? ORDER BY timestamp DESC LIMIT 1',
            (current_user.id,)
        ).fetchone()

        if last_activity:
            stats['last_quiz_subject'] = last_activity['subject']

    except Exception as e:
        print(f"Erreur BDD (accueil): {e}")
    finally:
        conn.close()

    return render_template('accueil.html', stats=stats)


# --- (Routes de Démarrage Inchangées) ---
def start_quiz_session(quiz_type, grade, difficulty):
    session['quiz_type'] = quiz_type
    session['grade'] = int(grade)
    session['difficulty'] = difficulty
    session['score'] = 0
    session['question_number'] = 1
    session['quiz_answers_log'] = []
    return redirect(url_for('question'))
@app.route('/start_math')
@login_required
def start_math_quiz():
    grade = request.args.get('grade', '4'); difficulty = request.args.get('difficulty', 'facile')
    if grade not in ['4', '5', '6'] or difficulty not in ['facile', 'moyen', 'difficile']: return redirect(url_for('accueil'))
    return start_quiz_session('maths', grade, difficulty)
@app.route('/start_french')
@login_required
def start_french_quiz():
    grade = request.args.get('grade', '4'); difficulty = request.args.get('difficulty', 'facile')
    if grade not in ['4', '5', '6'] or difficulty not in ['facile', 'moyen', 'difficile']: return redirect(url_for('accueil'))
    return start_quiz_session('francais', grade, difficulty)
@app.route('/start_arabic')
@login_required
def start_arabic_quiz():
    grade = request.args.get('grade', '4'); difficulty = request.args.get('difficulty', 'facile')
    if grade not in ['4', '5', '6'] or difficulty not in ['facile', 'moyen', 'difficile']: return redirect(url_for('accueil'))
    return start_quiz_session('arabe', grade, difficulty)
@app.route('/start_dictation')
@login_required
def start_dictation():
    grade = int(request.args.get('grade', 4));
    if grade not in [4, 5, 6]: grade = 4
    session['quiz_type'] = 'dictation'; session['dictation_grade'] = grade
    session['dictation_index'] = 0; session['dictation_score'] = 0
    session['quiz_answers_log'] = []
    return redirect(url_for('question'))
@app.route('/memorizer_start')
@login_required
def memorizer_start():
    text_key = 'Al-Fatiha'; session['quiz_type'] = 'memorizer'
    session['memorizer_text_key'] = text_key; session['memorizer_lines'] = memorization_texts[text_key]
    session['memorizer_current_step'] = 0; session['memorizer_mode'] = 'show'
    return redirect(url_for('memorizer_step'))

# --- (Route API /get_next_question Inchangée) ---
@app.route('/get_next_question')
@login_required
def get_next_question():
    if 'quiz_type' not in session:
        return jsonify(error='Quiz not started'), 400
    quiz_type = session['quiz_type']
    if quiz_type in ['maths', 'francais', 'arabe']:
        grade = session['grade']; difficulty = session['difficulty']; q_num = session.get('question_number', 1)
        if q_num > TOTAL_QUESTIONS_MATH:
            return jsonify(quiz_finished=True, redirect_url=url_for('terminer_quiz'))
        if quiz_type == 'maths':
            q_text, q_answer, q_type = generer_probleme_maths(grade, difficulty)
            difficulty_text = difficulty.capitalize(); grade_text = f"{grade}ème Année"; is_rtl = False
        elif quiz_type == 'francais':
            q_text, q_answer, q_type = generer_probleme_francais(grade, difficulty)
            difficulty_text = f"Français - {difficulty.capitalize()}"; grade_text = f"{grade}ème Année"; is_rtl = False
        else: # Arabe
            q_text, q_answer, q_type = generer_probleme_arabe(grade, difficulty)
            difficulty_text = f"العربية - {difficulty}"; grade_text = f"السنة {grade} ابتدائي"; is_rtl = True
        session['current_question_text'] = q_text
        session['correct_answer'] = q_answer
        session['answer_type'] = q_type
        return jsonify(question_text=q_text, q_num=q_num, total_q=TOTAL_QUESTIONS_MATH,
                       grade_text=grade_text, difficulty_text=difficulty_text, is_rtl=is_rtl, quiz_finished=False)
    else:
        return jsonify(error='Invalid quiz type for this endpoint'), 400

# --- (Route API /check_answer Inchangée) ---
@app.route('/check_answer', methods=['POST'])
@login_required
def check_answer():
    if 'quiz_type' not in session: return jsonify(error='Quiz not started'), 400
    quiz_type = session['quiz_type']; data = request.json; user_answer_str = data.get('answer', '').strip()
    if quiz_type in ['maths', 'francais', 'arabe']:
        q_text = session.get('current_question_text', 'Question inconnue')
        correct_answer_str = session.get('correct_answer'); answer_type = session.get('answer_type'); is_correct = False
        if not user_answer_str: is_correct = False
        elif quiz_type == 'maths':
            user_answer_str = user_answer_str.replace(',', '.')
            if answer_type == 'decimal' or answer_type == 'entier':
                try:
                    if abs(float(user_answer_str) - float(correct_answer_str)) < 0.01: is_correct = True
                except (ValueError, TypeError): is_correct = False
            elif answer_type == 'fraction':
                try:
                    if Fraction(user_answer_str) == Fraction(correct_answer_str): is_correct = True
                except (ValueError, ZeroDivisionError, TypeError): is_correct = False
        else:
            user_answer_str_normalized = user_answer_str.lower(); correct_answer_str_normalized = correct_answer_str.lower()
            if quiz_type == 'arabe':
                # Normalisation simple pour l'arabe (ignorer alif)
                user_answer_str_normalized = user_answer_str.replace('أ', 'ا').replace('إ', 'ا').replace('آ', 'ا')
                correct_answer_str_normalized = correct_answer_str.replace('أ', 'ا').replace('إ', 'ا').replace('آ', 'ا')
            is_correct = (user_answer_str_normalized == correct_answer_str_normalized)

        if is_correct: session['score'] = session.get('score', 0) + 1
        answers_log = session.get('quiz_answers_log', [])
        answers_log.append({ "question": q_text, "user_answer": user_answer_str,
                             "correct_answer": correct_answer_str, "is_correct": is_correct })
        session['quiz_answers_log'] = answers_log
        session['question_number'] = session.get('question_number', 1) + 1
        return jsonify(is_correct=is_correct, correct_answer=correct_answer_str)
    else:
        return jsonify(error='Invalid quiz type for this endpoint'), 400

# --- (Route Question - Inchangée) ---
@app.route('/question')
@login_required
def question():
    if 'quiz_type' not in session: return redirect(url_for('accueil'))
    quiz_type = session['quiz_type']
    if quiz_type in ['maths', 'francais', 'arabe']:
        return render_template('index.html')
    elif quiz_type == 'dictation':
        grade = session['dictation_grade']; index = session.get('dictation_index', 0)
        if grade not in dictations or index >= len(dictations[grade]): return redirect(url_for('terminer_quiz'))
        correct_sentence = dictations[grade][index]
        session['current_question_text'] = f"Phrase n°{index + 1}"
        session['correct_sentence'] = correct_sentence
        return render_template('dictation_exercise.html', grade=grade, sentence_to_listen=correct_sentence,
                               sentence_number=index + 1, total_sentences=len(dictations[grade]))
    else: return redirect(url_for('accueil'))

# --- (Route Submit Answer - Inchangée) ---
@app.route('/submit_answer', methods=['POST'])
@login_required
def submit_answer():
    if 'quiz_type' not in session: return redirect(url_for('accueil'))
    quiz_type = session['quiz_type']
    if quiz_type == 'dictation':
        user_sentence = request.form.get('user_input', ''); correct_sentence = session.get('correct_sentence', '')
        q_text = session.get('current_question_text', 'Question inconnue'); answers_log = session.get('quiz_answers_log', [])
        errors, feedback = analyser_dictee(correct_sentence, user_sentence); is_correct = (errors == 0)
        answers_log.append({ "question": q_text, "user_answer": user_sentence,
                             "correct_answer": correct_sentence, "is_correct": is_correct })
        session['quiz_answers_log'] = answers_log; session['last_feedback'] = feedback
        session['last_correct_sentence'] = correct_sentence
        if is_correct: session['dictation_score'] = session.get('dictation_score', 0) + 1
        session['dictation_index'] = session.get('dictation_index', 0) + 1
        return redirect(url_for('dictation_feedback'))
    else:
         return redirect(url_for('accueil'))

# --- (Routes Feedback & Mémorisation Inchangées) ---
@app.route('/dictation_feedback')
@login_required
def dictation_feedback():
    if 'quiz_type' not in session or session['quiz_type'] != 'dictation': return redirect(url_for('accueil'))
    feedback = session.get('last_feedback', "Erreur feedback.")
    correct_sentence = session.get('last_correct_sentence', '')
    grade = session.get('dictation_grade', 0); index = session.get('dictation_index', 0)
    total_sentences = len(dictations.get(grade, [])); is_last_sentence = (index >= total_sentences)
    return render_template('dictation_feedback.html',
                           feedback=feedback, correct_sentence=correct_sentence,
                           is_last_sentence=is_last_sentence)

@app.route('/memorizer_step', methods=['GET', 'POST'])
@login_required
def memorizer_step():
    if 'quiz_type' not in session or session['quiz_type'] != 'memorizer': return redirect(url_for('accueil'))
    lines = session.get('memorizer_lines', []); current_step = session.get('memorizer_current_step', 0)
    mode = session.get('memorizer_mode', 'show'); text_key = session.get('memorizer_text_key', '')
    if not lines or current_step >= len(lines):
        return render_template('memorizer_results.html', text_title=text_key)
    lines_to_show = []; line_to_test_index = -1; feedback = session.pop('memorizer_feedback', None)
    if request.method == 'POST':
        user_input = request.form.get('user_input', ''); correct_line = lines[session.get('memorizer_line_to_test_index', -1)]
        if user_input.strip() == correct_line.strip():
            feedback = "✅ Correct !"; session['memorizer_current_step'] += 1; session['memorizer_mode'] = 'show'
        else:
            feedback = f"❌ Incorrect. La bonne ligne était : '{correct_line}'"; session['memorizer_mode'] = 'test'
            line_to_test_index = session.get('memorizer_line_to_test_index')
        session['memorizer_feedback'] = feedback; return redirect(url_for('memorizer_step'))
    if mode == 'show':
        lines_to_show = lines[:current_step + 1]; session['memorizer_mode'] = 'test'; session['memorizer_line_to_test_index'] = current_step
    elif mode == 'test':
        lines_to_show = lines[:current_step]; line_to_test_index = current_step
    return render_template('memorizer_exercise.html',
                           text_title=text_key, lines_to_display=lines_to_show, line_to_test_index=line_to_test_index,
                           current_line_number=current_step + 1, total_lines=len(lines), feedback=feedback)

# --- (Route de Fin Inchangée) ---
@app.route('/finish')
@login_required
def terminer_quiz():
    if 'quiz_type' not in session: return redirect(url_for('accueil'))
    quiz_type = session['quiz_type']; score = 0; grade = 0; difficulty = 'inconnu'; total = 0; subject = "Inconnu";
    if quiz_type in ['maths', 'francais', 'arabe']:
        score = session.get('score', 0); grade = session.get('grade', 0); difficulty = session.get('difficulty', 'inconnu'); total = TOTAL_QUESTIONS_MATH
        if quiz_type == 'maths': subject = 'Maths Mixte'; grade_text = f"{grade}ème Année"; difficulty_text = difficulty.capitalize()
        elif quiz_type == 'francais': subject = 'Français Conjugaison'; grade_text = f"{grade}ème Année"; difficulty_text = f"Français - {difficulty.capitalize()}"
        else: subject = 'Arabe Grammaire'; grade_text = f"السنة {grade} ابتدائي"; difficulty_text = f"العربية - {difficulty}"
    elif quiz_type == 'dictation':
        score = session.get('dictation_score', 0); grade = session.get('dictation_grade', 0); difficulty = 'standard'
        total = len(dictations.get(grade, [])); subject = 'Dictée Français'; grade_text = f"{grade}ème Année"; difficulty_text = "Dictée"
    else:
        return redirect(url_for('accueil'))
    new_result_id = None; new_badges = []
    if total > 0:
        conn = get_db_connection()
        try:
            quiz_result = { 'subject': subject, 'grade_level': grade, 'difficulty_level': difficulty,
                            'score': score, 'total_questions': total, 'user_id': current_user.id }
            with conn:
                cursor = conn.execute(
                    'INSERT INTO results (subject, grade_level, difficulty_level, score, total_questions, user_id) VALUES (?, ?, ?, ?, ?, ?)',
                    (subject, grade, difficulty, score, total, current_user.id)
                )
                new_result_id = cursor.lastrowid; quiz_result['id'] = new_result_id
                answers_log = session.get('quiz_answers_log', [])
                for log_entry in answers_log:
                    conn.execute(
                        'INSERT INTO user_answers (result_id, question_text, user_answer, correct_answer, is_correct) VALUES (?, ?, ?, ?, ?)',
                        (new_result_id, log_entry['question'], log_entry['user_answer'], log_entry['correct_answer'], log_entry['is_correct'])
                    )
            new_badges_ids = check_and_award_badges(current_user.id, quiz_result)
            if new_badges_ids:
                new_badges = get_badge_details(new_badges_ids)
        except Exception as e:
            print(f"Erreur SQL : {e}")
        finally:
            conn.close()
    session.pop('quiz_type', None); session.pop('quiz_answers_log', None)
    session.pop('grade', None); session.pop('difficulty', None)
    session.pop('score', None); session.pop('question_number', None)
    session.pop('dictation_grade', None); session.pop('dictation_index', None); session.pop('dictation_score', None)
    return render_template('results.html',
                           score=score,
                           total=total,
                           grade_text=grade_text,
                           difficulty_text=difficulty_text,
                           result_id=new_result_id,
                           new_badges=new_badges
                           )

# --- (Routes Historique & Détail Inchangées) ---
@app.route('/history')
@login_required
def history():
    conn = get_db_connection()
    results_raw = conn.execute(
        'SELECT * FROM results WHERE user_id = ? ORDER BY timestamp DESC',
        (current_user.id,)
    ).fetchall()
    conn.close()
    return render_template('history.html', results=results_raw)

@app.route('/history_detail/<int:result_id>')
@login_required
def history_detail(result_id):
    conn = get_db_connection()
    quiz_result = conn.execute(
        'SELECT * FROM results WHERE id = ? AND user_id = ?',
        (result_id, current_user.id)
    ).fetchone()
    if not quiz_result:
        conn.close(); flash("Quiz non trouvé ou non autorisé.", "danger"); return redirect(url_for('history'))
    answers_raw = conn.execute(
        'SELECT * FROM user_answers WHERE result_id = ?',
        (result_id,)
    ).fetchall()
    conn.close()
    return render_template('history_detail.html',
                           quiz_result=quiz_result,
                           answers=answers_raw)

# --- (Route API Graphique Inchangée) ---
@app.route('/get_chart_data')
@login_required
def get_chart_data():
    conn = get_db_connection()
    results = conn.execute(
        'SELECT subject, score, total_questions, timestamp FROM results WHERE user_id = ? ORDER BY timestamp ASC LIMIT 20',
        (current_user.id,)
    ).fetchall()
    conn.close()
    labels = []; scores_percent = []
    for row in results:
        try:
            date_obj = datetime.strptime(row['timestamp'], '%Y-%m-%d %H:%M:%S')
            date_label = date_obj.strftime('%d/%m %H:%M')
        except ValueError:
            date_label = row['timestamp'].split(' ')[0]
        subject_label = "Quiz"
        if "Maths" in row['subject']: subject_label = "Maths"
        elif "Français" in row['subject']: subject_label = "Français"
        elif "Arabe" in row['subject']: subject_label = "Arabe"
        elif "Dictée" in row['subject']: subject_label = "Dictée"
        labels.append(f"{date_label} ({subject_label})")
        percentage = 0
        if row['total_questions'] > 0:
            percentage = round((row['score'] / row['total_questions']) * 100)
        scores_percent.append(percentage)
    chart_data = { 'labels': labels, 'scores': scores_percent }
    return jsonify(chart_data)

if __name__ == '__main__':
    # Modifié pour le déploiement local (Étape 124)
    init_db() # S'assurer que la BDD existe au démarrage
    app.run(debug=True, host='0.0.0.0', port=8000)
