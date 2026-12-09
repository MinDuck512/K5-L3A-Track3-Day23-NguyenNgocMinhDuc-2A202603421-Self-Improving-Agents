from pathlib import Path
import shutil
import tempfile

# Giữ nguyên tên smoke ở mức module: test thay hàm này bằng bản giả.
# Cho sẵn thêm: harness.registry_ops.snapshot(registry_dir, version) kiểm schema
# state, checksum memory và manifest <version>.sha256.json; harness.contracts có
# file_hash, tree_hash, write_json, atomic_text; tools.lock có verify.
from harness.registry_ops import ReleaseBlocked, smoke, smoke_label
from harness.registry_ops import snapshot
from harness.contracts import atomic_text, file_hash, read_json, tree_hash, write_json
from tools.lock import candidate_path, verify


def release(version: str, gate_report: Path, lock: Path, approve: bool) -> dict:
    """Nhận phiên bản v1, đường dẫn biên bản gate, lock và phê duyệt tường minh.

    lock là <workspace>/results/lock.json, vì vậy workspace = lock.parent.parent
    và registry = workspace/"versions". Trình tự:

    1. Chặn khi approve khác True hoặc version khác "v1".
    2. tools.lock.verify(workspace, lock) xác minh ứng viên và PREREG còn khớp.
    3. Biên bản gate phải ACCEPT, exit_code 0, lock_hash bằng file_hash(lock),
       cand_hash và prereg_hash khớp lock.
    4. Chép candidates/<tên trong lock> sang thư mục tạm, ghi lại
       state.json.memory_sha256 = file_hash(memory.jsonl).
    5. smoke(thư mục tạm, workspace) trả {"passed": 3, "total": 3} mới đi tiếp.
    6. Tạo versions/v1 (đã có mà tree_hash khác thì chặn), ghi
       versions/v1.sha256.json = {"snapshot_hash": ...}, rồi atomic_text ACTIVE.

    Trả {"active": "v1", "smoke": "3/3", "snapshot_hash": ...}; smoke là chuỗi
    do smoke_label tạo. Mọi điều kiện không đạt ném ReleaseBlocked và giữ
    ACTIVE. Ví dụ smoke 2/3 chặn phát hành v1.

    Xem docs/GUIDE.md § CP5, docs/CONTRACTS.md § Registry.
    """
    if approve is not True or version != "v1":
        raise ReleaseBlocked("Cần phê duyệt tường minh và phiên bản v1")
    try:
        lock = Path(lock).resolve()
        workspace = lock.parent.parent
        registry = workspace / "versions"
        locked = verify(workspace, lock)
        report = read_json(gate_report)
        if (report.get("decision") != "ACCEPT" or type(report.get("exit_code")) is not int
                or report["exit_code"] != 0 or report.get("lock_hash") != file_hash(lock)
                or any(report.get(key) != locked[key] for key in ("cand_hash", "prereg_hash"))):
            raise ReleaseBlocked("Gate phải ACCEPT và khớp khóa ứng viên")
        with tempfile.TemporaryDirectory(prefix=".release-", dir=registry) as folder:
            staged = Path(folder) / "v1"
            shutil.copytree(candidate_path(workspace, locked["candidate"]), staged)
            state = read_json(staged / "state.json")
            if state.get("state_schema") != 1 or state.get("trace_schema") != 1:
                raise ReleaseBlocked("Schema state không tương thích")
            state["memory_sha256"] = file_hash(staged / "memory.jsonl")
            write_json(staged / "state.json", state)
            result = smoke(staged, workspace)
            if result != {"passed": 3, "total": 3}:
                raise ReleaseBlocked("Smoke phải đạt 3/3 trước khi release")
            verify(workspace, lock)
            hashed = tree_hash(staged)
            destination = registry / version
            if destination.exists() or destination.is_symlink():
                if tree_hash(destination) != hashed:
                    raise ReleaseBlocked("Snapshot v1 đã tồn tại với nội dung khác")
            else:
                staged.rename(destination)
            write_json(registry / "v1.sha256.json", {"snapshot_hash": hashed})
        atomic_text(registry / "ACTIVE", "v1\n")
        return {"active": "v1", "smoke": smoke_label(result), "snapshot_hash": hashed}
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
        if isinstance(exc, ReleaseBlocked):
            raise
        raise ReleaseBlocked(f"Không thể release: {exc}") from exc


def rollback(to: str, registry_dir: Path) -> dict:
    """Nhận phiên bản đích và thư mục registry, trả biên bản khôi phục.

    snapshot(registry_dir, to) kiểm snapshot và state trước, sau đó
    smoke(đường dẫn snapshot) phải đạt, cuối cùng mới đổi ACTIVE nguyên tử bằng
    atomic_text. registry_dir có thể là bản nháp ngoài versions/, smoke mặc
    định lấy tác vụ từ workspace của lab. Trả active, smoke (chuỗi "3/3"),
    state_restored, state_sha256 (file_hash của state.json), memory_sha256
    (giá trị trong state). Nếu ACTIVE đã đúng đích, không ghi lại con trỏ và
    trả cùng biên bản. Snapshot thiếu, lỗi schema hoặc smoke trượt gây
    ReleaseBlocked. Ví dụ v1 về v0 cho active="v0", state_restored=True.

    Xem docs/GUIDE.md § CP5, docs/CONTRACTS.md § Registry.
    """
    try:
        registry_dir = Path(registry_dir)
        path, state = snapshot(registry_dir, to)
        result = smoke(path)
        if result != {"passed": 3, "total": 3}:
            raise ReleaseBlocked("Smoke phải đạt 3/3 trước khi rollback")
        # Revalidate after smoke before changing the pointer.
        snapshot(registry_dir, to)
        active = registry_dir / "ACTIVE"
        if active.read_text(encoding="utf-8").strip() != to:
            atomic_text(active, to + "\n")
        return {"active": to, "smoke": smoke_label(result), "state_restored": True,
                "state_sha256": file_hash(path / "state.json"),
                "memory_sha256": state["memory_sha256"]}
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
        if isinstance(exc, ReleaseBlocked):
            raise
        raise ReleaseBlocked(f"Không thể rollback: {exc}") from exc
