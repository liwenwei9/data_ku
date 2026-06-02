# 记录宫殿数据记忆库顶层设计

## 1. 系统定位

记录宫殿数据记忆库不是普通笔记库，也不是单纯数据库，而是一个面向 AI 调用的长期记忆层。

它的核心目标是：

- 快速写入记忆
- 快速调用记忆
- 快速删除记忆
- 支持文件写入数据记忆库
- 支持项目、用户画像、知识、事件、决策等多种记忆类型
- 支持来源追踪、更新、归档、冲突处理
- 允许人类直接查看，也允许机器快速检索

核心思想：

> 用数据库的结构管理记忆，用文件系统保存可迁移的记忆实体，用检索机制快速唤醒相关信息。

---

## 2. 核心概念：记录宫殿

可以把整个系统设计成一个记忆宫殿。

```text
记录宫殿 Memory Palace
├── 房间 Room
│   ├── 记忆 Memory
│   ├── 文件 File
│   ├── 索引 Index
│   └── 关系 Relation
```

概念说明：

- 宫殿：整个记忆系统。
- 房间：一个主题空间，比如用户画像、项目、知识、文件、决策。
- 记忆：最小可调用单元。
- 文件：原始材料或长文本。
- 索引：帮助快速搜索。
- 关系：记忆之间的连接，比如支持、冲突、更新、属于。

---

## 3. 记忆类型设计

### 3.1 用户画像记忆

记录用户稳定偏好和长期信息。

示例：

```text
用户喜欢中文回答。
用户偏好先做方案，再写代码。
用户正在研究 AI 记忆系统。
用户不喜欢过度抽象的空话。
```

特点：

- 长期有效
- 高优先级
- 修改需要谨慎
- 适合被频繁调用

### 3.2 项目记忆

记录某个具体项目的背景、结构、决策、进度。

示例：

```text
项目名：data_ku
目标：设计一个文件增强型数据记忆库。
当前阶段：顶层设计，不写代码。
设计倾向：参考数据库结构，支持写入、调用、删除。
```

特点：

- 和项目绑定
- 可以随着项目推进不断更新
- 适合按项目调用

### 3.3 知识记忆

记录通用知识、概念、方案、分析结论。

示例：

```text
向量检索适合语义召回。
关系型结构适合精确过滤。
文件系统适合长期保存和人工审阅。
```

特点：

- 可复用
- 可以跨项目调用
- 需要标签和主题分类

### 3.4 事件记忆

记录发生过的事情。

示例：

```text
2026-06-02，用户提出要设计一个记录宫殿数据库。
```

特点：

- 有时间线
- 适合追踪历史
- 可用于恢复上下文

### 3.5 决策记忆

记录为什么做某个选择。

示例：

```text
决定先不写代码，因为当前目标是进行顶层设计。
```

特点：

- 对项目特别重要
- 可以减少反复讨论
- 应该记录原因、替代方案、最终选择

### 3.6 文件记忆

从文件中提取出来的结构化记忆。

示例：

```text
文件：design.md
摘要：该文件描述了记忆库的房间结构。
关键实体：Memory、Room、Index、Relation。
```

特点：

- 关联原始文件路径
- 需要记录文件版本或更新时间
- 可以重新索引

### 3.7 临时记忆

当前会话或短期任务上下文。

示例：

```text
当前用户要求：先头脑风暴，不写代码。
```

特点：

- 生命周期短
- 可以自动过期
- 不一定进入长期记忆库

---

## 4. 数据模型设计

每条记忆应该是一个有身份、有来源、有生命周期的数据对象，而不是单纯一段文本。

### 4.1 Memory 基础结构

```text
Memory
├── id                唯一编号
├── title             简短标题
├── content           记忆正文
├── type              记忆类型
├── room              所属房间
├── tags              标签
├── entities          涉及的人、项目、文件、概念
├── source            来源
├── created_at        创建时间
├── updated_at        更新时间
├── valid_from        生效时间
├── valid_until       失效时间，可选
├── confidence        置信度
├── priority          优先级
├── status            active / archived / deleted
├── relations         与其他记忆的关系
└── embedding_ref     向量索引引用，可选
```

### 4.2 示例 JSONL 记录

```json
{"id":"mem_001","type":"project","room":"projects/data_ku","title":"项目目标","content":"设计一个文件增强型数据记忆库。","tags":["memory","database","ai"],"created_at":"2026-06-02T10:00:00-10:00","status":"active"}
```

---

## 5. 房间 Room 设计

房间是记忆宫殿的一级组织方式。

推荐默认房间：

```text
rooms/
├── user_profile/          用户画像
├── projects/              项目记忆
├── knowledge/             知识库
├── decisions/             决策记录
├── files/                 文件记忆
├── conversations/         会话摘要
├── temporary/             临时记忆
└── archive/               归档记忆
```

项目房间示例：

