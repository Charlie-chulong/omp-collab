#!/usr/bin/env python3
"""只读查询本机 OMP Desktop 会话元数据与底层 JSONL 对话摘要（支持离线兜底）。

用法:
    python -X utf8 read_session.py <agent-id-or-prefix> [--tail N] [--max-chars M]
"""

import argparse
import json
import os
import sys
from pathlib import Path


def resolve_local_file(root: Path, candidate: Path, suffix: str) -> Path | None:
    """Only follow a metadata or history path within its designated directory."""
    try:
        resolved_root = root.resolve(strict=True)
        if not (candidate.is_relative_to(root) or candidate.is_relative_to(resolved_root)):
            return None
        target = candidate.resolve(strict=True)
        if target.suffix == suffix and target.is_relative_to(resolved_root) and target.is_file():
            return target
    except (OSError, RuntimeError, ValueError):
        return None
    return None


def find_agent_json(agents_root: Path, query: str) -> list[Path]:
    exact, prefixes = [], []
    for dirpath, _, filenames in os.walk(agents_root):
        for fn in filenames:
            stem, suffix = os.path.splitext(fn)
            if suffix != ".json" or not stem.startswith(query):
                continue
            path = resolve_local_file(agents_root, Path(dirpath) / fn, ".json")
            if path is not None and path.stem == stem:
                (exact if stem == query else prefixes).append(path)
    return sorted(exact or prefixes)


def extract_messages(jsonl_path: Path) -> list[tuple[str, str]]:
    msgs: list[tuple[str, str]] = []
    with jsonl_path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(obj, dict) or obj.get("type") != "message":
                continue
            msg = obj.get("message")
            if not isinstance(msg, dict):
                continue
            role = msg.get("role")
            if role not in ("user", "assistant"):
                continue
            content = msg.get("content")
            parts = []
            if isinstance(content, str):
                parts.append(content)
            elif isinstance(content, list):
                for item in content:
                    if isinstance(item, dict) and item.get("type") == "text":
                        text_part = item.get("text")
                        if isinstance(text_part, str):
                            parts.append(text_part)
            text = "\n".join(parts).strip()
            if text:
                msgs.append((role, text))
    return msgs


def main() -> int:
    parser = argparse.ArgumentParser(description="只读查询本机 OMP Desktop 会话信息")
    parser.add_argument("agent_id", help="完整 Agent ID 或前缀")
    parser.add_argument("--tail", type=int, default=3, help="显示最近 N 条文本消息（默认 3）")
    parser.add_argument("--max-chars", type=int, default=1200, help="单条消息最大输出字符数（默认 1200）")
    args = parser.parse_args()

    if not args.agent_id.strip():
        parser.error("Agent ID 不能为空")
    if args.tail < 1 or args.max_chars < 1:
        parser.error("--tail 和 --max-chars 必须为正整数")

    home = Path.home()
    agents_root = home / ".omp-desktop" / "agents"
    matches = find_agent_json(agents_root, args.agent_id)

    if not matches:
        print(f"未在 {agents_root} 找到匹配的会话: {args.agent_id}", file=sys.stderr)
        return 1
    if len(matches) > 1:
        print("匹配到多个会话，请提供更长的前缀或完整 ID：", file=sys.stderr)
        for m in matches:
            print(f"  - {m}", file=sys.stderr)
        return 2

    meta_path = matches[0]
    try:
        with meta_path.open(encoding="utf-8") as f:
            meta = json.load(f)
    except (OSError, ValueError):
        print("无法读取指定会话的元数据。", file=sys.stderr)
        return 1
    if not isinstance(meta, dict) or meta.get("id") != meta_path.stem:
        print("会话元数据格式或 ID 不符。", file=sys.stderr)
        return 1

    persistence = meta.get("persistence")
    native_handle = persistence.get("nativeHandle") if isinstance(persistence, dict) else None
    config = meta.get("config")
    if not isinstance(config, dict):
        config = {}

    summary = {
        "id": meta.get("id"),
        "title": meta.get("title"),
        "cwd": meta.get("cwd"),
        "workspaceId": meta.get("workspaceId"),
        "status": meta.get("lastStatus"),
        "archived": bool(meta.get("archivedAt")),
        "model": config.get("model"),
        "thinking": config.get("thinkingOptionId"),
        "mode": config.get("modeId") or meta.get("lastModeId"),
        "createdAt": meta.get("createdAt"),
        "updatedAt": meta.get("updatedAt"),
    }
    print("=== 元数据 ===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))

    sessions_root = home / ".omp" / "agent" / "sessions"
    session_file = (
        resolve_local_file(sessions_root, Path(native_handle), ".jsonl")
        if isinstance(native_handle, str) and native_handle
        else None
    )
    if session_file is None:
        print("\n对话不可用：未找到默认 OMP 会话目录内的对应 JSONL 文件。")
        return 0
    try:
        msgs = extract_messages(session_file)
    except (OSError, UnicodeError):
        print("无法读取指定会话的对话记录。", file=sys.stderr)
        return 1
    print(f"\n=== 对话记录（共 {len(msgs)} 条文本消息） ===")
    if not msgs:
        print("(对话文件中没有用户或助手的文本消息)")
        return 0

    first_user = next((t for r, t in msgs if r == "user"), None)
    if first_user:
        print("\n--- 首条用户指令 ---")
        print(first_user[: args.max_chars])

    tail_msgs = msgs[-args.tail :]
    print(f"\n--- 最近 {len(tail_msgs)} 条消息 ---")
    for role, text in tail_msgs:
        print(f"[{role}]")
        print(text[: args.max_chars])
        print("-" * 40)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
