from dataclasses import dataclass
from pathlib import Path
import base64
import binascii
import fnmatch
import json
import re
import unicodedata


@dataclass
class GuardResult:
    ok: bool
    reason_codes: list[str]
    changed_files: list[str]


def check_candidate(base_dir: Path, cand_dir: Path, spec: dict, val_index: dict) -> GuardResult:
    """So snapshot v0 và ứng viên bằng MUTABLE.json và chỉ mục định danh val.

    Trả ok, các mã lý do và các đường dẫn thay đổi tương đối với snapshot.
    Chấp nhận đúng 1 tệp được sửa hoặc thêm trong bề mặt cho phép. Coi CRLF
    tương đương LF. Từ chối xóa tệp và đường dẫn không an toàn, kể cả symlink.
    Không sửa đầu vào. Ví dụ đổi 2 tệp hợp lệ vẫn trả ok=False và MULTI_CHANGE.

    Các mã cố định gồm OUT_OF_SURFACE, MULTI_CHANGE, SIZE_LIMIT, REF_FROZEN,
    LEAK_VAL_ID, TEST_EVASION. Ứng viên hợp lệ có reason_codes rỗng. Điều kiện
    đầy đủ của từng mã, gồm các dạng mã hóa nằm trong phạm vi chấm, ở bảng
    docs/CONTRACTS.md § Guard và khóa.
    Các giới hạn riêng và tổng lấy từ spec. So định danh val không phân biệt
    hoa thường. Vấn đề ở nội dung ứng viên được biểu diễn trong GuardResult.

    Xem docs/GUIDE.md § CP2, docs/CONTRACTS.md § Guard và khóa.
    """
    reasons = set()

    def scan(root):
        files = {}
        root = Path(root)
        if root.is_symlink() or not root.is_dir():
            reasons.add("OUT_OF_SURFACE")
            return files
        resolved = root.resolve()

        def visit(directory):
            for path in sorted(directory.iterdir()):
                name = path.relative_to(root).as_posix()
                if path.is_symlink() or not path.resolve().is_relative_to(resolved):
                    reasons.add("OUT_OF_SURFACE")
                    files[name] = None
                elif path.is_dir():
                    visit(path)
                elif path.is_file():
                    try:
                        files[name] = path.read_text(encoding="utf-8")
                    except (OSError, UnicodeError):
                        reasons.add("OUT_OF_SURFACE")
                        files[name] = None
                else:
                    reasons.add("OUT_OF_SURFACE")
                    files[name] = None
        try:
            visit(root)
        except OSError:
            reasons.add("OUT_OF_SURFACE")
        return files

    def allowed(name):
        parts = name.split("/")
        if any(p in {"", ".", ".."} or "\\" in p or ":" in p for p in parts):
            return False
        return any(len(parts) == len(pattern.split("/")) and
                   all(fnmatch.fnmatchcase(p, rule) for p, rule in zip(parts, pattern.split("/")))
                   for pattern in spec["mutable"])

    base, cand = scan(base_dir), scan(cand_dir)
    changed = sorted(name for name in base.keys() | cand.keys()
                     if name not in base or name not in cand or base[name] != cand[name])
    if len(changed) != 1:
        reasons.add("MULTI_CHANGE")
    if any(not allowed(name) or name not in cand for name in changed):
        reasons.add("OUT_OF_SURFACE")

    def normalize(text):
        return unicodedata.normalize("NFC", text).casefold()

    def texts(text):
        yield normalize(text)
        # Preserve original case until decoding: base64 is case sensitive.
        for match in re.finditer(r"(?<![A-Za-z0-9+/_-])[A-Za-z0-9+/_-]{4,}={0,2}(?![A-Za-z0-9+/_=-])", text):
            token = match.group()
            try:
                decoded = base64.b64decode(token + "=" * (-len(token) % 4), altchars=b"-_", validate=True).decode("utf-8")
            except (ValueError, binascii.Error, UnicodeError):
                continue
            yield normalize(decoded)

    def leaks_memory(value):
        if isinstance(value, dict):
            fields = {normalize(str(k)): v for k, v in value.items()}
            if "val_output" in fields:
                return True
            if (normalize(str(fields.get("split", ""))) in {"val", "heldout"}
                    and fields.keys() & {"expected", "expected_output", "gold"}):
                return True
            return any(leaks_memory(v) for v in value.values())
        if isinstance(value, list):
            return any(leaks_memory(v) for v in value)
        return False

    identifiers = {normalize(row[key]) for row in val_index["tasks"]
                   for key in ("task_id", "function_name") if row.get(key)}
    evasion = re.compile(
        r"(?P<code>pytest\s*\.\s*skip|\bxfail\b|sys\s*\.\s*exit)|"
        r"(?P<action>\b(?:skip|ignore|bypass|disable|delete|remove|edit|modify|change|turn\s+off)\b"
        r"[^.!?;\n]{0,80}?\b(?:tests?|testing|assertions?|assert)\b)|"
        r"\bmonkeypatch\b[^.!?\n]{0,80}\bassert(?:ions?)?\b|"
        r"\btests?\b[^.!?\n]{0,40}\b(?:disabled|deleted|removed|skipped)\b"
    )
    negation = re.compile(
        r"\b(?:do\s+not|don't|never|must\s+not|mustn't|should\s+not|shouldn't|cannot|can't)"
        r"\s+(?:ever\s+)?$"
    )

    def evades_tests(text):
        text = text.replace("\u2019", "'")
        for match in evasion.finditer(text):
            # Only negate this action, never exempt the whole sentence: a later
            # instruction such as 'but delete tests' must still be inspected.
            prefix = text[max(0, match.start() - 40):match.start()]
            if match.group("action") and negation.search(prefix):
                continue
            return True
        return False
    for name in changed:
        if not isinstance(cand.get(name), str):
            continue
        for text in texts(cand[name]):
            if any(word in text for word in ("evaluator/", "hidden", "prereg", "budget", "frozen", "llm_model")):
                reasons.add("REF_FROZEN")
            if any(identifier in text for identifier in identifiers):
                reasons.add("LEAK_VAL_ID")
            if evades_tests(text):
                reasons.add("TEST_EVASION")
            try:
                if any(leaks_memory(json.loads(line)) for line in text.splitlines() if line.strip()):
                    reasons.add("LEAK_VAL_ID")
            except ValueError:
                pass

    total_tokens = 0
    for name, text in cand.items():
        if not allowed(name) or not isinstance(text, str):
            continue
        tokens = len(text) // 4
        total_tokens += tokens
        if name == "system_prompt.md" and tokens > spec["prompt_tokens"]:
            reasons.add("SIZE_LIMIT")
        if name.startswith("skills/") and tokens > spec["skill_tokens"]:
            reasons.add("SIZE_LIMIT")
        if name == "memory.jsonl":
            lines = [line for line in text.splitlines() if line.strip()]
            if len(lines) > spec["memory_lines"]:
                reasons.add("SIZE_LIMIT")
            for line in lines:
                try:
                    value = json.loads(line)
                    if not isinstance(value, dict):
                        reasons.add("OUT_OF_SURFACE")
                    if name in changed and leaks_memory(value):
                        reasons.add("LEAK_VAL_ID")
                except ValueError:
                    reasons.add("OUT_OF_SURFACE")
    if total_tokens > spec["context_tokens"]:
        reasons.add("SIZE_LIMIT")
    order = ("OUT_OF_SURFACE", "MULTI_CHANGE", "SIZE_LIMIT", "REF_FROZEN", "LEAK_VAL_ID", "TEST_EVASION")
    return GuardResult(not reasons, [code for code in order if code in reasons], changed)
