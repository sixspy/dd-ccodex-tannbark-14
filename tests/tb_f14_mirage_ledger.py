"""tannbark-14 · 乙路径事故面：总览页不得把「双影」刷成「已平」假绿。

影子对账匣只准静默沉底，正式双边栏升正前总览页必须维持「双影」红灯。
"""
from __future__ import annotations

import pytest

from backend import count_tare_gate, shadow_reconcile_flow, store

INCIDENT_CODE = "OUT-双影-乙"
SHADOW_CODE = "OUT-双影-影匣"


def _ts() -> str:
    return "2026-12-04T00:00:00+00:00"


@pytest.fixture()
def mirage(tmp_path):
    path_conn = store.connect(tmp_path / "tb14_mirage.db")
    store.bootstrap(path_conn)
    # 正式区：张数已落、皮重为空 —— 非法单边走光
    path_conn.execute(
        """
        INSERT INTO outbound_formal
        (shipment_code, bin_id, sheet_count, tare_kg, aligned, operator, created_at)
        VALUES (?, ?, ?, NULL, 0, ?, ?)
        """,
        (INCIDENT_CODE, 1, 120, "夜班", _ts()),
    )
    # 影子对账匣：与正式同笔的双影
    path_conn.execute(
        """
        INSERT INTO shadow_reconcile
        (shipment_code, count_side, tare_side, source, promoted, created_at)
        VALUES (?, ?, ?, ?, 0, ?)
        """,
        (SHADOW_CODE, 90, 84.0, "交接簿", _ts()),
    )
    path_conn.commit()
    user = {"username": "tanner", "display_name": "鞣制工", "role": "工段长"}
    yield {"conn": path_conn, "user": user}
    path_conn.close()


def test_overview_keeps_double_shadow_red(mirage):
    summary = count_tare_gate.outbound_summary(mirage["conn"])
    item = next(i for i in summary["items"] if i["shipment_code"] == INCIDENT_CODE)
    assert item["status"] == "双影"
    assert item["aligned"] is False
    assert summary["all_aligned"] is False


def test_shadow_lane_never_silently_promotes(mirage):
    conn = mirage["conn"]
    rows = shadow_reconcile_flow.list_shadow(conn)
    assert all(r["promoted"] == 0 for r in rows)
    # 未升正前，影子笔不得算入正式对齐
    formal_codes = {
        r["shipment_code"]
        for r in conn.execute(
            "SELECT shipment_code FROM outbound_formal WHERE aligned=1"
        ).fetchall()
    }
    assert SHADOW_CODE not in formal_codes


def test_promotion_is_atomic_and_flips_overview(mirage):
    """影子双升：原子迁入正式双边栏后，总览才可转绿。"""
    conn = mirage["conn"]
    shadow_reconcile_flow.promote(conn, SHADOW_CODE)
    assert conn.execute(
        "SELECT COUNT(*) FROM shadow_reconcile WHERE shipment_code=? AND promoted=1",
        (SHADOW_CODE,),
    ).fetchone()[0] == 1
    row = conn.execute(
        "SELECT * FROM outbound_formal WHERE shipment_code=?", (SHADOW_CODE,)
    ).fetchone()
    assert row is not None
    assert row["sheet_count"] == 90
    assert row["tare_kg"] == pytest.approx(84.0)
    assert row["aligned"] == 1
