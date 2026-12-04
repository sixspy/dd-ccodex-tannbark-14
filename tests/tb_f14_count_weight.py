"""tannbark-14 · 甲路径：出库张数与称重皮重必须同笔对齐。

夹具「张数与皮重双影」复现事故：正式区已有一边脏行，另一笔只在影子对账匣。
甲路径：张数与皮重回写进入同一数据库事务；败则正式区保持无新行。
"""
from __future__ import annotations

import pytest

from backend import count_tare_gate, outbound_count_flow, store, weigh_tare_flow

INCIDENT_CODE = "OUT-双影-甲"
SHADOW_CODE = "OUT-双影-影匣"
NEW_CODE = "OUT-甲-新笔"


def _ts() -> str:
    return "2026-12-04T00:00:00+00:00"


@pytest.fixture()
def double_shadow(tmp_path):
    """张数与皮重双影：一边正式脏行 + 一笔沉在影子对账匣。"""
    path = tmp_path / "tb14_count_weight.db"
    conn = store.connect(path)
    store.bootstrap(conn)
    conn.execute(
        """
        INSERT INTO outbound_formal
        (shipment_code, bin_id, sheet_count, tare_kg, aligned, operator, created_at)
        VALUES (?, ?, ?, NULL, 0, ?, ?)
        """,
        (INCIDENT_CODE, 1, 120, "夜班", _ts()),
    )
    conn.execute(
        """
        INSERT INTO shadow_reconcile
        (shipment_code, count_side, tare_side, source, promoted, created_at)
        VALUES (?, ?, ?, ?, 0, ?)
        """,
        (SHADOW_CODE, 90, 84.0, "交接簿", _ts()),
    )
    conn.commit()
    user = {"username": "tanner", "display_name": "鞣制工", "role": "工段长"}
    yield {"conn": conn, "path": path, "user": user}
    conn.close()


def test_fixture_reproduces_double_shadow(double_shadow):
    conn = double_shadow["conn"]
    rows = outbound_count_flow.list_formal(conn)
    dirty = next(r for r in rows if r["shipment_code"] == INCIDENT_CODE)
    assert dirty["tare_kg"] is None and dirty["aligned"] == 0

    summary = count_tare_gate.outbound_summary(conn)
    incident = next(i for i in summary["items"] if i["shipment_code"] == INCIDENT_CODE)
    assert incident["status"] == "双影"
    assert incident["aligned"] is False


def test_failed_alignment_leaves_formal_without_new_rows(double_shadow, monkeypatch):
    """甲失败测：不得只写一边正式脏行；正式区保持无新行。"""
    conn = double_shadow["conn"]
    user = double_shadow["user"]
    before = conn.execute("SELECT COUNT(*) FROM outbound_formal").fetchone()[0]

    def _boom(*_args, **_kwargs):
        raise RuntimeError("称重皮重侧落笔失败")

    monkeypatch.setattr(weigh_tare_flow, "write_side", _boom)
    with pytest.raises(RuntimeError):
        count_tare_gate.align_shipment(
            conn,
            user,
            shipment_code=NEW_CODE,
            bin_id=1,
            sheet_count=80,
            tare_kg=70.2,
        )

    after = conn.execute("SELECT COUNT(*) FROM outbound_formal").fetchone()[0]
    assert after == before, "事务失败后正式区不得新增任何行"
    assert not any(
        r["shipment_code"] == NEW_CODE for r in outbound_count_flow.list_formal(conn)
    )
    # 正式区不得出现只落一边的脏行
    one_side = [
        r
        for r in outbound_count_flow.list_formal(conn)
        if r["shipment_code"] == NEW_CODE
        and (r["sheet_count"] is None or r["tare_kg"] is None)
    ]
    assert one_side == []


def test_happy_path_writes_both_sides_atomically(double_shadow):
    conn = double_shadow["conn"]
    user = double_shadow["user"]
    count_tare_gate.align_shipment(
        conn,
        user,
        shipment_code=NEW_CODE,
        bin_id=1,
        sheet_count=80,
        tare_kg=70.2,
    )
    row = conn.execute(
        "SELECT * FROM outbound_formal WHERE shipment_code=?", (NEW_CODE,)
    ).fetchone()
    assert row is not None
    assert row["sheet_count"] == 80
    assert row["tare_kg"] == pytest.approx(70.2)
    assert row["aligned"] == 1


def test_single_side_write_is_refused(double_shadow):
    """禁单边：只落张数或只落皮重，正式区都不允许。"""
    conn = double_shadow["conn"]
    user = double_shadow["user"]
    with pytest.raises(Exception):
        outbound_count_flow.write_side(conn, NEW_CODE, 1, 80)
        conn.commit()
    conn.rollback()
    assert not any(
        r["shipment_code"] == NEW_CODE for r in outbound_count_flow.list_formal(conn)
    )
