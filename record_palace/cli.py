from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .models import MEMORY_TYPES
from .store import MemoryPalace


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    palace = MemoryPalace(args.root)
    result = args.func(palace, args)
    if result is not None:
        print_result(result, json_output=getattr(args, "json", False))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="record-palace", description="Record Palace Memory Database CLI")
    parser.add_argument("--root", default="memory_palace", help="记忆宫殿根目录，默认 memory_palace")
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="初始化记忆宫殿目录")
    init_parser.set_defaults(func=cmd_init)

    add_parser = subparsers.add_parser("add", help="新增一条记忆")
    add_parser.add_argument("content", help="记忆正文")
    add_parser.add_argument("--title", required=True, help="记忆标题")
    add_parser.add_argument("--type", default="knowledge", choices=sorted(MEMORY_TYPES), help="记忆类型")
    add_parser.add_argument("--room", default="knowledge", help="所属房间")
    add_parser.add_argument("--tags", default="", help="逗号分隔标签")
    add_parser.add_argument("--entities", default="", help="逗号分隔实体")
    add_parser.add_argument("--source-kind", default="manual", help="来源类型")
    add_parser.add_argument("--source-ref", default=None, help="来源引用")
    add_parser.add_argument("--json", action="store_true", help="输出 JSON")
    add_parser.set_defaults(func=cmd_add)

    list_parser = subparsers.add_parser("list", help="列出记忆")
    list_parser.add_argument("--room", default=None, help="按房间过滤")
    list_parser.add_argument("--type", default=None, choices=sorted(MEMORY_TYPES), help="按类型过滤")
    list_parser.add_argument("--include-deleted", action="store_true", help="包含软删除记忆")
    list_parser.add_argument("--json", action="store_true", help="输出 JSON")
    list_parser.set_defaults(func=cmd_list)

    search_parser = subparsers.add_parser("search", help="搜索记忆")
    search_parser.add_argument("query", help="查询内容")
    search_parser.add_argument("--room", default=None, help="按房间过滤")
    search_parser.add_argument("--type", default=None, choices=sorted(MEMORY_TYPES), help="按类型过滤")
    search_parser.add_argument("--limit", type=int, default=10, help="返回数量")
    search_parser.add_argument("--compact", action="store_true", help="只返回适合模型调用的短字段")
    search_parser.add_argument("--content-chars", type=int, default=280, help="compact 模式下每条正文最多字符数")
    search_parser.add_argument("--include-deleted", action="store_true", help="包含软删除记忆")
    search_parser.add_argument("--json", action="store_true", help="输出 JSON")
    search_parser.set_defaults(func=cmd_search)

    update_parser = subparsers.add_parser("update", help="更新记忆")
    update_parser.add_argument("id", help="记忆 ID")
    update_parser.add_argument("--title", default=None, help="新标题")
    update_parser.add_argument("--content", default=None, help="新正文")
    update_parser.add_argument("--tags", default=None, help="逗号分隔新标签")
    update_parser.add_argument("--entities", default=None, help="逗号分隔新实体")
    update_parser.add_argument("--status", choices=["active", "archived", "deleted"], default=None, help="新状态")
    update_parser.add_argument("--json", action="store_true", help="输出 JSON")
    update_parser.set_defaults(func=cmd_update)

    delete_parser = subparsers.add_parser("delete", help="删除记忆")
    delete_parser.add_argument("id", help="记忆 ID")
    delete_parser.add_argument("--mode", default="soft", choices=["soft", "trash", "hard"], help="删除模式")
    delete_parser.add_argument("--json", action="store_true", help="输出 JSON")
    delete_parser.set_defaults(func=cmd_delete)

    import_parser = subparsers.add_parser("import-file", help="导入 Markdown/TXT 文件为文件记忆")
    import_parser.add_argument("path", help="文件路径")
    import_parser.add_argument("--room", default="files", help="导入到哪个房间")
    import_parser.add_argument("--tags", default="", help="逗号分隔标签")
    import_parser.add_argument("--json", action="store_true", help="输出 JSON")
    import_parser.set_defaults(func=cmd_import_file)

    index_parser = subparsers.add_parser("reindex", help="重建索引")
    index_parser.set_defaults(func=cmd_reindex)

    context_parser = subparsers.add_parser("context", help="生成记忆上下文包")
    context_parser.add_argument("query", help="当前问题或任务")
    context_parser.add_argument("--project", default=None, help="项目名，例如 data_ku")
    context_parser.add_argument("--limit", type=int, default=8, help="相关记忆数量")
    context_parser.add_argument("--compact", action="store_true", help="返回短字段，减少 token")
    context_parser.add_argument("--content-chars", type=int, default=280, help="compact 模式下每条正文最多字符数")
    context_parser.add_argument("--json", action="store_true", default=True, help="输出 JSON")
    context_parser.set_defaults(func=cmd_context)

    recall_parser = subparsers.add_parser("recall", help="生成大模型友好的省 token 召回文本")
    recall_parser.add_argument("query", help="当前问题或任务")
    recall_parser.add_argument("--project", default=None, help="项目名，例如 data_ku")
    recall_parser.add_argument("--limit", type=int, default=6, help="最多召回数量")
    recall_parser.add_argument("--budget-chars", type=int, default=2400, help="召回文本最大字符预算")
    recall_parser.add_argument("--content-chars", type=int, default=220, help="每条正文最多字符数")
    recall_parser.add_argument("--json", action="store_true", help="输出完整 JSON；默认只输出 text")
    recall_parser.set_defaults(func=cmd_recall)

    return parser


