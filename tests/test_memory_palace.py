import tempfile
import unittest
from pathlib import Path

from record_palace.store import MemoryPalace


class MemoryPalaceTests(unittest.TestCase):
    def test_memory_lifecycle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            palace = MemoryPalace(Path(tmp) / "memory_palace")
            palace.init()

            memory = palace.add_memory(
                title="项目目标",
                content="设计一个文件增强型数据记忆库。",
                memory_type="project",
                room="projects/data_ku",
                tags=["memory", "database"],
                entities=["data_ku"],
            )

            results = palace.search("文件增强记忆")
            self.assertEqual(results[0][0].id, memory.id)

            updated = palace.update_memory(memory.id, content="实现记录宫殿数据记忆库 MVP。")
            self.assertEqual(updated.content, "实现记录宫殿数据记忆库 MVP。")

            deleted = palace.delete_memory(memory.id, mode="soft")
            self.assertEqual(deleted.status, "deleted")
            self.assertEqual(palace.search("记录宫殿"), [])
            self.assertEqual(palace.search("记录宫殿", include_deleted=True)[0][0].id, memory.id)

    def test_import_file_and_context_packet(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            source = base / "design.md"
            source.write_text("# 设计\n\n文件增强型长期记忆系统。", encoding="utf-8")

            palace = MemoryPalace(base / "memory_palace")
            file_memory, memory = palace.import_file(source, room="projects/data_ku", tags=["design"])

            self.assertEqual(file_memory.extracted_memories, [memory.id])
            self.assertEqual(memory.type, "file")
            self.assertTrue((base / "memory_palace" / "indexes" / "keywords.json").exists())

            packet = palace.context_packet("长期记忆怎么实现？", project="data_ku")
            self.assertEqual(packet["project"], "data_ku")
            self.assertEqual(packet["project_memories"][0]["id"], memory.id)
            self.assertGreaterEqual(len(packet["related_memories"]), 1)

    def test_compact_context_and_recall_packet_save_tokens(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            palace = MemoryPalace(Path(tmp) / "memory_palace")
            palace.init()
            long_content = "记忆库需要给大模型快速调用，同时尽量节省 token。" * 40
            memory = palace.add_memory(
                title="模型友好召回",
                content=long_content,
                memory_type="knowledge",
                room="knowledge",
                tags=["llm", "token"],
            )

            compact = palace.context_packet("大模型怎么省 token 调用？", compact=True, content_chars=40)
            compact_memory = compact["related_memories"][0]["memory"]
            self.assertEqual(compact["mode"], "compact")
            self.assertEqual(compact_memory["id"], memory.id)
            self.assertLessEqual(len(compact_memory["content"]), 43)
            self.assertNotIn("relations", compact_memory)

            recall = palace.recall_packet("大模型怎么省 token 调用？", budget_chars=180, content_chars=40)
            self.assertLessEqual(recall["used_chars"], 180)
            self.assertIn("RECALL query=", recall["text"])
            self.assertIn(memory.id, recall["text"])


if __name__ == "__main__":
    unittest.main()