```text
projects/
└── data_ku/
    ├── overview.md
    ├── memories.jsonl
    ├── decisions.jsonl
    ├── files.jsonl
    └── index/
```

---

## 6. 存储格式选择

前期建议使用文件系统和结构化数据的混合方式。

推荐目录：

```text
memory_palace/
├── palace.yaml                 总配置
├── rooms/
│   ├── user_profile/
│   │   ├── memories.jsonl
│   │   └── summary.md
│   ├── projects/
│   │   └── data_ku/
│   │       ├── memories.jsonl
│   │       ├── decisions.jsonl
│   │       ├── files.jsonl
│   │       └── summary.md
│   └── knowledge/
│       ├── memories.jsonl
│       └── concepts.jsonl
├── indexes/
│   ├── keyword_index.json
│   ├── entity_index.json
│   ├── vector_index/
│   └── time_index.json
└── trash/
```

### 6.1 为什么用 JSONL

JSONL 一行一条记录，适合：

- 快速追加
- 方便版本管理
- 容易人工查看
- 后续可以导入 SQLite、PostgreSQL、DuckDB、向量数据库

---

## 7. 检索系统设计

记忆调用不能只靠关键词，建议设计四类检索。

### 7.1 精确检索

按字段查询。

示例：

```text
type = decision
project = data_ku
status = active
created_at > 某日期
```

适合找明确对象。

### 7.2 关键词检索

按标题、正文、标签、实体搜索。

适合：

```text
找所有关于“删除记忆”的记录
找 data_ku 项目的设计方案
```

### 7.3 语义检索

把记忆内容转成向量，按意思相近查找。

适合：

```text
用户问“怎么让 AI 记住项目背景？”
系统能找回“文件增强记忆库”“长期记忆层”“项目记忆”等相关内容。
```

### 7.4 关系检索

根据记忆之间的关系调用。

示例：

```text
mem_001 被 mem_004 更新
mem_010 支持 mem_002
mem_007 与 mem_003 冲突
```

这样可以避免旧记忆和新记忆混乱。

---

## 8. 写入机制设计

写入记忆时，不应该盲目保存所有内容。需要一个记忆写入管线。

### 8.1 写入流程

```text
输入信息
→ 判断是否值得记忆
→ 判断记忆类型
→ 提取标题、摘要、实体、标签
→ 检查是否已有类似记忆
→ 决定新增 / 更新 / 合并 / 忽略
→ 写入文件
→ 更新索引
```

### 8.2 是否值得记忆的判断标准

值得记忆：

- 用户明确说“记住”
- 项目目标、约束、决策
- 稳定偏好
- 文件结构和重要摘要
- 常用资料
- 反复出现的信息

不一定值得记忆：

- 一次性闲聊
- 临时计算
- 明显过期的信息
- 没有上下文价值的短句

---

## 9. 删除机制设计

删除要谨慎，建议分三层。

### 9.1 软删除

把状态改成：

```text
status = deleted
deleted_at = 时间
deleted_reason = 用户要求删除
```

优点是可恢复。

### 9.2 移入回收站

从原房间移动到：

```text
trash/
```

适合用户说“删掉这个项目记忆”。

### 9.3 永久删除

彻底从文件和索引中删除。

适合用户明确说：

```text
永久删除
不可恢复
清空所有关于某人的记忆
```

---

## 10. 更新与冲突机制

记忆会过期，也会冲突。

示例：

旧记忆：

```text
用户喜欢英文回答。
```

新记忆：

```text
用户希望默认使用中文。
```

不要简单共存，应该记录关系：

```text
new_memory supersedes old_memory
```

旧记忆可以变成：

```text
status = archived
```

或者：

```text
valid_until = 新记忆创建时间
```

调用时优先使用新记忆。

---

## 11. 记忆调用流程

当 AI 需要回答用户时，可以这样调用：

```text
用户输入
→ 提取意图、项目、实体、时间
→ 查询高优先级用户画像
→ 查询当前项目记忆
→ 查询相关知识记忆
→ 检查是否有冲突或更新
→ 组装成上下文
→ 给模型使用
```

调用时不是把所有记忆塞进去，而是生成一个记忆上下文包。

示例：

```text
Memory Context Packet
├── 用户偏好：中文、先方案后代码
├── 当前项目：data_ku
├── 当前目标：设计记录宫殿数据库
├── 相关决策：先顶层设计，不写代码
├── 相关知识：文件 + JSONL + 索引 + 向量检索
└── 注意事项：前期尽量详细
```

---

## 12. 文件写入数据记忆库

文件摄取是系统的重要能力。

### 12.1 文件摄取流程

```text
输入文件
→ 读取文件元数据
→ 判断文件类型
→ 提取正文
→ 分段 chunk
→ 生成摘要
→ 提取实体和标签
→ 写入 files.jsonl
→ 写入 memories.jsonl
→ 建立文件路径与记忆的关系
→ 更新索引
```

### 12.2 FileMemory 结构

