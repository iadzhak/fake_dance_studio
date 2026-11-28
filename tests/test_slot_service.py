from datetime import datetime

from src.services.slots_service import ceil_to_minute, floor_to_minute


def test_ceil_floor_to_same_minute():
    """Проверить что уже округленное время будет одинаковым в обоих случаях."""
    dt = datetime(2026, 10, 9, 11, 30)
    for minute_mod in (10, 15, 30):
        assert ceil_to_minute(dt, minute_mod) == floor_to_minute(dt, minute_mod)
