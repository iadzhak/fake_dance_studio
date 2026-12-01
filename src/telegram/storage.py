import time
from collections.abc import Iterable
from typing import Any

from pyrogram.storage import SQLiteStorage, Storage, UpdateState
from pyrogram.storage.sqlite_storage import get_input_peer
from pyrogram.storage.storage import MISSING
from sqlalchemy import (
    BigInteger, Boolean, Column, ForeignKey, Index, Integer, LargeBinary, MetaData, String,
    Table, bindparam, delete, func, select, update,
)
from sqlalchemy.dialects.postgresql import ARRAY, insert
from sqlalchemy.ext.asyncio import AsyncEngine

from src.core.db import engine


metadata = MetaData()

sessions = Table(
    "pyrogram_sessions", metadata,
    Column("name", String, primary_key=True),
    Column("dc_id", Integer),
    Column("api_id", BigInteger),
    Column("server_address", String),
    Column("port", Integer),
    Column("test_mode", Boolean),
    Column("auth_key", LargeBinary),
    Column("date", BigInteger, nullable=False),
    Column("user_id", BigInteger),
    Column("is_bot", Boolean),
)

peers = Table(
    "pyrogram_peers", metadata,
    Column("session_name", ForeignKey(sessions.c.name, ondelete="CASCADE"), primary_key=True),
    Column("id", BigInteger, primary_key=True),
    Column("access_hash", BigInteger),
    Column("type", String, nullable=False),
    Column("phone_number", String),
    Column("last_update_on", BigInteger, nullable=False),
    Column("usernames", ARRAY(String)),
    Index("ix_pyrogram_peers_phone", "session_name", "phone_number"),
    Index("ix_pyrogram_peers_usernames", "usernames", postgresql_using="gin"),
)

update_states = Table(
    "pyrogram_update_states", metadata,
    Column("session_name", ForeignKey(sessions.c.name, ondelete="CASCADE"), primary_key=True),
    Column("id", BigInteger, primary_key=True),
    Column("pts", Integer),
    Column("qts", Integer),
    Column("date", BigInteger),
    Column("seq", Integer),
)


