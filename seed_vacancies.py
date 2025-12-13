from app import app
from models import db, Vacancy
import random
from datetime import datetime

# Сфери і навички
SPHERES = {
    "IT": [
        "Python", "Django", "Flask", "Git", "SQL", "Docker",
        "Linux", "REST API", "JavaScript", "React"
    ],
    "Аналітика": [
        "Python", "Pandas", "SQL", "Tableau", "PowerBI",
        "Data Cleaning", "Statistics"
    ],
    "Маркетинг": [
        "SEO", "Google Ads", "Meta Ads", "Copywriting",
        "Analytics", "Email Marketing"
    ],
    "Тестування": [
        "QA", "Testing Theory", "Selenium", "Postman",
        "Test Cases", "Bug Reporting"
    ],
    "Менеджмент": [
        "Agile", "Scrum", "Team Management", "Communication",
        "Jira", "Planning"
    ],
    "Дизайн": [
        "Figma", "UI/UX", "Prototyping", "Illustrator",
        "Photoshop", "Wireframing"
    ],
    "Продажі": [
        "Communication", "Negotiation", "CRM",
        "Cold Emails", "Lead Generation"
    ]
}

CITIES = ["Київ", "Львів", "Харків", "Дніпро", "Одеса", "Віддалено"]
WORK_TYPES = ["Офіс", "Гібрид", "Віддалено"]

def random_salary(sphere):
    base = {
        "IT": (25000, 45000),
        "Аналітика": (22000, 40000),
        "Маркетинг": (18000, 32000),
        "Тестування": (18000, 32000),
        "Менеджмент": (25000, 45000),
        "Дизайн": (18000, 32000),
        "Продажі": (15000, 28000)
    }

    low, high = base[sphere]

    # базове значення
    salary = random.randint(low, high)

    # округлення до тисяч
    return round(salary, -3)


def generate_vacancy():
    sphere = random.choice(list(SPHERES.keys()))
    city = random.choice(CITIES)
    work_type = random.choice(WORK_TYPES)

    salary_from = random_salary(sphere)
    salary_to = salary_from + random.choice([3000, 5000, 7000, 10000])


    title = {
        "IT": ["Python Developer", "Fullstack Developer", "DevOps Engineer", "Frontend Developer"],
        "Аналітика": ["Data Analyst", "Business Analyst", "Reporting Specialist"],
        "Маркетинг": ["Digital Marketer", "SEO Specialist", "Content Manager"],
        "Тестування": ["QA Engineer", "Automation QA", "Manual QA"],
        "Менеджмент": ["Project Manager", "Product Manager", "Team Lead"],
        "Дизайн": ["UI/UX Designer", "Graphic Designer", "Product Designer"],
        "Продажі": ["Sales Manager", "Account Executive", "Lead Generator"]
    }[sphere]

    # Кількість доступних навичок у сфері
    max_skills = len(SPHERES[sphere])

    # Випадкове число навичок, але не більше ніж max_skills
    skill_count = random.randint(3, min(6, max_skills))

    skills = random.sample(SPHERES[sphere], skill_count)

    return Vacancy(
        title=random.choice(title),
        company=random.choice(["SoftServe", "EPAM", "GlobalLogic", "N-iX", "Intellias", "Rozetka", "Genesis"]),
        city=city,
        description=f"Опис вакансії у сфері {sphere}. Робота з інструментами: {', '.join(skills)}.",
        skills=", ".join(skills),
        salary_from=salary_from,
        salary_to=salary_to,
        work_type=work_type,
        sphere=sphere,
        created_at=datetime.now()
    )


with app.app_context():
    print("Створюємо великий реалістичний датасет вакансій...")

    for _ in range(300):
        db.session.add(generate_vacancy())

    db.session.commit()
    print("Готово! Додано 300 вакансій.")
