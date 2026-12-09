from dataclasses import dataclass
from copy import deepcopy
import json
from pathlib import Path


class SplitError(ValueError):
    pass


@dataclass
class Cluster:
    key: str
    task_ids: list[str]
    evidence: list[dict]
    hypothesis: str = ""
    split: str = "dev"


def load_dev_trace(path: str) -> list[dict]:
    """Đọc tệp UTF-8 JSONL tại path, trả danh sách object theo thứ tự tệp.

    Bỏ dòng trắng, tệp rỗng cho danh sách rỗng. Một dòng thiếu split hoặc
    có split khác dev làm hỏng cả lượt đọc và gây SplitError. Tệp thiếu gây
    OSError, JSON lỗi gây ValueError. Ví dụ 2 dòng dev và 1 dòng trắng cho 2 row.

    Xem docs/GUIDE.md § CP1, docs/CONTRACTS.md § Tác vụ và trace.
    """
    rows = []
    with Path(path).open(encoding="utf-8") as stream:
        for line in stream:
            if not line.strip():
                continue
            row = json.loads(line)
            if not isinstance(row, dict) or row.get("split") != "dev":
                raise SplitError("Trace chỉ được chứa object thuộc split dev")
            rows.append(row)
    return rows


def cluster_failures(rows: list[dict], min_size: int = 3) -> list[Cluster]:
    """Nhận trace dev và kích thước cụm tối thiểu, trả các Cluster tất định.

    Cụm dùng khóa family:tag đầu tiên, chỉ gồm tác vụ trượt, tính task_id
    duy nhất. Evidence lưu tối thiểu 2 event test_result thật dưới dạng
    {task_id, split, event}. hypothesis ban đầu rỗng. Loại cụm nhỏ hoặc
    thiếu evidence. Từ chối split khác dev bằng SplitError và min_size < 1
    bằng ValueError. Ví dụ 3 tác vụ cùng họ và tag đủ evidence tạo 1 cụm
    với min_size=3, còn 2 tác vụ tạo 0 cụm.

    Xem docs/GUIDE.md § CP1, docs/CONTRACTS.md § Hàm học viên.
    """
    if type(min_size) is not int or min_size < 1:
        raise ValueError("min_size phải là số nguyên dương")
    groups = {}
    for row in rows:
        if not isinstance(row, dict) or row.get("split") != "dev":
            raise SplitError("Chỉ được gom cụm từ trace dev")
        if row.get("passed") is not False or not row.get("failed_tags"):
            continue
        key = f"{row['family']}:{row['failed_tags'][0]}"
        tasks, evidence = groups.setdefault(key, (set(), {}))
        tasks.add(row["task_id"])
        for event in row.get("events", []):
            if isinstance(event, dict) and event.get("type") == "test_result":
                item = {"task_id": row["task_id"], "split": "dev", "event": deepcopy(event)}
                identity = json.dumps(item, sort_keys=True, ensure_ascii=False)
                evidence[identity] = item
    return [
        Cluster(key=key, task_ids=sorted(tasks),
                evidence=[evidence[item] for item in sorted(evidence)])
        for key, (tasks, evidence) in sorted(groups.items())
        if len(tasks) >= min_size and len(evidence) >= 2
    ]
