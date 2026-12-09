from pathlib import Path
from copy import deepcopy
from dataclasses import asdict
import json
import shutil

# Cho sẵn trong harness/proposals.py: schema Proposal, bộ đọc JSON nghiêm ngặt và
# hàm ghi diff cùng metadata. Nên đọc trước khi viết hai hàm bên dưới.
from harness.proposals import Proposal, parse_proposal, write_candidate_record


def build_reflection_prompt(clusters: list[dict], config_dir: Path, max_cards: int = 3) -> list[dict]:
    """Nhận các cụm dev và snapshot v0, trả messages chứa role và content.

    Message cuối có content là chuỗi JSON với 3 khóa split ("dev"), cards và
    config. Card lấy từ các cụm đầu danh sách theo đúng thứ tự nhận vào, tối
    đa min(3, max_cards) và không âm. Mỗi card có key, count (len task_ids) và
    events tóm tắt từ dev (chỉ giữ suite, passed, attempt, failed_tags).
    config ánh xạ đường dẫn tương đối (system_prompt.md, skills/*.md,
    memory.jsonl) sang nội dung của snapshot. Không gửi nội dung test hoặc
    metadata riêng của evaluator. Từ chối cụm ngoài dev
    bằng ValueError. Ví dụ 5 cụm dev với max_cards=9 cho tối đa 3 card.

    Xem docs/GUIDE.md § CP3, docs/CONTRACTS.md § Proposer.
    """
    if type(max_cards) is not int:
        raise ValueError("max_cards phải là số nguyên")
    for cluster in clusters:
        if cluster.get("split") != "dev" or any(
            item.get("split") != "dev" for item in cluster.get("evidence", [])
        ):
            raise ValueError("Proposer chỉ nhận bằng chứng dev")
    cards = []
    for cluster in clusters[:max(0, min(3, max_cards))]:
        events = [
            {key: deepcopy(item["event"][key])
             for key in ("suite", "passed", "attempt", "failed_tags") if key in item["event"]}
            for item in cluster.get("evidence", [])
        ]
        cards.append({"key": cluster["key"], "count": len(cluster["task_ids"]), "events": events})
    config_dir = Path(config_dir)
    paths = [config_dir / "system_prompt.md", *sorted((config_dir / "skills").glob("*.md")),
             config_dir / "memory.jsonl"]
    config = {}
    for path in paths:
        if path.is_symlink() or not path.resolve().is_relative_to(config_dir.resolve()):
            raise ValueError("Cấu hình không được chứa đường dẫn ngoài snapshot")
        config[path.relative_to(config_dir).as_posix()] = path.read_text(encoding="utf-8")
    return [
        {"role": "system", "content": (
            "Propose exactly one reusable instruction change based only on the supplied dev evidence. "
            "Return one JSON object with exactly these fields: change_type, target_file, content, "
            "target_cluster, hypothesis, predicted_delta_pp, predicted_token_change_pct. "
            "Use edit_prompt for system_prompt.md, add_skill for one new skills/*.md, or "
            "add_memory for 1-5 JSON objects appended to memory.jsonl. For edit_prompt, content "
            "must be the complete revised prompt. Predict pass-rate change in percentage points "
            "and token change in percent as finite numbers. Preserve the task contracts."
        )},
        {"role": "user", "content": json.dumps({"split": "dev", "cards": cards, "config": config},
                                                 ensure_ascii=False, allow_nan=False)},
    ]


def make_candidate(proposal: Proposal, base_dir: Path, out_dir: Path) -> Path:
    """Áp Proposal lên bản sao snapshot base_dir và trả đường dẫn out_dir.

    Tạo đúng 1 thay đổi cấu hình, rồi gọi write_candidate_record(out_dir,
    proposal, before, after) với nội dung trước và sau của target_file để ghi
    diff cạnh out_dir và results/candidate.json. edit_prompt và add_skill thay
    hoặc tạo cả tệp, add_memory nối vào cuối memory.jsonl. Không sửa
    state.json: checksum memory do bước release tính lại, sửa ở đây sẽ thành
    tệp đổi thứ hai và bị guard từ chối. Giữ nguyên các tệp khác. Từ chối ghi đè thư mục
    ứng viên, skill trùng và thay đổi rỗng bằng ValueError. Lỗi đọc hoặc ghi
    có thể gây OSError. Ví dụ nối 3 dòng memory chỉ đổi 1 tệp và sinh 1 diff.

    Xem docs/GUIDE.md § CP3, docs/CONTRACTS.md § Proposer.
    """
    proposal = parse_proposal(json.dumps(asdict(proposal), ensure_ascii=False, allow_nan=False))
    base_dir, out_dir = Path(base_dir), Path(out_dir)
    if out_dir.exists() or out_dir.is_symlink():
        raise ValueError("Không ghi đè thư mục ứng viên")
    if out_dir.resolve().is_relative_to(base_dir.resolve()):
        raise ValueError("Ứng viên phải nằm ngoài snapshot gốc")
    if base_dir.is_symlink() or any(p.is_symlink() for p in base_dir.rglob("*")):
        raise ValueError("Snapshot gốc không được chứa symlink")
    source = base_dir / proposal.target_file
    if proposal.change_type == "add_skill" and source.exists():
        raise ValueError("Skill đã tồn tại")
    before = source.read_text(encoding="utf-8") if source.exists() else ""
    content = proposal.content.replace("\r\n", "\n").replace("\r", "\n")
    if proposal.change_type == "add_memory":
        after = before + ("\n" if before and not before.endswith("\n") else "") + content.strip() + "\n"
    else:
        after = content
    if before == after:
        raise ValueError("Đề xuất không tạo thay đổi")
    shutil.copytree(base_dir, out_dir)
    target = out_dir / proposal.target_file
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(after, encoding="utf-8", newline="\n")
    write_candidate_record(out_dir, proposal, before, after)
    return out_dir