def cmd_init(palace: MemoryPalace, args: argparse.Namespace) -> dict[str, Any]:
    palace.init()
    return {"status": "ok", "root": str(Path(args.root).resolve())}


def cmd_add(palace: MemoryPalace, args: argparse.Namespace) -> dict[str, Any]:
    memory = palace.add_memory(
        title=args.title,
        content=args.content,
        memory_type=args.type,
        room=args.room,
        tags=parse_csv(args.tags),
        entities=parse_csv(args.entities),
        source_kind=args.source_kind,
        source_ref=args.source_ref,
    )
    return memory.to_dict()


def cmd_list(palace: MemoryPalace, args: argparse.Namespace) -> list[dict[str, Any]]:
    return [
        memory.to_dict()
        for memory in palace.list_memories(
            room=args.room,
            include_deleted=args.include_deleted,
            memory_type=args.type,
        )
    ]


def cmd_search(palace: MemoryPalace, args: argparse.Namespace) -> list[dict[str, Any]]:
    results = palace.search(
        args.query,
        room=args.room,
        memory_type=args.type,
        include_deleted=args.include_deleted,
        limit=args.limit,
    )
    if args.compact:
        return [
            {"score": score, "memory": palace._compact_memory(memory, content_chars=args.content_chars)}
            for memory, score in results
        ]
    return [{"score": score, "memory": memory.to_dict()} for memory, score in results]


def cmd_update(palace: MemoryPalace, args: argparse.Namespace) -> dict[str, Any]:
    memory = palace.update_memory(
        args.id,
        title=args.title,
        content=args.content,
        tags=parse_csv(args.tags) if args.tags is not None else None,
        entities=parse_csv(args.entities) if args.entities is not None else None,
        status=args.status,
    )
    return memory.to_dict()


def cmd_delete(palace: MemoryPalace, args: argparse.Namespace) -> dict[str, Any]:
    memory = palace.delete_memory(args.id, mode=args.mode)
    return {"deleted": memory.to_dict(), "mode": args.mode}


def cmd_import_file(palace: MemoryPalace, args: argparse.Namespace) -> dict[str, Any]:
    file_memory, memory = palace.import_file(args.path, room=args.room, tags=parse_csv(args.tags))
    return {"file": file_memory.to_dict(), "memory": memory.to_dict()}


def cmd_reindex(palace: MemoryPalace, args: argparse.Namespace) -> dict[str, Any]:
    palace.init_if_needed()
    palace.rebuild_indexes()
    return {"status": "ok", "indexes": str((Path(args.root) / "indexes").resolve())}


def cmd_context(palace: MemoryPalace, args: argparse.Namespace) -> dict[str, Any]:
    return palace.context_packet(
        args.query,
        project=args.project,
        limit=args.limit,
        compact=args.compact,
        content_chars=args.content_chars,
    )


def cmd_recall(palace: MemoryPalace, args: argparse.Namespace) -> dict[str, Any] | str:
    packet = palace.recall_packet(
        args.query,
        project=args.project,
        limit=args.limit,
        budget_chars=args.budget_chars,
        content_chars=args.content_chars,
    )
    if args.json:
        return packet
    return packet["text"]


def parse_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def print_result(result: Any, json_output: bool = False) -> None:
    if json_output or isinstance(result, (dict, list)):
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    print(result)
