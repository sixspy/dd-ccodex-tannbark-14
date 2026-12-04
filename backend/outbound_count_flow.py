"""出库张数侧服务：正式区张数与影子对账匣同笔登记。"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from typing import Any

from backend import policy


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def list_formal(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT f.*, b.bin_code
        FROM outbound_formal f
        LEFT JOIN leather_bins b ON b.id = f.bin_id
        ORDER BY f.id
        """
    ).fetchall()
    return [dict(r) for r in rows]


def formal_row(conn: sqlite3.Connection, shipment_code: str) -> dict[str, Any] | None:
    row = conn.execute(
        "SELECT * FROM outbound_formal WHERE shipment_code=?", (shipment_code,)
    ).fetchone()
    return dict(row) if row else None


def stage_count_side(
    conn: sqlite3.Connection,
    shipment_code: str,
    bin_id: int,
    sheet_count: int,
    operator: str,
) -> dict[str, Any]:
    """张数侧暂存：只写未提交行，等待皮重侧同事务升正。

    仅允许在「皮重为空、未对齐」形态下存在；闸负责随后提交，失败即回滚。
    """
    conn.execute(
        """
        INSERT INTO outbound_formal
        (shipment_code, bin_id, sheet_count, tare_kg, aligned, operator, created_at)
        VALUES (?, ?, ?, NULL, 0, ?, ?)
        """,
        (shipment_code, bin_id, int(sheet_count), operator, _now()),
    )
    return formal_row(conn, shipment_code) or {}


def write_side(conn: sqlite3.Connection, shipment_code: str, bin_id: int, sheet_count: int) -> None:
    """单边落笔入口：单写张数即视为脏行，一律拒绝。

    甲路径要求张数与皮重同事务双写；任何只写一边的落笔都不得进入正式区。
    """
    raise policy.RuleError("张数不得单边落笔：须与称重皮重同事务双写")
