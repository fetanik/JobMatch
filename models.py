from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()


# ---------------------------------------------------
#  МОДЕЛЬ КОРИСТУВАЧА
# ---------------------------------------------------
class User(db.Model, UserMixin):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)

    is_admin = db.Column(db.Boolean, default=False)  

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    # зв’язок 1-to-1 з резюме
    resume = db.relationship("Resume", backref="user", uselist=False)

# ---------------------------------------------------
#  МОДЕЛЬ РЕЗЮМЕ (заповнюється через квіз)
# ---------------------------------------------------
class Resume(db.Model):
    __tablename__ = "resumes"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(db.Integer, db.ForeignKey("users.id"))

    # Основне
    sphere = db.Column(db.String(150))         # сфера (IT, Маркетинг…)
    level = db.Column(db.String(100))          # Junior, Middle…
    experience_text = db.Column(db.Text)       # текстове поле досвіду
    skill_list = db.Column(db.String(500))     # CSV список навичок
    desired_salary = db.Column(db.Integer)

    # Освіта
    education_level = db.Column(db.String(150))
    education_place = db.Column(db.String(200))
    education_speciality = db.Column(db.String(200))
    education_year = db.Column(db.String(10))

    # Географія
    city = db.Column(db.String(120))
    work_type = db.Column(db.String(50))        # Офіс / Гібрид / Віддалено

    # Статус
    is_completed = db.Column(db.Boolean, default=False)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)


# ---------------------------------------------------
#  МОДЕЛЬ ВАКАНСІЇ
# ---------------------------------------------------
class Vacancy(db.Model):
    __tablename__ = "vacancies"

    id = db.Column(db.Integer, primary_key=True)

    title = db.Column(db.String(255), nullable=False)
    company = db.Column(db.String(255), nullable=False)
    city = db.Column(db.String(150), nullable=False)

    description = db.Column(db.Text)            # повний текст вакансії
    skills = db.Column(db.String(500))          # CSV: Python, SQL, Django

    sphere = db.Column(db.String(150))          # сфера роботи
    work_type = db.Column(db.String(50))        # Офіс / Гібрид / Віддалено

    salary_from = db.Column(db.Integer)
    salary_to = db.Column(db.Integer)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class TestResume(db.Model):
    __tablename__ = "test_resumes"

    id = db.Column(db.Integer, primary_key=True)
    
    # Це резюме повністю штучне — не має user_id
    true_vacancy_id = db.Column(db.Integer, db.ForeignKey('vacancies.id'), nullable=False)

    sphere = db.Column(db.String(150))
    level = db.Column(db.String(100))
    experience_text = db.Column(db.Text)
    skill_list = db.Column(db.String(500))
    desired_salary = db.Column(db.Integer)
    education_level = db.Column(db.String(150))
    education_place = db.Column(db.String(200))
    education_speciality = db.Column(db.String(200))
    education_year = db.Column(db.String(10))
    city = db.Column(db.String(120))
    work_type = db.Column(db.String(50))

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Зв’язок з вакансією
    vacancy = db.relationship("Vacancy", backref="test_resumes")
