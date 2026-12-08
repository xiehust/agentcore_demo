"""Integration tests against the Postgres and Redis containers the agent starts.

The code under test is a tiny cache-aside repository: reads go to Redis first
and fall back to Postgres; writes go to Postgres and invalidate the cache.
"""

import json

import psycopg
import pytest
import redis

PG_DSN = "host=127.0.0.1 port=5432 dbname=app user=postgres password=test"


class UserRepo:
    def __init__(self, pg: psycopg.Connection, cache: redis.Redis):
        self.pg, self.cache = pg, cache

    def get(self, user_id: int):
        key = f"user:{user_id}"
        if (hit := self.cache.get(key)) is not None:
            return json.loads(hit), "cache"
        row = self.pg.execute("SELECT id, name FROM users WHERE id = %s", (user_id,)).fetchone()
        if row is None:
            return None, "db"
        user = {"id": row[0], "name": row[1]}
        self.cache.set(key, json.dumps(user), ex=60)
        return user, "db"

    def rename(self, user_id: int, name: str):
        self.pg.execute("UPDATE users SET name = %s WHERE id = %s", (name, user_id))
        self.cache.delete(f"user:{user_id}")


@pytest.fixture()
def repo():
    pg = psycopg.connect(PG_DSN, autocommit=True)
    cache = redis.Redis(host="127.0.0.1", port=6379)
    pg.execute("DROP TABLE IF EXISTS users")
    pg.execute("CREATE TABLE users (id int PRIMARY KEY, name text NOT NULL)")
    pg.execute("INSERT INTO users VALUES (1, 'alice'), (2, 'bob')")
    cache.flushdb()
    yield UserRepo(pg, cache)
    pg.close()


def test_postgres_version():
    with psycopg.connect(PG_DSN) as pg:
        assert pg.execute("SHOW server_version").fetchone()[0].startswith("16")


def test_redis_ping():
    assert redis.Redis(host="127.0.0.1", port=6379).ping()


def test_cache_aside_read(repo):
    assert repo.get(1) == ({"id": 1, "name": "alice"}, "db")
    assert repo.get(1) == ({"id": 1, "name": "alice"}, "cache")


def test_write_invalidates_cache(repo):
    repo.get(2)
    repo.rename(2, "bobby")
    assert repo.get(2) == ({"id": 2, "name": "bobby"}, "db")


def test_missing_user(repo):
    assert repo.get(404) == (None, "db")
