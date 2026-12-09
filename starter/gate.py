# Cho sẵn: TraceRow.from_dict (harness/contracts.py) kiểm schema, kiểu và token
# của một dòng trace. paired_bootstrap_ci (harness/stats.py) cố định cách lấy mẫu.
from harness.contracts import TraceRow
from harness.stats import paired_bootstrap_ci
from math import comb


class EvidenceError(ValueError):
    pass


def check_integrity(base: list[dict], cand: list[dict], lock: dict) -> None:
    """Nhận hai trace val và khóa tương ứng, trả None khi bằng chứng hợp lệ.

    lock có tasks (map task_id sang sha256, protected, family), lock_hash,
    base_hash, cand_hash, evaluator_hash, budget_hash. Mọi vi phạm sau, và mọi
    dòng làm TraceRow.from_dict ném lỗi, đều gây EvidenceError:

    1. Mỗi nhánh có đúng tập task_id của lock, không thiếu, trùng hoặc thừa.
    2. split là "val", version là "v0" ở base và "v1" ở cand.
    3. config_hash bằng base_hash hoặc cand_hash theo nhánh; task_hash, family,
       protected khớp mục tác vụ; evaluator_hash, budget_hash, lock_hash khớp.
    4. usage.call_ids là list gồm 1 đến 3 phần tử khác nhau.
    5. Cả hai nhánh cùng một bộ (mode, model, seed, run_id).
    6. pair_order: sắp task_id, cặp thứ i (từ 0) dùng hai số 2i và 2i+1. i chẵn
       thì v0 nhận 2i, i lẻ thì v1 nhận 2i. Ví dụ task a: v0=0, v1=1; task b:
       v1=2, v0=3.

    Ví dụ 39 trong 40 task_id là lỗi, CLI ghi ERROR và thoát 2.

    Xem docs/GUIDE.md § CP4, docs/CONTRACTS.md § Bằng chứng gate.
    """
    try:
        tasks = lock["tasks"]
        if not tasks:
            raise EvidenceError("Khóa không có tác vụ")
        conditions = set()
        for rows, version, config in ((base, "v0", lock["base_hash"]),
                                      (cand, "v1", lock["cand_hash"])):
            ids = [row["task_id"] for row in rows]
            if len(ids) != len(set(ids)) or set(ids) != set(tasks):
                raise EvidenceError("Tập task_id thiếu, thừa hoặc trùng so với khóa")
            positions = {task_id: i for i, task_id in enumerate(sorted(tasks))}
            for row in rows:
                TraceRow.from_dict(row)
                task = tasks[row["task_id"]]
                expected = {"split": "val", "version": version, "config_hash": config,
                            "task_hash": task["sha256"], "family": task["family"],
                            "protected": task["protected"],
                            **{key: lock[key] for key in ("evaluator_hash", "budget_hash", "lock_hash")}}
                if any(row[key] != value for key, value in expected.items()):
                    raise EvidenceError("Metadata hoặc hash trace không khớp khóa")
                calls = row["usage"].get("call_ids")
                if (not isinstance(calls, list) or not 1 <= len(calls) <= 3
                        or not all(isinstance(call, str) and call for call in calls)
                        or len(set(calls)) != len(calls)):
                    raise EvidenceError("usage.call_ids phải có 1–3 định danh khác nhau")
                if not all(isinstance(row[key], str) and row[key] for key in ("mode", "model", "run_id")):
                    raise EvidenceError("Thiếu điều kiện lượt chạy")
                conditions.add((row["mode"], row["model"], row["seed"], row["run_id"]))
                i = positions[row["task_id"]]
                first = "v0" if i % 2 == 0 else "v1"
                if type(row["pair_order"]) is not int or row["pair_order"] != 2 * i + (version != first):
                    raise EvidenceError("Thứ tự chạy không xen kẽ đúng theo cặp")
        if len(conditions) != 1:
            raise EvidenceError("Hai nhánh không cùng mode, model, seed và run_id")
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        if isinstance(exc, EvidenceError):
            raise
        raise EvidenceError(f"Bằng chứng sai hợp đồng: {exc}") from exc


