# Record Palace Memory Database

记录宫殿数据记忆库是一个本地文件化的 AI 长期记忆 MVP。它使用 `memory_palace/` 目录保存 JSONL 记忆、文件摄取记录和可重建索引。

## 功能

- 初始化记忆宫殿目录
- 新增、列出、搜索、更新、删除记忆
- 支持软删除、移入回收站、永久删除
- 导入 Markdown/TXT 文件为文件记忆
- 重建标签、实体、关键词、时间索引
- 生成面向 AI 调用的上下文包

## 快速开始

```powershell
python -m record_palace init
```

新增记忆：

```powershell
python -m record_palace add "设计一个文件增强型数据记忆库。" --title "项目目标" --type project --room projects/data_ku --tags memory,database,ai --entities data_ku
```

搜索记忆：

```powershell
python -m record_palace search "文件增强记忆"
```

省 token 搜索：

```powershell
python -m record_palace search "文件增强记忆" --compact --content-chars 120
```

导入文件：

```powershell
python -m record_palace import-file .\record_palace_memory_design.md --room projects/data_ku --tags design,memory
```

生成上下文包：

```powershell
python -m record_palace context "如何继续实现记忆库？" --project data_ku
```

生成省 token 上下文包：

```powershell
python -m record_palace context "如何继续实现记忆库？" --project data_ku --compact --content-chars 160
```

生成最适合大模型直接调用的召回文本：

```powershell
python -m record_palace recall "如何继续实现记忆库？" --project data_ku --budget-chars 1800 --content-chars 160
```

删除记忆：

```powershell
python -m record_palace delete mem_xxxxx --mode soft
```

## 目录结构

```text
memory_palace/
├── palace.yaml
├── rooms/
│   ├── user_profile/
│   ├── projects/
│   │   └── data_ku/
│   ├── knowledge/
│   ├── decisions/
│   ├── files/
│   ├── conversations/
│   ├── temporary/
│   └── archive/
├── indexes/
│   ├── tags.json
│   ├── entities.json
│   ├── keywords.json
│   └── time_index.json
└── trash/
```

## 设计文档

顶层设计见 [record_palace_memory_design.md](./record_palace_memory_design.md)。

大模型/Agent 如何调用和存储记忆，见 [MODEL_USAGE.md](./MODEL_USAGE.md)。

## 面向大模型调用的省 token 策略

优先使用 `recall` 命令给大模型提供上下文。它默认输出紧凑文本，而不是完整 JSON，可以直接放进 prompt。

推荐调用顺序：

1. `recall`：日常给模型恢复上下文，最省 token。
2. `context --compact`：需要结构化 JSON，但仍想节省 token。
3. `search --compact`：只想搜索相关记忆。
4. 不加 `--compact`：调试、审计、人工查看完整记录。

`--budget-chars` 控制总输出长度，`--content-chars` 控制每条记忆的正文长度。原始 JSONL 仍保存完整记忆，省 token 只影响召回输出，不会破坏数据。
