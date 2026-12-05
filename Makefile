api:
	fastapi dev

send:
	PYTHONUTF8=1 python -m dev.tg

bot:
	python -m src.telegram.bot

agent:
	python -m src.worker

debug:
	python -m dev.debug


make copy:
	python -m dev.copy_calendar $(ARGS)