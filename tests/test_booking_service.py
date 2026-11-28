from datetime import date
from unittest.mock import MagicMock, AsyncMock, Mock

import pytest

from src.services.booking_service import BookingService, AvailableSlots


@pytest.mark.asyncio
class TestBookingService:

    def mock_booking_service(self) -> BookingService:
        booking = BookingService(
            calendar=AsyncMock(),
            calculator=AsyncMock(),
            conf=Mock()
        )
        return booking

    async def test_get_available_slots_empty(self):
        booking = self.mock_booking_service()
        booking._get_events = AsyncMock(return_value=[])
        booking._calculator.calculate_relevant_slots = Mock(return_value=[])
        result = await booking.get_available_slots(4, date(2023, 1, 1), 1)
        assert result == AvailableSlots(best=[], other=[])
