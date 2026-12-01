from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
import joblib

FILE_NAME = 'ml_classifier.joblib'

texts_labels = [
    ("Запиши меня на четверг к Андрею в 19:00", "booking"),
    ("Хочу записаться на урок сальсы завтра", "booking"),
    ("Есть ли свободное место на завтра?", "booking"),
    ("У Сережи завтра есть окно?", "booking"),
    ("Подскажите, можно ли прийти в пятницу в 18:00?", "booking"),
    ("Можно ли записаться на занятие в субботу?", "booking"),
    ("Есть свободное время у преподавателя?", "booking"),
    ("Хочу на урок к этому тренеру", "booking"),
    ("Запиши на вт и чт к Заре на 15:00", "booking"),

    ("Отменяю запись на завтра", "other"),
    ("Сколько стоит абонемент?", "other"),
    ("Когда следующее занятие?", "other"),
    ("Как добраться до студии?", "other"),
    ("Привет, как дела?", "other"),
    ("Спасибо, всё хорошо", "other"),
    ("Не смогу прийти, заболел", "other"),
]

texts = list(map(lambda x: x[0], texts_labels))
labels = list(map(lambda x: x[1], texts_labels))

model = Pipeline([
    ('tfidf', TfidfVectorizer(
        lowercase=True,
        stop_words=None,
        ngram_range=(1, 2),
        min_df=1,
        max_features=5000
    )),
    ('clf', LogisticRegression(
        max_iter=1000,
        solver='lbfgs',
        class_weight='balanced'
    ))
])

if __name__ == "__main__":
    model.fit(texts, labels)
    joblib.dump(model, FILE_NAME)
    print(f'Модель сохранена: {FILE_NAME}')
