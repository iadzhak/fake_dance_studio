api:
	fastapi dev

send:
	python -m dev.tg

bot:
	python -m src.telegram.bot

agent:
	 python -m src.worker