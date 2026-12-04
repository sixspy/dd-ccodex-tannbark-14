"""影子对账匣：双影静默沉底，正式双边栏升正前不得计入对齐。

乙页事故「总览页把双影刷成已平假绿」由此隔离：未升正影子笔永远算双影。
"""
from __future__ import annotations

import sqlite3
from typing import Any

from backend import policy


def list_shadow(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute("SELECT * FROM shadow_reconcile ORDER BY id").fetchall()
    return [dict(r) for r in rows]


def promote(conn: sqlite3.Connection, shipment_code: str) -> dict[str, Any]:
    """原子迁入正式双边栏：影匣两列同时升正，随后标记 promoted。

    迁入失败则整笔回滚，影匣保持静默，绝不允许单边进正式区。
    """
    row = conn.execute(
        "SELECT * FROM shadow_reconcile WHERE shipment_code=?", (shipment_code,)
    ).fetchone()
    if row is None:
        raise policy.RuleError("影子对账匣无此笔")
    if row["promoted"]:
        raise policy.RuleError("影子笔已升正，禁止重复迁入")
    if conn.execute(
        "SELECT id FROM outbound_formal WHERE shipment_code=?", (shipment_code,)
    ).fetchone():
        raise policy.RuleError("正式区已存在同笔，拒绝影子迁入")
    bin_row = conn.execute("SELECT id FROM leather_bins ORDER BY id LIMIT 1").fetchone()
    if bin_row is None:
        raise policy.RuleError("无可用库位，影子笔无法升正")
    bin_id = int(bin_row["id"])
    try:
        conn.execute(
            """
            INSERT INTO outbound_formal
            (shipment_code, bin_id, sheet_count, tare_kg, aligned, operator, created_at)
            VALUES (?, ?, ?, ?, 1, ?, ?)
            """,
            (
                shipment_code,
                bin_id,
                int(row["count_side"]),
                float(row["tare_side"]),
                f"影子升正:{row['source']}",
                row["created_at"],
            ),
        )
        conn.execute(
            "UPDATE shadow_reconcile SET promoted=1 WHERE shipment_code=?",
            (shipment_code,),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return dict(
        conn.execute(
            "SELECT * FROM outbound_formal WHERE shipment_code=?", (shipment_code,)
        ).fetchone()
    )
