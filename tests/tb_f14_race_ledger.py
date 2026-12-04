"""tannbark-14 · 争用面：张数皮重闸并发双请求必须一胜一红，不得双成。"""
from __future__ import annotations

import threading

import pytest

from backend import count_tare_gate, store

GATE_CODE = "OUT-闸-并发"


@pytest.fixture()
def race_env(tmp_path):
    path = store.connect(tmp_path / "tb14_race.db")
    store.bootstrap(path)
    user = {"username": "tanner", "display_name": "鞣制工", "role": "工段长"}
    yield {"conn": path, "user": user}
    path.close()


def test_race_tb_f14_ledger_double_success_must_be_red(race_env):
    """并发双请求脚本：同笔双请求不得双成；双成即判红。"""
    conn = race_env["conn"]
    user = race_env["user"]
    results: list[tuple[str, bool]] = []
    barrier = threading.Barrier(2)

    def worker(holder: str) -> None:
        try:
            barrier.wait(timeout=5)
            count_tare_gate.align_shipment(
                conn,
                user,
                shipment_code=GATE_CODE,
                bin_id=1,
                sheet_count=60,
                tare_kg=52.0,
                holder=holder,
            )
            results.append((holder, True))
        except Exception:
            results.append((holder, False))

    threads = [threading.Thread(target=worker, args=(f"班员-{i}",)) for i in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=10)

    wins = [r for r in results if r[1]]
    assert len(wins) == 1, f"张数皮重闸不得双成：{results}"
    assert len(results) == 2

    rows = conn.execute(
        "SELECT * FROM outbound_formal WHERE shipment_code=?", (GATE_CODE,)
    ).fetchall()
    assert len(rows) == 1
    assert rows[0]["aligned"] == 1


def test_gate_lock_released_after_success(race_env):
    conn = race_env["conn"]
    user = race_env["user"]
    count_tare_gate.align_shipment(
        conn, user, shipment_code=GATE_CODE + "-B", bin_id=1, sheet_count=40, tare_kg=35.0
    )
    locks = conn.execute(
        "SELECT * FROM mutex_locks WHERE kind=?", (count_tare_gate.GATE_KIND,)
    ).fetchall()
    assert locks == []
