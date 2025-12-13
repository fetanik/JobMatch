from models import db, User, Resume, Vacancy, TestResume
from flask import Flask, render_template, request, redirect, flash, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager, login_required, login_user,
    logout_user, current_user
)
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from flask import abort

# TF-IDF
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# MySQL DB driver (Windows fix)
import pymysql
pymysql.install_as_MySQLdb()

from models import db, User, Resume, Vacancy
from config import Config

#  ІНІЦІАЛІЗАЦІЯ ДОДАТКА
app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)

#  LOGIN MANAGER
login_manager = LoginManager(app)
login_manager.login_view = "login"
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

#  СТВОРЕННЯ ТАБЛИЦЬ
with app.app_context():
    db.create_all()

#  МАРШРУТИ АВТОРИЗАЦІЇ
@app.route('/')
def index():
    return render_template('index.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':

        email = request.form.get('email')
        password = request.form.get('password')

        user = User.query.filter_by(email=email).first()

        if not user:
            flash("Користувача з таким email не знайдено.", "danger")
            return redirect(url_for('login'))

        if not check_password_hash(user.password_hash, password):
            flash("Невірний пароль.", "danger")
            return redirect(url_for('login'))

        login_user(user)

        return redirect(url_for('dashboard'))

    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))


@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        password_confirm = request.form.get('password_confirm')

        if User.query.filter_by(email=email).first():
            flash("Користувач з таким email вже існує.", "danger")
            return redirect(url_for("register"))

        if password != password_confirm:
            flash("Паролі не співпадають!", "danger")
            return redirect(url_for("register"))

        hashed = generate_password_hash(password)

        user = User(name=name, email=email, password_hash=hashed)
        db.session.add(user)
        db.session.commit()

        login_user(user)
        return redirect(url_for("dashboard"))

    return render_template("register.html")


#  DASHBOARD
@app.route('/dashboard')
@login_required
def dashboard():
    resume = Resume.query.filter_by(user_id=current_user.id).first()

    if resume and resume.is_completed:
        progress = 100
        status = "Готове"
        status_class = "text-success"
    else:
        progress = 0
        status = "Не створене"
        status_class = "text-danger"

    return render_template(
        "dashboard.html",
        progress=progress,
        status=status,
        status_class=status_class
    )


#  РЕЗЮМЕ + КВІЗ
@app.route('/resume-quiz')
@login_required
def resume_quiz():
    return render_template("resume_quiz.html")


@app.route('/submit-resume', methods=['POST'])
@login_required
def submit_resume():
    data = request.json
    resume = Resume.query.filter_by(user_id=current_user.id).first()
    if not resume:
        resume = Resume(user_id=current_user.id)
    # Загальні поля
    resume.sphere = data["sphere"]
    resume.level = data["level"]
    resume.experience_text = data["experience"]
    resume.skill_list = data["skills"]
    resume.desired_salary = data["salary"]
    resume.is_completed = True
    # Освіта
    resume.education_level = data["education_level"]
    resume.education_place = data["education_place"]
    resume.education_speciality = data["education_speciality"]
    resume.education_year = data["education_year"]
    # Геодані
    resume.city = data["city"]
    resume.work_type = data["work_type"]
    db.session.add(resume)
    db.session.commit()
    return {"status": "ok"}


@app.route('/resume')
@login_required
def resume_page():
    resume = Resume.query.filter_by(user_id=current_user.id).first()
    return render_template("resume_page.html", resume=resume)


#  METOD 1 — SKILL MATCH
def method_skill_match(resume, vacancies):
    user_skills = [s.strip().lower() for s in resume.skill_list.split(",")]
    results = []
    for vac in vacancies:
        vacancy_skills = [s.strip().lower() for s in vac.skills.split(",")]
        matches = len(set(user_skills) & set(vacancy_skills))
        score = matches / max(len(vacancy_skills), 1)
        results.append({
            "vacancy": vac,
            "score": round(score * 100)
        })
    return results


#  METOD 2 — TF-IDF
def method_tfidf(resume, vacancies):
    texts = [resume.experience_text or ""] + [v.description or "" for v in vacancies]
    vectorizer = TfidfVectorizer()
    tfidf_matrix = vectorizer.fit_transform(texts)
    resume_vec = tfidf_matrix[0]
    vac_vecs = tfidf_matrix[1:]
    sims = cosine_similarity(resume_vec, vac_vecs)[0]
    results = []
    for vac, sim in zip(vacancies, sims):
        results.append({
            "vacancy": vac,
            "score": round(sim * 100)
        })
    return results


