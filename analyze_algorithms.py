import pandas as pd
from app import app, method_skill_match, method_tfidf, method_hybrid
from models import Vacancy, TestResume


#  ДОПОМІЖНІ ФУНКЦІЇ
def evaluate_method(method_func, resumes, vacancies):
    """
    Повертає список словників з рангами істинної вакансії
    для кожного тестового резюме.
    """
    results = []

    for r in resumes:
        true_id = r.true_vacancy_id

        ranked = method_func(r, vacancies)
        ranked_sorted = sorted(ranked, key=lambda x: x["score"], reverse=True)

        rank = None
        for i, item in enumerate(ranked_sorted, start=1):
            if item["vacancy"].id == true_id:
                rank = i
                break

        if rank is None:
            rank = len(ranked_sorted)

        results.append({
            "resume_id": r.id,
            "true_vacancy_id": true_id,
            "rank": rank
        })

    return results


def compute_metrics(rows):
    """Розрахунок метрик точності."""
    total = len(rows)

    top1 = sum(1 for r in rows if r["rank"] == 1)
    top3 = sum(1 for r in rows if r["rank"] <= 3)
    mrr = sum(1 / r["rank"] for r in rows) / total
    avg_rank = sum(r["rank"] for r in rows) / total

    return {
        "TOP-1 Accuracy": round(top1 / total * 100, 2),
        "TOP-3 Accuracy": round(top3 / total * 100, 2),
        "MRR": round(mrr, 4),
        "Average Rank": round(avg_rank, 2)
    }


# ГОЛОВНЕ ВИКОНАННЯ
if __name__ == "__main__":

    with app.app_context():

        print(" Завантаження даних...")

        vacancies = Vacancy.query.all()
        test_resumes = TestResume.query.all()

        print(f"Вакансій: {len(vacancies)}")
        print(f"Тестових резюме: {len(test_resumes)}")

        #   SKILL MATCH
        skill_rows = evaluate_method(method_skill_match, test_resumes, vacancies)
        skill_metrics = compute_metrics(skill_rows)

        #   TF-IDF
        tfidf_rows = evaluate_method(method_tfidf, test_resumes, vacancies)
        tfidf_metrics = compute_metrics(tfidf_rows)

        #   HYBRID
        hybrid_rows = evaluate_method(method_hybrid, test_resumes, vacancies)
        hybrid_metrics = compute_metrics(hybrid_rows)

        # Підсумкова таблиця
        summary = pd.DataFrame({
            "Метрика": ["TOP-1 Accuracy", "TOP-3 Accuracy", "MRR", "Average Rank"],
            "Skill Match": list(skill_metrics.values()),
            "TF-IDF": list(tfidf_metrics.values()),
            "Гібридний метод": list(hybrid_metrics.values())
        })

        # Збереження CSV
        summary.to_csv("method_summary.csv", index=False, encoding="utf-8")

        print("\n Результати збережено у method_summary.csv")
        print(summary)
