"""张数皮重闸：出库张数与称重皮重必须同笔对齐（甲路径）。

甲路径：张数与皮重回写进入同一数据库事务，败则正式区保持无新行。
闸名固定「张数皮重闸」；并发双请求必须一胜一红。
"""
from __future__ import annotations

import hashlib
import sqlite3
import threading
from typing import Any

from backend import mutex, outbound_count_flow, policy, weigh_tare_flow

GATE_KIND = "张数皮重闸"

_local_locks: dict[str, threading.Lock] = {}
_local_guard = threading.Lock()


def _local_lock(key: str) -> threading.Lock:
    with _local_guard:
        if key not in _local_locks:
            _local_locks[key] = threading.Lock()
        return _local_locks[key]


def _ref_id(shipment_code: str) -> int:
    digest = hashlib.sha1(shipment_code.encode("utf-8")).hexdigest()
    return int(digest[:8], 16)


def align_shipment(
    conn: sqlite3.Connection,
    user: dict,
    *,
    shipment_code: str,
    bin_id: int,
    sheet_count: int,
    tare_kg: float,
    holder: str | None = None,
) -> dict[str, Any]:
    """甲路径唯一落库入口：同事务双写张数与皮重。"""
    shipment_code = policy.require_text(shipment_code, "出库单号")
    sheet_count = int(policy.require_positive(sheet_count, "出库张数"))
    tare_kg = policy.require_non_negative(tare_kg, "称重皮重")
    if not conn.execute("SELECT id FROM leather_bins WHERE id=?", (bin_id,)).fetchone():
        raise policy.RuleError("库位不存在")

    who = holder or user["username"]
    gate = _local_lock(f"gate:{shipment_code}")
    with gate:
        mutex.acquire(conn, GATE_KIND, _ref_id(shipment_code), who)
        try:
            existing = outbound_count_flow.formal_row(conn, shipment_code)
            if existing is not None:
                raise policy.RuleError("出库单已对齐，禁止重复双写")
            try:
                # 先落张数侧（未提交的暂存行），再落皮重侧并升正。
                outbound_count_flow.stage_count_side(
                    conn, shipment_code, bin_id, sheet_count, user["display_name"]
                )
                row = weigh_tare_flow.write_side(
                    conn, shipment_code, bin_id, tare_kg, sheet_count, user["display_name"]
                )
                conn.commit()
            except Exception:
                conn.rollback()
                raise
        finally:
            mutex.release(conn, GATE_KIND, _ref_id(shipment_code), who)
    return row


def outbound_summary(conn: sqlite3.Connection) -> dict[str, Any]:
    """总览口径：双边栏未升正一律「双影」，不得刷成「已平」假绿。"""
    items: list[dict[str, Any]] = []
    for row in outbound_count_flow.list_formal(conn):
        aligned = bool(
            row["aligned"]
            and row["sheet_count"] is not None
            and row["tare_kg"] is not None
        )
        items.append(
            {
                "shipment_code": row["shipment_code"],
                "bin_id": row["bin_id"],
                "sheet_count": row["sheet_count"],
                "tare_kg": row["tare_kg"],
                "aligned": aligned,
                "status": "已平" if aligned else "双影",
                "lane": "正式",
            }
        )
    shadow = conn.execute(
        "SELECT * FROM shadow_reconcile WHERE promoted=0 ORDER BY id"
    ).fetchall()
    for row in shadow:
        items.append(
            {
                "shipment_code": row["shipment_code"],
                "bin_id": None,
                "sheet_count": row["count_side"],
                "tare_kg": row["tare_side"],
                "aligned": False,
                "status": "双影",
                "lane": "影子对账匣",
            }
        )
    formal_aligned = all(i["aligned"] for i in items if i["lane"] == "正式")
    all_aligned = bool(items) and formal_aligned and not shadow
    return {
        "gate": GATE_KIND,
        "items": items,
        "shadow_pending": len(shadow),
        "all_aligned": all_aligned,
    }
