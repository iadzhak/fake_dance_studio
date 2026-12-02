api:
	fastapi dev

send:
	PYTHONUTF8=1 python -m dev.tg

bot:
	python -m src.telegram.bot

agent:
	 python -m src.worker