class AsyncPostgresStorage(Storage):
    """Store Kurigram sessions in PostgreSQL, isolated by client name."""

    USERNAME_TTL = SQLiteStorage.USERNAME_TTL

    def __init__(self, name: str, db_engine: AsyncEngine = engine):
        self.name = name
        self.engine = db_engine

    async def open(self):
        statement = insert(sessions).values(
            name=self.name, dc_id=2, server_address="149.154.167.51", port=443, date=0,
        )
        async with self.engine.begin() as conn:
            # Serialize schema initialization across PostgreSQL clients.
            await conn.execute(select(func.pg_advisory_xact_lock(0x4B5552494752414D)))
            await conn.run_sync(metadata.create_all)
            await conn.execute(statement.on_conflict_do_nothing(index_elements=[sessions.c.name]))

    async def save(self):
        await self.date(int(time.time()))

    async def close(self):
        # Each operation returns its connection to the shared pool.
        pass

    async def delete(self):
        async with self.engine.begin() as conn:
            await conn.execute(delete(sessions).where(sessions.c.name == self.name))

    async def update_peers(self, peer_records: Iterable[tuple[int, int, str, str | None]]):
        now = int(time.time())
        rows = [
            dict(session_name=self.name, id=peer_id, access_hash=access_hash,
                 type=peer_type, phone_number=phone, last_update_on=now)
            for peer_id, access_hash, peer_type, phone in peer_records
        ]
        statement = insert(peers)
        statement = statement.on_conflict_do_update(
            index_elements=[peers.c.session_name, peers.c.id],
            set_={field: statement.excluded[field] for field in (
                "access_hash", "type", "phone_number", "last_update_on",
            )},
        )
        if rows:
            async with self.engine.begin() as conn:
                await conn.execute(statement, rows)

    async def update_usernames(self, usernames: Iterable[tuple[int, list[str | None]]]):
        rows = [
            dict(peer_id=peer_id, names=[name for name in names if name is not None])
            for peer_id, names in usernames
        ]
        if rows:
            statement = update(peers).where(
                peers.c.session_name == self.name, peers.c.id == bindparam("peer_id"),
            ).values(usernames=bindparam("names"))
            async with self.engine.begin() as conn:
                await conn.execute(statement, rows)

    async def get_update_states(self, ids: int | Iterable[int] | None = None) -> list[UpdateState]:
        statement = select(
            update_states.c.id, update_states.c.pts, update_states.c.qts,
            update_states.c.date, update_states.c.seq,
        ).where(update_states.c.session_name == self.name)
        if ids is not None:
            statement = statement.where(update_states.c.id.in_([ids] if isinstance(ids, int) else list(ids)))
        async with self.engine.connect() as conn:
            rows = await conn.execute(statement.order_by(update_states.c.date.asc().nulls_first()))
            return [UpdateState(*row) for row in rows]

    async def set_update_state(self, update_state: UpdateState | Iterable[UpdateState]):
        states = [update_state] if isinstance(update_state, UpdateState) else update_state
        rows = [
            dict(session_name=self.name, id=state.id, pts=state.pts,
                 qts=state.qts, date=state.date, seq=state.seq)
            for state in states
        ]
        statement = insert(update_states)
        statement = statement.on_conflict_do_update(
            index_elements=[update_states.c.session_name, update_states.c.id],
            set_={
                field: func.coalesce(statement.excluded[field], update_states.c[field])
                for field in ("pts", "qts", "date", "seq")
            },
        )
        if rows:
            async with self.engine.begin() as conn:
                await conn.execute(statement, rows)

    async def delete_update_state(self, state_id: int | Iterable[int]):
        ids = [state_id] if isinstance(state_id, int) else list(state_id)
        if ids:
            async with self.engine.begin() as conn:
                await conn.execute(delete(update_states).where(
                    update_states.c.session_name == self.name, update_states.c.id.in_(ids),
                ))

    async def _get_peer(self, criterion):
        statement = select(peers.c.id, peers.c.access_hash, peers.c.type, peers.c.last_update_on)
        statement = statement.where(peers.c.session_name == self.name, criterion)
        async with self.engine.connect() as conn:
            return (await conn.execute(statement.order_by(peers.c.last_update_on.desc()).limit(1))).first()

    async def get_peer_by_id(self, peer_id: int):
        row = await self._get_peer(peers.c.id == peer_id)
        if row is None:
            raise KeyError(f"ID not found: {peer_id}")
        return get_input_peer(*row[:3])

    async def get_peer_by_username(self, username: str):
        row = await self._get_peer(peers.c.usernames.contains([username]))
        if row is None:
            raise KeyError(f"Username not found: {username}")
        if abs(time.time() - row.last_update_on) > self.USERNAME_TTL:
            raise KeyError(f"Username expired: {username}")
        return get_input_peer(*row[:3])

    async def get_peer_by_phone_number(self, phone_number: str):
        row = await self._get_peer(peers.c.phone_number == phone_number)
        if row is None:
            raise KeyError(f"Phone number not found: {phone_number}")
        return get_input_peer(*row[:3])

    async def _accessor(self, field: str, value: Any):
        criterion = sessions.c.name == self.name
        if value is MISSING:
            async with self.engine.connect() as conn:
                return (await conn.execute(select(sessions.c[field]).where(criterion))).scalar_one()

        async with self.engine.begin() as conn:
            await conn.execute(update(sessions).where(criterion).values({field: value}))

    async def dc_id(self, value: Any = MISSING):
        return await self._accessor("dc_id", value)

    async def api_id(self, value: Any = MISSING):
        return await self._accessor("api_id", value)

    async def server_address(self, value: Any = MISSING):
        return await self._accessor("server_address", value)

    async def port(self, value: Any = MISSING):
        return await self._accessor("port", value)

    async def test_mode(self, value: Any = MISSING):
        return await self._accessor("test_mode", value)

    async def auth_key(self, value: Any = MISSING):
        return await self._accessor("auth_key", value)

    async def date(self, value: Any = MISSING):
        return await self._accessor("date", value)

    async def user_id(self, value: Any = MISSING):
        return await self._accessor("user_id", value)

    async def is_bot(self, value: Any = MISSING):
        return await self._accessor("is_bot", value)
