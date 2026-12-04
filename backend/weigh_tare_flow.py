"""称重皮重侧服务：与出库张数同笔对齐后写入正式区。"""
from __future__ import annotations

import sqlite3
from typing import Any

from backend import policy


def write_side(
    conn: sqlite3.Connection,
    shipment_code: str,
    bin_id: int,
    tare_kg: float,
    sheet_count: int,
    operator: str,
) -> dict[str, Any]:
    """皮重侧落笔：在既有张数暂存行上补齐皮重并对齐升正。

    必须与张数侧同处一个事务；张数侧未暂存则拒绝，杜绝单边落笔。
    """
    tare_kg = policy.require_non_negative(tare_kg, "称重皮重")
    row = conn.execute(
        "SELECT * FROM outbound_formal WHERE shipment_code=?", (shipment_code,)
    ).fetchone()
    if row is None or row["sheet_count"] is None:
        raise policy.RuleError("称重皮重侧找不到同笔张数暂存行，禁止单边落笔")
    if int(row["sheet_count"]) != int(sheet_count):
        raise policy.RuleError("张数侧与皮重侧同笔不一致，拒绝对齐")
    conn.execute(
        """
        UPDATE outbound_formal
        SET tare_kg=?, aligned=1, operator=?
        WHERE shipment_code=? AND aligned=0
        """,
        (float(tare_kg), operator, shipment_code),
    )
    return dict(
        conn.execute(
            "SELECT * FROM outbound_formal WHERE shipment_code=?", (shipment_code,)
        ).fetchone()
    )
