from typing import Tuple


def classify_message(clf, text: str) -> Tuple[str, float]:
    """
    Возвращает (category, confidence).
    category: 'booking' или 'other'
    confidence: вероятность класса (для handoff‑режима)
    """
    pred = clf.predict([text])[0]
    proba = clf.predict_proba([text]).max()
    return str(pred), float(proba)


if __name__ == '__main__':
    import asyncio
    from dotenv import load_dotenv

    load_dotenv()
    from src.dependencies import container
    from src.repositories import ConfigRepo

    samples = [
        'Привет! Какое у Сережи в среду время свободно?',
        'Сашенька здравствуйте! Прошу прощения заватра не смогу прийти на урок к Дмитрию',
        'Здравствуйте! Хотим начать танго постоянно заниматься, хотели бы ходить к Саше на урок. В эту среду или четверг есть время для первого урок?'
    ]


    async def main():
        async with container() as c:
            config = await c.get(ConfigRepo)
            clf = await config.get_classifier()

            for sample in samples:
                print(sample)
                print(classify_message(clf, sample))
                print()


    asyncio.run(main())