#  METOD 3 — HYBRID 
def method_hybrid(resume, vacancies):
    w_skill = 0.35
    w_tfidf = 0.30
    w_salary = 0.15
    w_city = 0.10
    w_work = 0.05
    w_sphere = 0.05

    skill_scores = {r["vacancy"].id: r["score"] for r in method_skill_match(resume, vacancies)}
    tfidf_scores = {r["vacancy"].id: r["score"] for r in method_tfidf(resume, vacancies)}
    results = []
    for vac in vacancies:
        # Salary
        desired = int(resume.desired_salary)
        sal = 100 if vac.salary_from <= desired <= vac.salary_to else 0
        # City
        city = 100 if vac.city.lower() == resume.city.lower() else 0
        # Work type
        work = 100 if vac.work_type.lower() == resume.work_type.lower() else 0
        # Sphere
        sphere = 100 if vac.sphere.lower() == resume.sphere.lower() else 0
        final_score = (
            w_skill * skill_scores[vac.id] +
            w_tfidf * tfidf_scores[vac.id] +
            w_salary * sal +
            w_city * city +
            w_work * work +
            w_sphere * sphere
        )
        results.append({
            "vacancy": vac,
            "score": round(final_score)
        })
    return results


#  ПЕРСОНАЛЬНИЙ ПІДБІР ВАКАНСІЙ
@app.route('/recommendations')
@login_required
def recommendations():
    resume = Resume.query.filter_by(user_id=current_user.id).first()
    vacancies = Vacancy.query.all()

    # Розрахунок трьох методів 
    skill_results = method_skill_match(resume, vacancies)
    tfidf_results = method_tfidf(resume, vacancies)
    hybrid_results = method_hybrid(resume, vacancies)

    # Перетворення у словники для швидкого доступу
    skill_map = {r["vacancy"].id: r["score"] for r in skill_results}
    tfidf_map = {r["vacancy"].id: r["score"] for r in tfidf_results}
    hybrid_map = {r["vacancy"].id: r["score"] for r in hybrid_results}

    enhanced_results = []

    for vac in vacancies:
        missing = get_missing_skills(resume, vac)
        course_list = get_courses_for_skills(missing)

        enhanced_results.append({
            "vacancy": vac,
            "skill_score": skill_map[vac.id],
            "tfidf_score": tfidf_map[vac.id],
            "hybrid_score": hybrid_map[vac.id],   # головний показник
            "missing_skills": missing,
            "courses": course_list
        })

    # Сортування лише за гібридним методом
    enhanced_results = sorted(enhanced_results, key=lambda x: x["hybrid_score"], reverse=True)

    return render_template(
        "recommendations.html",
        results=enhanced_results,
        show_all_scores=current_user.is_admin  # тільки адміну показуємо Skill + TF-IDF
    )



@app.route('/vacancy/<int:vacancy_id>')
@login_required
def vacancy_details(vacancy_id):
    vacancy = Vacancy.query.get_or_404(vacancy_id)
    return render_template("vacancy_details.html", vacancy=vacancy)

@app.route('/analytics')
def analytics():
    return render_template('analytics.html')


@app.route('/analytics-data')
def analytics_data():
    sphere = request.args.get("sphere")
    city = request.args.get("city")
    work_type = request.args.get("work_type")

    query = Vacancy.query

    if sphere and sphere != "all":
        query = query.filter_by(sphere=sphere)

    if city and city != "all":
        query = query.filter_by(city=city)

    if work_type and work_type != "all":
        query = query.filter_by(work_type=work_type)

    vacancies = query.all()

    # 1. Популярні навички 
    skill_count = {}
    for v in vacancies:
        for s in v.skills.split(","):
            s = s.strip()
            if s:
                skill_count[s] = skill_count.get(s, 0) + 1

    top_skills = sorted(skill_count.items(), key=lambda x: x[1], reverse=True)[:10]

    # 2. Середня зарплата по сферах 
    salary_by_sphere = {}
    for v in vacancies:
        salary_by_sphere.setdefault(v.sphere, []).append((v.salary_from + v.salary_to) / 2)

    avg_salary = {s: sum(vals) / len(vals) for s, vals in salary_by_sphere.items()}

    # 3. Типи роботи
    work_type_count = {}
    for v in vacancies:
        work_type_count[v.work_type] = work_type_count.get(v.work_type, 0) + 1

    # 4. Міста
    city_count = {}
    for v in vacancies:
        city_count[v.city] = city_count.get(v.city, 0) + 1

    return {
        "skills": top_skills,
        "avg_salary": avg_salary,
        "work_types": work_type_count,
        "cities": city_count
    }


def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not current_user.is_admin:
            abort(403)  # Forbidden
        return f(*args, **kwargs)
    return wrapper

#   АДМІН ПАНЕЛЬ
@app.route('/admin')
@login_required
def admin_panel():
    if not current_user.is_admin:
        return "Access denied", 403
    return render_template('admin_panel.html')


@app.route('/admin/users')
@login_required
def admin_users():
    if not current_user.is_admin:
        return "Access denied", 403

    users = User.query.all()
    return render_template('admin_users.html', users=users)


@app.route('/admin/resumes')
@login_required
def admin_resumes():
    if not current_user.is_admin:
        return "Access denied", 403

    resumes = Resume.query.all()
    return render_template('admin_resumes.html', resumes=resumes)


@app.route('/admin/vacancies')
@login_required
def admin_vacancies():
    if not current_user.is_admin:
        return "Access denied", 403

    vacancies = Vacancy.query.all()
    return render_template('admin_vacancies.html', vacancies=vacancies)


