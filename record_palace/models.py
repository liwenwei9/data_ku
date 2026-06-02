from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4


MEMORY_TYPES = {
    "user_profile",
    "project",
    "knowledge",
    "event",
    "decision",
    "file",
    "temporary",
}

MEMORY_STATUSES = {"active", "archived", "deleted"}


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex[:12]}"


@dataclass
class Source:
    kind: str = "manual"
    ref: str | None = None
    detail: str | None = None


@dataclass
class Relation:
    type: str
    target_id: str
    note: str | None = None


@dataclass
class Memory:
    id: str
    title: str
    content: str
    type: str
    room: str
    tags: list[str] = field(default_factory=list)
    entities: list[str] = field(default_factory=list)
    source: Source = field(default_factory=Source)
    created_at: str = field(default_factory=now_iso)
    updated_at: str = field(default_factory=now_iso)
    valid_from: str | None = None
    valid_until: str | None = None
    confidence: float = 1.0
    priority: int = 3
    status: str = "active"
    relations: list[Relation] = field(default_factory=list)
    embedding_ref: str | None = None

    @classmethod
    def create(
        cls,
        title: str,
        content: str,
        memory_type: str,
        room: str,
        tags: list[str] | None = None,
        entities: list[str] | None = None,
        source: Source | None = None,
        confidence: float = 1.0,
        priority: int = 3,
    ) -> "Memory":
        if memory_type not in MEMORY_TYPES:
            allowed = ", ".join(sorted(MEMORY_TYPES))
            raise ValueError(f"Unknown memory type '{memory_type}'. Allowed: {allowed}")
        if not title.strip():
            raise ValueError("Memory title cannot be empty.")
        if not content.strip():
            raise ValueError("Memory content cannot be empty.")
        return cls(
            id=new_id("mem"),
            title=title.strip(),
            content=content.strip(),
            type=memory_type,
            room=normalize_room(room),
            tags=normalize_words(tags or []),
            entities=normalize_words(entities or []),
            source=source or Source(),
            confidence=confidence,
            priority=priority,
            valid_from=now_iso(),
        )

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Memory":
        source = data.get("source") or {}
        relations = data.get("relations") or []
        return cls(
            id=data["id"],
            title=data["title"],
            content=data["content"],
            type=data["type"],
            room=normalize_room(data["room"]),
            tags=list(data.get("tags") or []),
            entities=list(data.get("entities") or []),
            source=Source(**source) if isinstance(source, dict) else Source(kind=str(source)),
            created_at=data.get("created_at") or now_iso(),
            updated_at=data.get("updated_at") or now_iso(),
            valid_from=data.get("valid_from"),
            valid_until=data.get("valid_until"),
            confidence=float(data.get("confidence", 1.0)),
            priority=int(data.get("priority", 3)),
            status=data.get("status", "active"),
            relations=[
                Relation(**relation) if isinstance(relation, dict) else Relation(type="related", target_id=str(relation))
                for relation in relations
            ],
            embedding_ref=data.get("embedding_ref"),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class FileMemory:
    file_id: str
    path: str
    filename: str
    file_type: str
    size: int
    hash: str
    last_modified: str
    summary: str
    extracted_memories: list[str] = field(default_factory=list)
    index_status: str = "indexed"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def normalize_words(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        item = value.strip()
        key = item.lower()
        if item and key not in seen:
            seen.add(key)
            result.append(item)
    return result


def normalize_room(room: str) -> str:
    normalized = room.strip().replace("\\", "/").strip("/")
    if not normalized:
        raise ValueError("Room cannot be empty.")
    if ".." in normalized.split("/"):
        raise ValueError("Room cannot contain '..'.")
    return normalized
