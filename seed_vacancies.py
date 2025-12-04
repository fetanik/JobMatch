from app import db, app
from models import Vacancy

vacancies = [
    Vacancy(
        title="Python Backend Developer",
        company="SoftServe",
        city="Львів",
        description="Розробка REST API, робота з базами даних, мікросервіси.",
        skills="Python, Flask, SQL, Git",
        salary_from=25000,
        salary_to=40000,
        work_type="Гібрид",
        sphere="IT"
    ),
    Vacancy(
        title="Data Analyst",
        company="EPAM",
        city="Київ",
        description="Аналітика даних, створення дашбордів, робота з Python.",
        skills="Python, Pandas, SQL, Tableau",
        salary_from=30000,
        salary_to=45000,
        work_type="Віддалено",
        sphere="Аналітика"
    ),
    Vacancy(
        title="QA Engineer",
        company="Intellias",
        city="Віддалено",
        description="Тестування backend та UI, автоматизація.",
        skills="QA, Manual Testing, Selenium",
        salary_from=20000,
        salary_to=30000,
        work_type="Віддалено",
        sphere="Тестування"
    ),
    Vacancy(
        title="Frontend React Developer",
        company="GlobalLogic",
        city="Львів",
        description="Розробка інтерфейсів на React, оптимізація UI.",
        skills="JavaScript, React, HTML, CSS, Git",
        salary_from=28000,
        salary_to=50000,
        work_type="Офіс",
        sphere="IT"
    ),
    Vacancy(
        title="Project Manager",
        company="N-iX",
        city="Гібрид",
        description="Координація команди, робота з клієнтами.",
        skills="PM, Agile, Jira, Communication",
        salary_from=35000,
        salary_to=55000,
        work_type="Гібрид",
        sphere="Управління"
    ),
]

with app.app_context():
    db.session.add_all(vacancies)
    db.session.commit()
    print("Вакансії додано!")