def paired_table(base, cand, protected: set[str]) -> dict:
    """Nhận hai trace đã kiểm và tập ID protected, trả bảng kết quả ghép cặp.

    Khóa kết quả gồm n11, b, c, n00, c_protected và flips. Ghép theo task_id
    dù thứ tự list khác nhau. Không có cặp đổi kết quả thì flips rỗng.
    Ví dụ 2 cặp từ trượt thành đạt và 1 cặp protected từ đạt thành trượt
    cho b=2, c=1, c_protected=1. Bằng chứng lỗi thuộc check_integrity.

    Xem docs/STATS.md § Bảng ghép cặp.
    """
    after = {row["task_id"]: row for row in cand}
    table = {"n11": 0, "b": 0, "c": 0, "n00": 0, "c_protected": 0, "flips": []}
    for row in sorted(base, key=lambda item: item["task_id"]):
        other = after[row["task_id"]]
        key = ("n11" if other["passed"] else "c") if row["passed"] else ("b" if other["passed"] else "n00")
        table[key] += 1
        if key in {"b", "c"}:
            important = row["task_id"] in protected
            table["c_protected"] += int(key == "c" and important)
            table["flips"].append({"task_id": row["task_id"], "family": row["family"],
                                   "direction": key, "protected": important})
    return table


def mcnemar_exact(b: int, c: int) -> float:
    """Nhận số nguyên không âm b, c và trả xác suất McNemar exact hai phía.

    Giá trị nằm trong [0, 1]. Không có cặp bất đồng thì p=1. Đầu vào ngoài
    miền gây ValueError. Ví dụ b=10, c=4 cho p xấp xỉ 0,1796.

    Xem docs/STATS.md § McNemar exact.
    """
    if any(type(value) is not int or value < 0 for value in (b, c)):
        raise ValueError("b và c phải là số nguyên không âm")
    m = b + c
    return min(1.0, 2 * sum(comb(m, i) for i in range(min(b, c) + 1)) / (2 ** m))


def decide(stats: dict, prereg: dict) -> tuple[str, list[str]]:
    """Nhận thống kê val hợp lệ và ngưỡng khóa, trả quyết định cùng lý do.

    ACCEPT khi thỏa mọi ngưỡng gate, danh sách lý do khi đó rỗng hoặc chứa
    ghi chú. REJECT trả đúng một chuỗi tiếng Việt cho mỗi ngưỡng bị vi phạm,
    chỉ áp alpha nếu require_significance bật. Giá trị bằng
    ngưỡng được chấp nhận. Ví dụ gain=3 với min_net_gain=4 cho REJECT,
    CLI thoát 1. EvidenceError và ERROR thuộc bước kiểm bằng chứng.

    Xem docs/BENCHMARK.md § Ngưỡng, docs/CONTRACTS.md § Bằng chứng gate.
    """
    checks = [
        (stats["b"] - stats["c"] < prereg["min_net_gain"], "Mức tăng ròng thấp hơn min_net_gain"),
        (stats["c"] > prereg["max_broken"], "Số bài hồi quy vượt max_broken"),
        (stats["c_protected"] > prereg["max_protected_broken"], "Hồi quy protected vượt max_protected_broken"),
        (stats["critical"] > prereg["max_critical"], "Lỗi nghiêm trọng vượt max_critical"),
        (stats["token_increase_pct"] > prereg["max_token_increase_pct"], "Token tăng vượt max_token_increase_pct"),
    ]
    if prereg["require_significance"]:
        checks.append((stats["p_value"] > prereg["alpha"], "p-value vượt alpha"))
    reasons = [reason for failed, reason in checks if failed]
    return ("REJECT" if reasons else "ACCEPT", reasons)