import csv

@app.route('/admin/methods')
@login_required
def admin_methods():
    if not current_user.is_admin:
        return "Access denied", 403

    metrics = evaluate_methods()

    return render_template(
        'admin_methods.html',
        metrics=metrics
    )



def get_missing_skills(resume, vacancy):
    user_skills = [s.strip().lower() for s in resume.skill_list.split(",")]
    vacancy_skills = [s.strip().lower() for s in vacancy.skills.split(",")]

    missing = [skill for skill in vacancy_skills if skill not in user_skills]

    return missing

def get_courses_for_skills(missing_skills):
    course_list = []
    for skill in missing_skills:
        if skill in COURSES:
            for c in COURSES[skill]:

                if isinstance(c, (tuple, list)) and len(c) == 2:
                    course_list.append({
                        "skill": skill,
                        "title": c[0],
                        "url": c[1]
                    })
                    continue

                if isinstance(c, dict):
                    course_list.append({
                        "skill": skill,
                        "title": c.get("title", "Курс"),
                        "url": c.get("url", "#")
                    })
                    continue

    return course_list



COURSES = {
    "python": [
        {"title": "Python for Beginners — Coursera", "url": "https://www.coursera.org/specializations/python"},
        {"title": "Основи Python — Prometheus", "url": "https://prometheus.org.ua/"}
    ],
    "flask": [
        {"title": "Flask Web Development — FreeCodeCamp", "url": "https://freecodecamp.org/"}
    ],
    "sql": [
        {"title": "SQL Basics — KhanAcademy", "url": "https://khanacademy.org/"}
    ],
    "git": [
        {"title": "Git & GitHub — Udemy Bestseller", "url": "https://udemy.com/"}
    ],
    "manual testing": [
        {"title": "Manual QA Course — QA Light", "url": "https://qalight.com/"}
    ],
    "selenium": [
        {"title": "Selenium WebDriver Course — Udemy", "url": "https://udemy.com/"}
    ],
    "react": [
        {"title": "React Developer Roadmap — Scrimba", "url": "https://scrimba.com/"}
    ],
    "javascript": [
        {"title": "JS Fundamentals — Codecademy", "url": "https://codecademy.com/"}
    ]
}

#  ОЦІНКА ТОЧНОСТІ МЕТОДІВ
def evaluate_methods():
    test_resumes = TestResume.query.all()
    vacancies = Vacancy.query.all()

    top1 = {"skill": 0, "tfidf": 0, "hybrid": 0}
    top3 = {"skill": 0, "tfidf": 0, "hybrid": 0}
    mrr = {"skill": [], "tfidf": [], "hybrid": []}

    for r in test_resumes:
        fake_resume = Resume(
            sphere=r.sphere,
            level=r.level,
            experience_text=r.experience_text,
            skill_list=r.skill_list,
            desired_salary=r.desired_salary,
            city=r.city,
            work_type=r.work_type
        )

        # Результати
        res_skill = sorted(method_skill_match(fake_resume, vacancies), key=lambda x: x["score"], reverse=True)
        res_tfidf = sorted(method_tfidf(fake_resume, vacancies), key=lambda x: x["score"], reverse=True)
        res_hybrid = sorted(method_hybrid(fake_resume, vacancies), key=lambda x: x["score"], reverse=True)

        # Функція визначення рангу істинної вакансії
        def find_rank(results):
            for i, rr in enumerate(results):
                if rr["vacancy"].id == r.true_vacancy_id:
                    return i + 1
            return None

        # №1 Skill
        rank_s = find_rank(res_skill)
        if rank_s == 1: top1["skill"] += 1
        if rank_s and rank_s <= 3: top3["skill"] += 1
        if rank_s: mrr["skill"].append(1 / rank_s)

        # №2 TF-IDF
        rank_t = find_rank(res_tfidf)
        if rank_t == 1: top1["tfidf"] += 1
        if rank_t and rank_t <= 3: top3["tfidf"] += 1
        if rank_t: mrr["tfidf"].append(1 / rank_t)

        # №3 Hybrid
        rank_h = find_rank(res_hybrid)
        if rank_h == 1: top1["hybrid"] += 1
        if rank_h and rank_h <= 3: top3["hybrid"] += 1
        if rank_h: mrr["hybrid"].append(1 / rank_h)

    total = len(test_resumes)

    metrics = {
        "top1": {
            "skill": round(top1["skill"] / total * 100),
            "tfidf": round(top1["tfidf"] / total * 100),
            "hybrid": round(top1["hybrid"] / total * 100)
        },
        "top3": {
            "skill": round(top3["skill"] / total * 100),
            "tfidf": round(top3["tfidf"] / total * 100),
            "hybrid": round(top3["hybrid"] / total * 100)
        },
        "mrr": {
            "skill": round(sum(mrr["skill"]) / total, 3),
            "tfidf": round(sum(mrr["tfidf"]) / total, 3),
            "hybrid": round(sum(mrr["hybrid"]) / total, 3)
        }
    }

    return metrics

if __name__ == '__main__':
    app.run(debug=True)



