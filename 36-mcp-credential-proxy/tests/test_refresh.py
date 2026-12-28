import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

import feishu
from feishu import Unavailable, access_token


def get(vault, item=None, **kw):
    return access_token(vault, "alice", item or vault.get("alice", "feishu"), **kw)


def code(vault, **kw):
    with pytest.raises(Unavailable) as e:
        get(vault, **kw)
    return e.value.code


def test_fresh_token_is_used_without_refresh(vault, fake, bound):
    bound(left=feishu.REFRESH_AHEAD + 60)
    assert get(vault) == "access-0" and not fake.calls


def test_refresh_saves_before_use_and_rotates(vault, fake, bound):
    bound(left=-10)
    assert get(vault) == "access-1"
    item = vault.get("alice", "feishu")
    assert vault.open("alice", "feishu", item["token_blob"]) == {"access_token": "access-1", "refresh_token": "refresh-1"}
    assert item["token_version"] == 2 and "lock_owner" not in item
    assert get(vault) == "access-1" and len(fake.calls) == 1


@pytest.mark.parametrize("left", [-10, 300])
def test_concurrent_callers_refresh_exactly_once(vault, fake, bound, left):
    item = bound(left=left)
    fake.delay = 0.5
    barrier = threading.Barrier(12)

    def one(_):
        barrier.wait()
        return get(vault, item)          # 12 个调用拿着同一份旧数据同时开始
    with ThreadPoolExecutor(12) as ex:
        got = list(ex.map(one, range(12)))
    assert len(fake.calls) == 1
    if left < 0:
        assert set(got) == {"access-1"}                       # 旧 token 过期：其余调用等待新 token
    else:
        assert got.count("access-1") == 1 and got.count("access-0") == 11   # 旧 token 未过期：继续用
    assert vault.get("alice", "feishu")["token_version"] == 2


def test_stale_reader_cannot_reuse_consumed_refresh_token(vault, fake, bound):
    stale = bound(left=-10)
    get(vault)
    assert get(vault, stale) == "access-1" and len(fake.calls) == 1


def test_lock_held_and_old_token_expired_times_out(vault, fake, bound):
    bound(left=-10)
    vault.update("alice", "feishu", condition="#status = :s", values={"s": "active"}, set_={"lock_owner": "x", "lock_until": int(time.time()) + 60})
    now = [time.time()]
    assert code(vault, sleep=lambda s: now.__setitem__(0, now[0] + s), clock=lambda: now[0]) == "TRY_AGAIN"
    assert not fake.calls


def test_expired_lease_is_taken_over(vault, fake, bound):
    bound(left=-10)
    vault.update("alice", "feishu", condition="#status = :s", values={"s": "active"}, set_={"lock_owner": "dead", "lock_until": int(time.time()) - 1})
    assert get(vault) == "access-1"


@pytest.mark.parametrize("mode", [20026, 20037, 20064, 20073, 20074, 20002, 20010])
def test_definite_failure_requires_rebind(vault, fake, bound, mode):
    bound(left=-10)
    fake.mode = mode
    assert code(vault) == "REBIND_REQUIRED"
    item = vault.get("alice", "feishu")
    assert item["status"] == "rebind_required" and item["reason"] == f"feishu_{mode}" and "token_blob" not in item
    assert code(vault) == "REBIND_REQUIRED" and len(fake.calls) == 1      # 不再重放


@pytest.mark.parametrize("mode", ["drop", "html"])
def test_unknown_result_requires_rebind(vault, fake, bound, mode):
    bound(left=300)
    fake.mode = mode
    assert code(vault) == "REBIND_REQUIRED"
    assert vault.get("alice", "feishu")["reason"] == "result_unknown"


@pytest.mark.parametrize("mode", [20050, 20072, "throttle", "refused"])
@pytest.mark.parametrize("left", [-10, 300])
def test_retryable_failure_keeps_binding(vault, fake, bound, mode, left):
    bound(left=left)
    fake.mode = mode
    if left > 0:
        assert get(vault) == "access-0"
    else:
        assert code(vault) == "TRY_AGAIN"
    fake.mode = "ok"
    assert get(vault) == "access-1"


def test_save_failure_never_uses_new_token(vault, ddb, fake, bound):
    bound(left=-10)
    ddb.fail_updates = 1
    with pytest.raises(RuntimeError):
        get(vault)
    vault.update("alice", "feishu", condition="#status = :s", values={"s": "active"}, set_={"lock_until": 0})
    assert code(vault) == "REBIND_REQUIRED"          # 锁过期后得到明确的“已使用”


def test_unbind_or_rebind_during_refresh_wins(vault, fake, bound):
    for change in (lambda: vault.delete("alice", "feishu"), lambda: vault.put("alice", "feishu", status="app_saved", app_id="cli_new")):
        fake.valid_refresh.clear()
        item = bound(left=-10)
        fake.delay = 0.4
        with ThreadPoolExecutor(1) as ex:
            f = ex.submit(get, vault, item)
            time.sleep(0.15)
            change()
            with pytest.raises(Unavailable) as e:
                f.result()
        assert e.value.code == "TRY_AGAIN"
        after = vault.get("alice", "feishu")
        assert after is None or after["status"] == "app_saved" and "token_blob" not in after   # 不会复活


def test_expired_refresh_token_and_missing_authorization(vault, fake, bound):
    bound(left=100, refresh_left=-1)
    assert get(vault) == "access-0"
    bound(left=0, refresh_left=-1)
    assert code(vault) == "REBIND_REQUIRED" and not fake.calls
    vault.put("alice", "feishu", status="app_saved", app_id="cli_x")
    assert code(vault) == "AUTHORIZATION_REQUIRED"
