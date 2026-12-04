#!/usr/bin/env python3
"""tannbark-14 并发双请求脚本：张数皮重闸双成须红。

用法：python scripts/race_tb_f14_ledger.py [db_path]
退出码：0 = 一胜一红（闸正常）；1 = 双成或双败（闸失效）。
"""
from __future__ import annotations

import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend import count_tare_gate, store  # noqa: E402

GATE_CODE = "OUT-闸-脚本"


def main() -> int:
    db = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    conn = store.connect(db) if db else store.connect()
    store.bootstrap(conn)
    user = {"username": "tanner", "display_name": "鞣制工", "role": "工段长"}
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
                sheet_count=70,
                tare_kg=61.5,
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
    print(f"results={results}")
    if len(wins) == 1:
        print("OK 一胜一红，张数皮重闸守住")
        return 0
    print(f"RED 双成/双败={len(wins)}，闸失效")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