```text
FileMemory
├── file_id
├── path
├── filename
├── file_type
├── size
├── hash
├── last_modified
├── summary
├── chunks
├── extracted_memories
└── index_status
```

文件变化后，可以通过 hash 判断是否需要重新索引。

---

## 13. 数据库类型参考

### 13.1 关系型数据库思想

适合：

- 精确字段
- 类型
- 时间
- 状态
- 关系

类似表：

```text
memories
rooms
tags
entities
relations
sources
files
```

### 13.2 文档数据库思想

每条记忆是一个 JSON 文档。

适合：

- 灵活扩展字段
- 不同类型记忆有不同结构
- 文件化保存

### 13.3 图数据库思想

记忆之间有关系。

适合：

```text
A 更新 B
A 支持 B
A 属于项目 C
A 来自文件 D
A 与 B 冲突
```

### 13.4 向量数据库思想

适合语义召回。

示例：

```text
用户问“怎么做长期记忆？”
系统可以找回“文件增强记忆库”“记录宫殿”“外部长期记忆层”“语义索引”。
```

### 13.5 事件溯源思想

所有记忆变化都记录为事件。

示例：

```text
MemoryCreated
MemoryUpdated
MemoryDeleted
MemoryArchived
MemoryMerged
```

这样可以回放历史，也方便调试。

---

## 14. 早期架构建议

前期可以设计成三层。

```text
第一层：文件存储层
JSONL / Markdown / YAML

第二层：索引层
关键词索引 / 标签索引 / 时间索引 / 向量索引

第三层：记忆操作层
write_memory
search_memory
update_memory
delete_memory
summarize_memory
import_file
```

未来可以平滑升级：

```text
JSONL → SQLite → PostgreSQL
本地向量索引 → Chroma / FAISS / LanceDB
简单文件库 → 完整记忆服务
```

---

## 15. 核心操作 API 设计

虽然当前阶段不写代码，但可以先设计能力边界。

### 15.1 写入

```text
add_memory(content, type, room, tags, source)
```

### 15.2 搜索

```text
search_memory(query, filters, limit)
```

### 15.3 更新

```text
update_memory(id, new_content)
```

### 15.4 删除

```text
delete_memory(id, mode="soft")
```

### 15.5 导入文件

```text
import_file(path, room)
```

### 15.6 获取项目上下文

```text
get_project_context(project_name)
```

### 15.7 获取用户画像

```text
get_user_profile()
```

### 15.8 合并记忆

```text
merge_memories(ids)
```

### 15.9 归档过期记忆

```text
archive_memory(id)
```

---

## 16. 重要设计原则

建议数据记忆库遵守这些原则：

- 记忆要小：一条记忆只表达一个相对独立的信息点。
- 来源要清楚：不知道来源的记忆，可信度要低。
- 新记忆优先于旧记忆：但旧记忆不要立刻消失，要能追踪。
- 长期记忆和临时上下文分开：避免污染记忆库。
- 人可以读：文件格式要允许用户直接打开查看。
- 机器可以查：每条记忆必须结构化。
- 删除必须可靠：用户说删除，就应该能真正删除或明确软删除。
- 索引可以重建：原始记忆文件是核心资产，索引只是加速层。

---

## 17. 推荐 MVP 设计

第一版可以先做得稳。

```text
memory_palace/
├── palace.yaml
├── rooms/
│   ├── user_profile/memories.jsonl
│   ├── projects/data_ku/memories.jsonl
│   ├── projects/data_ku/decisions.jsonl
│   ├── knowledge/memories.jsonl
│   └── temporary/memories.jsonl
├── indexes/
│   ├── tags.json
│   ├── entities.json
│   └── keywords.json
└── trash/
```

第一版支持：

- 新增记忆
- 搜索记忆
- 删除记忆
- 更新记忆
- 导入 Markdown / TXT 文件
- 生成项目摘要
- 生成用户画像摘要
- 按房间浏览记忆

暂时不急着做：

- 完整图数据库
- 复杂权限系统
- 多用户同步
- 大规模向量数据库
- 自动遗忘算法

---

## 18. 顶层架构模块

建议系统名称：

```text
Record Palace Memory Database
记录宫殿数据记忆库
```

核心模块：

```text
Memory Core        记忆核心
Room System        房间系统
File Ingestor      文件摄取器
Index Builder      索引构建器
Recall Engine      记忆调用引擎
Mutation Log       变更日志
Trash Manager      删除与恢复系统
Context Packager   上下文打包器
```

---

## 19. 下一步设计方向

后续可以继续细化：

- 具体文件目录结构
- JSONL 记忆字段 schema
- 写入、查询、删除的流程图
- 记忆宫殿房间分类法
- 如何把聊天记录和文件转成长期记忆
- 第一版 MVP 的功能清单

建议下一步优先做 schema 设计，因为 schema 决定后续代码、索引、删除、更新、调用记忆的基础。
