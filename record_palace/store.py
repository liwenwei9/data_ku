from __future__ import annotations

import hashlib
import json
import re
import shutil
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable

from .models import FileMemory, Memory, Relation, Source, new_id, normalize_room, now_iso


DEFAULT_ROOMS = [
    "user_profile",
    "projects/data_ku",
    "knowledge",
    "decisions",
    "files",
    "conversations",
    "temporary",
    "archive",
]


class MemoryPalace:
    def __init__(self, root: Path | str = "memory_palace") -> None:
        self.root = Path(root)
        self.rooms_dir = self.root / "rooms"
        self.indexes_dir = self.root / "indexes"
        self.trash_dir = self.root / "trash"

    def init(self, rooms: Iterable[str] | None = None) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        self.rooms_dir.mkdir(exist_ok=True)
        self.indexes_dir.mkdir(exist_ok=True)
        self.trash_dir.mkdir(exist_ok=True)
        self._write_text_if_missing(
            self.root / "palace.yaml",
            "\n".join(
                [
                    "name: Record Palace Memory Database",
                    "version: 0.1.0",
                    f"created_at: {now_iso()}",
                    "storage: jsonl",
                    "",
                ]
            ),
        )
        for room in rooms or DEFAULT_ROOMS:
            self.ensure_room(room)
        self.rebuild_indexes()

    def ensure_room(self, room: str) -> Path:
        room = normalize_room(room)
        path = self.rooms_dir / room
        path.mkdir(parents=True, exist_ok=True)
        self._write_text_if_missing(path / "memories.jsonl", "")
        self._write_text_if_missing(path / "summary.md", f"# {room}\n")
        return path

    def add_memory(
        self,
        title: str,
        content: str,
        memory_type: str = "knowledge",
        room: str = "knowledge",
        tags: list[str] | None = None,
        entities: list[str] | None = None,
        source_kind: str = "manual",
        source_ref: str | None = None,
        source_detail: str | None = None,
        confidence: float = 1.0,
        priority: int = 3,
        rebuild: bool = True,
    ) -> Memory:
        self.init_if_needed()
        memory = Memory.create(
            title=title,
            content=content,
            memory_type=memory_type,
            room=room,
            tags=tags,
            entities=entities,
            source=Source(kind=source_kind, ref=source_ref, detail=source_detail),
            confidence=confidence,
            priority=priority,
        )
        self.ensure_room(memory.room)
        self._append_jsonl(self._room_memories_path(memory.room), memory.to_dict())
        if rebuild:
            self.rebuild_indexes()
        return memory

    def list_memories(
        self,
        room: str | None = None,
        include_deleted: bool = False,
        memory_type: str | None = None,
    ) -> list[Memory]:
        self.init_if_needed()
        memories: list[Memory] = []
        paths = [self._room_memories_path(room)] if room else self.rooms_dir.glob("**/memories.jsonl")
        for path in paths:
            if not path.exists():
                continue
            for row in self._read_jsonl(path):
                memory = Memory.from_dict(row)
                if not include_deleted and memory.status == "deleted":
                    continue
                if memory_type and memory.type != memory_type:
                    continue
                memories.append(memory)
        return sorted(memories, key=lambda item: item.updated_at, reverse=True)

    def search(
        self,
        query: str,
        room: str | None = None,
        memory_type: str | None = None,
        include_deleted: bool = False,
        limit: int = 10,
    ) -> list[tuple[Memory, int]]:
        terms = tokenize(query)
        results: list[tuple[Memory, int]] = []
        for memory in self.list_memories(room=room, include_deleted=include_deleted, memory_type=memory_type):
            haystack = " ".join(
                [
                    memory.title,
                    memory.content,
                    memory.type,
                    memory.room,
                    " ".join(memory.tags),
                    " ".join(memory.entities),
                ]
            ).lower()
            score = 0
            for term in terms:
                score += haystack.count(term)
            if query.lower() in haystack:
                score += 5
            if score > 0:
                results.append((memory, score))
        return sorted(results, key=lambda item: (item[1], item[0].priority, item[0].updated_at), reverse=True)[:limit]

    def update_memory(
        self,
        memory_id: str,
        title: str | None = None,
        content: str | None = None,
        tags: list[str] | None = None,
        entities: list[str] | None = None,
        status: str | None = None,
        relation: Relation | None = None,
    ) -> Memory:
        self.init_if_needed()
        target: Memory | None = None
        for room_file in self.rooms_dir.glob("**/memories.jsonl"):
            rows = self._read_jsonl(room_file)
            changed = False
            for index, row in enumerate(rows):
                if row.get("id") != memory_id:
                    continue
                memory = Memory.from_dict(row)
                if title is not None:
                    memory.title = title.strip()
                if content is not None:
                    memory.content = content.strip()
                if tags is not None:
                    memory.tags = tags
                if entities is not None:
                    memory.entities = entities
                if status is not None:
                    memory.status = status
                if relation is not None:
                    memory.relations.append(relation)
                memory.updated_at = now_iso()
                rows[index] = memory.to_dict()
                target = memory
                changed = True
                break
            if changed:
                self._write_jsonl(room_file, rows)
                self.rebuild_indexes()
                return target
        raise KeyError(f"Memory not found: {memory_id}")

    def delete_memory(self, memory_id: str, mode: str = "soft") -> Memory:
        if mode not in {"soft", "trash", "hard"}:
            raise ValueError("Delete mode must be soft, trash, or hard.")
        self.init_if_needed()
        for room_file in self.rooms_dir.glob("**/memories.jsonl"):
            rows = self._read_jsonl(room_file)
            for index, row in enumerate(rows):
                if row.get("id") != memory_id:
                    continue
                memory = Memory.from_dict(row)
                if mode == "hard":
                    del rows[index]
                    self._write_jsonl(room_file, rows)
                elif mode == "trash":
                    memory.status = "deleted"
                    memory.updated_at = now_iso()
                    trash_file = self.trash_dir / f"{memory.id}.json"
                    trash_file.write_text(json.dumps(memory.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
                    del rows[index]
                    self._write_jsonl(room_file, rows)
                else:
                    memory.status = "deleted"
                    memory.updated_at = now_iso()
                    rows[index] = memory.to_dict()
                    self._write_jsonl(room_file, rows)
                self.rebuild_indexes()
                return memory
        raise KeyError(f"Memory not found: {memory_id}")

    def import_file(
        self,
        file_path: Path | str,
        room: str = "files",
        memory_type: str = "file",
        tags: list[str] | None = None,
    ) -> tuple[FileMemory, Memory]:
        self.init_if_needed()
        path = Path(file_path).resolve()
        if not path.exists() or not path.is_file():
            raise FileNotFoundError(path)
        text = path.read_text(encoding="utf-8")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        summary = summarize_text(text)
        memory = self.add_memory(
            title=f"文件记忆：{path.name}",
            content=summary,
            memory_type=memory_type,
            room=room,
            tags=tags or ["file", path.suffix.lstrip(".") or "text"],
            entities=[path.stem],
            source_kind="file",
            source_ref=str(path),
            source_detail=f"sha256:{digest}",
            rebuild=False,
        )
        stat = path.stat()
        file_memory = FileMemory(
            file_id=new_id("file"),
            path=str(path),
            filename=path.name,
            file_type=path.suffix.lstrip(".") or "text",
            size=stat.st_size,
            hash=digest,
            last_modified=now_iso_from_timestamp(stat.st_mtime),
            summary=summary,
            extracted_memories=[memory.id],
        )
        files_room = self.ensure_room(room)
        self._append_jsonl(files_room / "files.jsonl", file_memory.to_dict())
        self.rebuild_indexes()
        return file_memory, memory

    def context_packet(
        self,
        query: str,
        project: str | None = None,
        limit: int = 8,
        compact: bool = False,
        content_chars: int = 280,
    ) -> dict[str, Any]:
        self.init_if_needed()
        packet: dict[str, Any] = {
            "query": query,
            "generated_at": now_iso(),
            "mode": "compact" if compact else "full",
            "user_profile": [],
            "project": project,
            "project_memories": [],
            "related_memories": [],
        }
        pack = self._compact_memory if compact else self._full_memory
        packet["user_profile"] = [
            pack(memory, content_chars=content_chars) for memory in self.list_memories(room="user_profile")[:5]
        ]
        if project:
            project_room = f"projects/{project}"
            packet["project_memories"] = [
                pack(memory, content_chars=content_chars) for memory in self.list_memories(room=project_room)[:limit]
            ]
        packet["related_memories"] = [
            {"score": score, "memory": pack(memory, content_chars=content_chars)}
            for memory, score in self.search(query, limit=limit)
        ]
        return packet

    def recall_packet(
        self,
        query: str,
        project: str | None = None,
        limit: int = 6,
        budget_chars: int = 2400,
        content_chars: int = 220,
    ) -> dict[str, Any]:
        self.init_if_needed()
        items: list[dict[str, Any]] = []
        seen: set[str] = set()

        for memory in self.list_memories(room="user_profile")[:3]:
            self._append_recall_item(items, seen, memory, score=100, content_chars=content_chars, reason="user_profile")

        if project:
            for memory in self.list_memories(room=f"projects/{project}")[:limit]:
                self._append_recall_item(items, seen, memory, score=80, content_chars=content_chars, reason="project")

        for memory, score in self.search(query, limit=limit):
            self._append_recall_item(items, seen, memory, score=score, content_chars=content_chars, reason="query")

        lines = [
            f"RECALL query={query}",
            f"project={project or '-'} budget_chars={budget_chars}",
        ]
        selected: list[dict[str, Any]] = []
        used = sum(len(line) + 1 for line in lines)
        for item in sorted(items, key=lambda value: (value["score"], value["priority"]), reverse=True):
            line = self._recall_line(item)
            next_used = used + len(line) + 1
            if next_used > budget_chars and selected:
                continue
            if next_used > budget_chars:
                line = line[: max(0, budget_chars - used - 4)].rstrip() + "..."
                next_used = budget_chars
            selected.append(item)
            lines.append(line)
            used = next_used
            if used >= budget_chars:
                break

        return {
            "query": query,
            "project": project,
            "generated_at": now_iso(),
            "budget_chars": budget_chars,
            "used_chars": used,
            "count": len(selected),
            "text": "\n".join(lines),
            "items": selected,
        }

    def rebuild_indexes(self) -> None:
        self.indexes_dir.mkdir(parents=True, exist_ok=True)
        tags: dict[str, list[str]] = defaultdict(list)
        entities: dict[str, list[str]] = defaultdict(list)
        keywords: dict[str, list[str]] = defaultdict(list)
        times: list[dict[str, str]] = []
        for memory in self.list_memories(include_deleted=True):
            for tag in memory.tags:
                tags[tag.lower()].append(memory.id)
            for entity in memory.entities:
                entities[entity.lower()].append(memory.id)
            for token in tokenize(f"{memory.title} {memory.content}"):
                keywords[token].append(memory.id)
            times.append({"id": memory.id, "created_at": memory.created_at, "updated_at": memory.updated_at})
        self._write_json(self.indexes_dir / "tags.json", dedupe_index(tags))
        self._write_json(self.indexes_dir / "entities.json", dedupe_index(entities))
        self._write_json(self.indexes_dir / "keywords.json", dedupe_index(keywords))
        self._write_json(self.indexes_dir / "time_index.json", sorted(times, key=lambda item: item["updated_at"]))

    def init_if_needed(self) -> None:
        if not self.root.exists():
            self.init()

    def _room_memories_path(self, room: str | None) -> Path:
        if room is None:
            raise ValueError("Room is required for this path.")
        return self.rooms_dir / normalize_room(room) / "memories.jsonl"

    def _append_jsonl(self, path: Path, data: dict[str, Any]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(data, ensure_ascii=False, sort_keys=True) + "\n")

    def _read_jsonl(self, path: Path) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        if not path.exists():
            return rows
        for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as error:
                raise ValueError(f"Invalid JSONL in {path}:{line_number}: {error}") from error
        return rows

    def _write_jsonl(self, path: Path, rows: list[dict[str, Any]]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        content = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows)
        path.write_text(content, encoding="utf-8")

    def _write_json(self, path: Path, data: Any) -> None:
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")

    def _write_text_if_missing(self, path: Path, content: str) -> None:
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")

    def _full_memory(self, memory: Memory, content_chars: int = 0) -> dict[str, Any]:
        return memory.to_dict()

    def _compact_memory(self, memory: Memory, content_chars: int = 280) -> dict[str, Any]:
        return {
            "id": memory.id,
            "type": memory.type,
            "room": memory.room,
            "title": memory.title,
            "content": clamp_text(memory.content, content_chars),
            "tags": memory.tags,
            "entities": memory.entities,
            "priority": memory.priority,
            "updated_at": memory.updated_at,
            "source": compact_source(memory.source),
        }

    def _append_recall_item(
        self,
        items: list[dict[str, Any]],
        seen: set[str],
        memory: Memory,
        score: int,
        content_chars: int,
        reason: str,
    ) -> None:
        if memory.id in seen:
            return
        seen.add(memory.id)
        item = self._compact_memory(memory, content_chars=content_chars)
        item["score"] = score
        item["reason"] = reason
        items.append(item)

    def _recall_line(self, item: dict[str, Any]) -> str:
        tags = ",".join(item["tags"])
        entities = ",".join(item["entities"])
        meta = f"{item['id']}|{item['type']}|p{item['priority']}|s{item['score']}|{item['reason']}"
        refs = " ".join(part for part in [f"tags={tags}" if tags else "", f"entities={entities}" if entities else ""] if part)
        suffix = f" [{refs}]" if refs else ""
        return f"- {meta}: {item['title']} => {item['content']}{suffix}"


def tokenize(text: str) -> list[str]:
    tokens: list[str] = []
    for raw in re.findall(r"[A-Za-z0-9_]+|[\u4e00-\u9fff]+", text):
        token = raw.lower()
        tokens.append(token)
        if re.fullmatch(r"[\u4e00-\u9fff]+", token) and len(token) > 1:
            tokens.extend(token[index : index + 2] for index in range(len(token) - 1))
    return [token for token in tokens if token.strip()]


def dedupe_index(index: dict[str, list[str]]) -> dict[str, list[str]]:
    return {key: sorted(set(values)) for key, values in sorted(index.items())}


def summarize_text(text: str, max_chars: int = 1200) -> str:
    compact = re.sub(r"\s+", " ", text).strip()
    if len(compact) <= max_chars:
        return compact
    return compact[:max_chars].rstrip() + "..."


def clamp_text(text: str, max_chars: int) -> str:
    compact = re.sub(r"\s+", " ", text).strip()
    if max_chars <= 0 or len(compact) <= max_chars:
        return compact
    return compact[:max_chars].rstrip() + "..."


def compact_source(source: Source) -> str | None:
    if source.ref:
        return f"{source.kind}:{source.ref}"
    if source.kind != "manual":
        return source.kind
    return None


def now_iso_from_timestamp(timestamp: float) -> str:
    from datetime import datetime, timezone

    return datetime.fromtimestamp(timestamp, timezone.utc).astimezone().isoformat(timespec="seconds")


def copy_tree(src: Path, dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
