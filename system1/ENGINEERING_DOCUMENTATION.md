# LUA脚本生成系统 - 工程文档

## 📋 目录

1. [系统概述](#系统概述)
2. [架构设计](#架构设计)
3. [核心模块详解](#核心模块详解)
4. [API接口文档](#api接口文档)
5. [开发指南](#开发指南)
6. [部署说明](#部署说明)
7. [测试指南](#测试指南)
8. [常见问题与故障排除](#常见问题与故障排除)

---

## 系统概述

### 项目简介

LUA脚本生成系统是一个基于AI的自然语言到LUA脚本转换工具。用户输入自然语言故事描述，系统通过OpenAI Codex模型生成Python代码，执行后输出符合游戏引擎规范的LUA脚本（`World.SpawnEncounter`格式）。

### 核心特性

- 🎯 **智能代码生成**：基于OpenAI GPT-5.1-Codex-Max模型，理解自然语言并生成Python代码
- 🔒 **严格约束**：AI只能使用`encounter_lib.py`中的API，确保生成的LUA代码符合规范
- 🛡️ **安全沙盒**：Python代码在受限环境中执行，防止恶意操作
- ✅ **自动验证**：多层级验证机制确保输出质量
- 🔄 **自动重试**：验证失败时自动重试，提高成功率
- 🎨 **现代化UI**：美观的前端界面，支持实时预览和代码复制

### 技术栈

- **后端**：Flask + OpenAI API
- **前端**：HTML5 + CSS3 + JavaScript (Vanilla)
- **Python库**：自定义`encounter_lib.py`
- **AI模型**：OpenAI GPT-5.1-Codex-Max

---

## 架构设计

### 系统架构图

```
┌─────────────────┐
│   前端 (HTML)    │
│  - 用户输入      │
│  - 代码展示      │
└────────┬─────────┘
         │ HTTP POST
         ▼
┌─────────────────┐
│  Flask后端      │
│  - API路由      │
│  - 请求处理     │
└────────┬─────────┘
         │
         ├─────────────────┐
         ▼                 ▼
┌─────────────────┐  ┌─────────────────┐
│ OpenAI API      │  │ Python沙盒执行  │
│ - 代码生成      │  │ - 受限环境      │
│ - GPT-5.1       │  │ - 安全执行      │
└────────┬────────┘  └────────┬────────┘
         │                     │
         │ Python代码          │ LUA脚本
         ▼                     ▼
┌─────────────────────────────────────┐
│      encounter_lib.py               │
│  - EncounterBuilder类               │
│  - API方法封装                      │
│  - LUA模板生成                      │
└─────────────────────────────────────┘
```

### 数据流

1. **用户输入** → 自然语言故事描述
2. **Prompt构建** → 系统提示词 + 库源码 + 用户故事
3. **AI生成** → Python代码（调用EncounterBuilder API）
4. **沙盒执行** → 受限环境执行Python代码
5. **LUA输出** → 调用`builder.build()`生成LUA脚本
6. **验证** → 格式校验、规则校验、ONLY VICTORY校验
7. **返回结果** → JSON响应包含Python代码和LUA脚本

### 设计原则

1. **AI永远不直接写LUA代码**：只能调用Python函数
2. **严格API限制**：只能使用`EncounterBuilder`类中的方法
3. **模板化生成**：LUA代码通过Python模板生成，确保格式一致
4. **多层验证**：Prompt约束 + 代码约束 + 后端校验
5. **安全第一**：沙盒执行 + 关键字过滤 + 受限导入

---

## 核心模块详解

### 1. encounter_lib.py - 核心函数库

#### 1.1 模块职责

`encounter_lib.py`是整个系统的核心，提供`EncounterBuilder`类，封装了所有生成LUA脚本所需的API。AI只能使用这个库中的方法，不能直接写LUA代码。

#### 1.2 类结构

```python
class EncounterBuilder:
    def __init__(self):
        self.npc_tags = []           # NPC标签列表
        self.lua_lines = []          # 生成的LUA代码行
        self.range_value = 200       # 触发范围
        self._block_stack = []       # 分支栈（用于if/end配对）
        self._base_defined = False   # base变量是否定义
        self._actors_inited = False  # 是否初始化了actors
        self._regroup_done = False   # 是否完成了regroup
        self._active_loops = set()   # 当前活跃的循环动画
```

#### 1.3 API分类

##### A. 基础设置API（必须按顺序调用）

**`set_npcs(tags: List[str])`**
- **功能**：设置NPC标签列表
- **约束**：1-5个NPC，格式必须是`Tag_A`、`Tag_B`等
- **自动设置**：根据NPC数量自动设置`range_value`（1-2人=200，3人以上=450）
- **示例**：
  ```python
  builder.set_npcs(["Tag_A", "Tag_B", "Tag_C"])
  ```

**`init_actors()`**
- **功能**：初始化所有NPC和玩家对象，并验证有效性
- **生成代码**：
  ```lua
  local npcA = World.GetByID("Tag_A")
  local npcB = World.GetByID("Tag_B")
  local player = World.GetByID("Player")
  if not player or not player:IsValid() then return end
  -- ... 其他NPC验证
  ```
- **状态机**：设置`_actors_inited = True`

**`regroup_from_player(forward=120)`**
- **功能**：让NPC从玩家位置重新集合
- **生成代码**：
  ```lua
  local ppos = player:GetPos()
  local base = {X=ppos.X + 120, Y=ppos.Y, Z=ppos.Z}
  local locA = {X=base.X + 0, Y=base.Y + 0, Z=base.Z}
  -- ... NPC移动到locA
  ```
- **状态机**：设置`_regroup_done = True`

##### B. 对话与演出API

**`npc_say(speaker: str, target: str, text: str, duration=3)`**
- **功能**：NPC说话（自动处理LookAt）
- **参数**：
  - `speaker`: NPC标签（如`"Tag_A"`）
  - `target`: 目标（`"Player"`或其他NPC标签）
  - `text`: 对话文本
  - `duration`: 显示时长（秒）
- **自动处理**：
  - 自动添加`LookAt`调用
  - 自动转义危险字符（`--`、`]]`、引号）
- **示例**：
  ```python
  builder.npc_say("Tag_A", "Player", "你好，旅行者！", 3)
  ```

**`npc_react(speaker: str, loop_anim: str)`**
- **功能**：群像反应（其他NPC对说话者的反应）
- **生成代码**：所有其他NPC会`LookAt`说话者并播放指定动画
- **示例**：
  ```python
  builder.npc_react("Tag_A", "Happy")
  # 生成：Tag_B和Tag_C会LookAt Tag_A并播放Happy动画
  ```

**`start_loop(tag: str, anim: str)`**
- **功能**：开始循环动画（自动清理旧动画）
- **智能清理**：如果该NPC已有循环动画，先调用`StopLoop()`
- **示例**：
  ```python
  builder.start_loop("Tag_A", "Pray")
  ```

**`stop_all_loops()`**
- **功能**：停止所有NPC的循环动画
- **使用场景**：移动前、进入战斗前

##### C. UI交互API

**`ui_ask(var_name: str, msg: str, a: str, b: str)`**
- **功能**：双选UI
- **生成代码**：
  ```lua
  local var_name = UI.Ask("msg", "a", "b")
  ```

**`ui_ask_many(var_name: str, title: str, options: List[str])`**
- **功能**：多选UI
- **生成代码**：
  ```lua
  local var_name = UI.AskMany("title", {"opt1", "opt2", "opt3"})
  ```

**`ui_toast(msg: str)`**
- **功能**：显示Toast提示
- **使用场景**：宝箱拾取提示、玩家选择提示等

**`ui_show_dialogue(name: str, text: str)`**
- **功能**：显示旁白/背景叙述（AVG模式）
- **限制**：仅用于"旁白"或"背景叙述"，角色对话必须用`npc_say()`

##### D. 分支控制API

**`if_choice(var_name: str, value: str)`**
- **功能**：Lua if分支开始
- **生成代码**：
  ```lua
  if var_name == "value" then
  ```
- **状态跟踪**：推入`_block_stack`

**`end_if()`**
- **功能**：结束if分支
- **生成代码**：
  ```lua
  end
  ```
- **状态跟踪**：从`_block_stack`弹出
- **错误检查**：如果栈为空会抛出异常

##### E. 战斗与奖励API

**`spawn_chest(item_id: str, dx: int, dy: int)`**
- **功能**：生成宝箱
- **参数**：相对base的偏移坐标
- **示例**：
  ```python
  builder.spawn_chest("武器宝箱1", 40, 20)
  ```

**`spawn_spawner(spawner_id: str, dx: int, dy: int, var_name: str)`**
- **功能**：生成刷怪器
- **参数**：
  - `spawner_id`: `"刷怪器_非人"`或`"刷怪器_人形"`
  - `var_name`: Lua变量名（如`"monster1"`）

**`wait(sec: float)`**
- **功能**：等待（安全封装）
- **约束**：最多30秒
- **格式统一**：避免浮点数精度问题

##### F. 高级模板API

**`battle_victory_sequence(chest_id, chest_dx, chest_dy, spawners, victory_thanks_text)`**
- **功能**：战斗胜利序列模板（ONLY VICTORY强制流程）
- **流程**：
  1. 生成宝箱 → Toast → Wait(拾取)
  2. 刷怪器
  3. Wait(30战斗)
  4. 强制清理 → Happy/Admiring + 感谢
- **CRITICAL**：这是战斗故事的最终结局，调用后不应该再有复杂分支
- **示例**：
  ```python
  builder.battle_victory_sequence(
      "武器宝箱1", 40, 20,
      [("刷怪器_非人", 80, 30, "monster1")],
      "谢谢你，旅行者！"
  )
  ```

**`peaceful_ending_sequence(thanks_text, reward_toast=None)`**
- **功能**：非战斗和平结局序列模板
- **流程**：清理动画 → Happy/Admiring → 感谢玩家 → 可选奖励
- **示例**：
  ```python
  builder.peaceful_ending_sequence("谢谢你，旅行者！", "你获得了100金币。")
  ```

**`early_exit(exit_text, npc_reaction_anim="Shy")`**
- **功能**：提前终止分支（玩家拒绝等情况）
- **流程**：显示退出文本 → NPC反应 → Wait(1.5)
- **示例**：
  ```python
  builder.early_exit("你离开了这里。", "Shy")
  ```

**`npc_exit_and_destroy(dx_start=200)`**
- **功能**：NPC离场并销毁
- **流程**：移动到远处 → Wait(1.4) → Destroy
- **自动调用**：如果脚本结尾没有destroy逻辑，`build()`会自动调用

##### G. 最终导出API

**`build() -> str`**
- **功能**：生成最终的LUA脚本
- **验证**：
  - 检查分支栈是否为空
  - 检查是否调用了必要的方法
  - 检查脚本行数（至少100行）
- **自动处理**：
  - 检查结尾是否有destroy逻辑，没有则自动添加
  - 如果行数不足，自动补`World.Wait(0)`到100行
- **返回**：完整的`World.SpawnEncounter(...)`函数调用

#### 1.4 安全机制

**文本安全**
- `_lua_sanitize_text()`: 转义`--`为`—`，转义`]]`为`] ]`
- `_lua_quote()`: 转义引号、反斜杠、换行

**状态机验证**
- `_assert_ready_for_body_ops()`: 确保已调用`init_actors()`和`regroup_from_player()`
- `_assert_npc_tag()`: 验证NPC标签是否在`set_npcs()`中
- `_assert_target()`: 验证target是否为`"Player"`或有效NPC标签

**分支栈管理**
- `_block_stack`: 跟踪所有`if_choice()`调用
- `build()`时检查栈是否为空，防止语法错误

**动画状态跟踪**
- `_active_loops`: 跟踪当前活跃的循环动画
- `start_loop()`自动清理旧动画，防止状态污染

---

### 2. app.py - Flask后端服务

#### 2.1 模块职责

- 提供RESTful API接口
- 调用OpenAI API生成Python代码
- 在沙盒中执行Python代码
- 验证生成的LUA脚本
- 处理错误和重试逻辑

#### 2.2 核心函数

**`load_system_prompt() -> str`**
- **功能**：加载系统提示词
- **文件**：`system_prompt.txt`
- **用途**：作为AI的"角色设定"和"规则说明"

**`generate_python_code(story, api_key, model) -> str`**
- **功能**：调用OpenAI API生成Python代码
- **流程**：
  1. 加载系统提示词
  2. 读取`encounter_lib.py`源码作为上下文
  3. 构建消息：system prompt + 库源码 + 用户故事
  4. 调用OpenAI API（使用`responses.create`）
  5. 清理输出（移除markdown代码块标记）
- **参数**：
  - `story`: 用户输入的自然语言故事
  - `api_key`: OpenAI API密钥（可选，可从环境变量读取）
  - `model`: 模型名称（可选，默认`gpt-5.1-codex-max`）

**`execute_python_code_sandboxed(python_code) -> str`**
- **功能**：在受限沙盒中执行Python代码
- **安全措施**：
  - 关键字过滤：禁止`subprocess`、`socket`、`open(`等危险操作
  - 受限builtins：只提供安全的builtin函数
  - 受限导入：只能导入`encounter_lib`
  - 直接提供`EncounterBuilder`：减少导入失败
- **执行环境**：
  ```python
  sandbox_globals = {
      "__builtins__": safe_builtins,
      "EncounterBuilder": EncounterBuilder,
      "__name__": "__main__",
      "__file__": "<llm_generated>",
  }
  ```
- **输出捕获**：使用`redirect_stdout`捕获`print()`输出

**`validate_lua(lua_script) -> None`**
- **功能**：验证生成的LUA脚本
- **验证项**：
  1. 必须以`World.SpawnEncounter(`开头
  2. 不能包含注释符号`--`
  3. 不能包含非ASCII的npc变量名（防止使用"玩家"等）
  4. 至少100行
  5. ONLY VICTORY：不能有"被击败/失败"选项
  6. 不能有"调停-失败"、"谈判-失败"等变体
  7. 不能有"未能说服"等选项

**`generate_lua()` - Flask路由**
- **功能**：生成LUA脚本的主接口
- **路由**：`POST /api/generate`
- **请求体**：
  ```json
  {
    "story": "自然语言故事",
    "api_key": "sk-...",  // 可选
    "model": "gpt-5.1-codex-max"  // 可选
  }
  ```
- **响应**：
  ```json
  {
    "success": true,
    "python_code": "生成的Python代码",
    "lua_script": "生成的LUA脚本"
  }
  ```
- **重试机制**：最多重试2次，如果验证失败会带上错误信息重试

#### 2.3 安全机制

**沙盒执行**
- 受限的builtins
- 受限的导入
- 关键字过滤

**输入验证**
- 检查故事内容是否为空
- 检查API key和model是否提供

**输出验证**
- 多层验证确保LUA脚本符合规则
- 自动重试机制提高成功率

---

### 3. system_prompt.txt - AI提示词

#### 3.1 文件职责

`system_prompt.txt`是AI的"角色设定"和"规则说明"，定义了：
- AI的角色（Python代码生成助手）
- 必须遵守的规则
- 可用的API方法
- 代码生成要求
- Few-shot示例

#### 3.2 关键内容

**CRITICAL RULES**
1. 永远不要直接写LUA代码
2. 只能使用`encounter_lib.py`中的API
3. 必须按顺序调用：`set_npcs` → `init_actors` → `regroup_from_player`

**API说明**
- 列出所有可用的API方法
- 说明每个方法的用途和参数

**故事分析要求**
- 时长控制：1-3分钟
- 分支深度：≤2层
- 行数要求：至少100行

**ONLY VICTORY规则**
- `battle_victory_sequence()`是最终结局
- 所有分支都必须是胜利结局
- 禁止"调停-失败"等选项

**Few-shot示例**
- 示例1：有战斗的故事
- 示例2：无战斗的故事
- 示例3：多NPC + 旁白
- 示例4：复杂故事结构（战斗前有分支）
- 示例5：战斗后有"真相揭示"分支

---

### 4. index.html - 前端界面

#### 4.1 界面结构

```
┌─────────────────────────────────┐
│         Header                  │
│    LUA脚本生成器                │
└─────────────────────────────────┘
┌──────────────┬──────────────────┐
│  输入面板     │   输出面板        │
│              │                  │
│ - API设置    │ - Python代码     │
│ - 故事输入   │ - LUA脚本        │
│ - 生成按钮   │ - 复制按钮       │
└──────────────┴──────────────────┘
```

#### 4.2 核心功能

**API设置**
- API Key输入框
- 模型选择下拉框（支持多个模型）

**故事输入**
- 多行文本输入框
- 支持长文本输入

**代码展示**
- Python代码区域（可复制）
- LUA脚本区域（可复制）
- 语法高亮（通过CSS）

**错误处理**
- 错误信息显示
- 加载状态提示

#### 4.3 JavaScript逻辑

**`generateLua()`函数**
- 收集用户输入
- 发送POST请求到`/api/generate`
- 显示加载状态
- 处理响应和错误

**`copyToClipboard()`函数**
- 复制代码到剪贴板
- 显示复制成功提示

---

## API接口文档

### POST /api/generate

生成LUA脚本的主接口。

**请求**
```http
POST /api/generate
Content-Type: application/json

{
  "story": "你的自然语言故事",
  "api_key": "sk-...",  // 可选，不提供则使用环境变量
  "model": "gpt-5.1-codex-max"  // 可选，不提供则使用默认值
}
```

**成功响应** (200 OK)
```json
{
  "success": true,
  "python_code": "from encounter_lib import EncounterBuilder\n\ndef main():\n    ...",
  "lua_script": "World.SpawnEncounter(\n    {X=0, Y=0, Z=0},\n    ..."
}
```

**错误响应** (400/500)
```json
{
  "success": false,
  "error": "错误信息"
}
```

**错误码**
- `400`: 请求参数错误（如故事为空）
- `500`: 服务器内部错误（API调用失败、代码执行错误、验证失败等）

### GET /api/health

健康检查接口。

**响应**
```json
{
  "status": "ok"
}
```

### GET /api

API根路径，返回可用端点列表。

**响应**
```json
{
  "ok": true,
  "endpoints": ["/api/health", "/api/generate"]
}
```

---

## 开发指南

### 环境要求

- Python 3.8+
- pip
- OpenAI API密钥

### 安装步骤

1. **克隆项目**
   ```bash
   git clone <repository-url>
   cd system1
   ```

2. **安装依赖**
   ```bash
   pip install -r requirements.txt
   ```

3. **配置环境变量（可选）**
   ```bash
   # Windows
   set OPENAI_API_KEY=sk-...
   set OPENAI_MODEL=gpt-5.1-codex-max

   # Linux/Mac
   export OPENAI_API_KEY=sk-...
   export OPENAI_MODEL=gpt-5.1-codex-max
   ```

4. **启动服务**
   ```bash
   python app.py
   ```

5. **访问前端**
   打开浏览器访问：`http://localhost:5000/`

### 开发新功能

#### 添加新的API方法

1. **在`encounter_lib.py`中添加方法**
   ```python
   def new_api_method(self, param1, param2):
       """新API方法的文档"""
       self._assert_ready_for_body_ops()  # 如果需要
       # 实现逻辑
       self.lua_lines.append("生成的LUA代码")
   ```

2. **更新`system_prompt.txt`**
   - 在"可用的API方法"部分添加新方法说明
   - 在Few-shot示例中展示用法（如果需要）

3. **添加测试**
   - 在`test_examples.py`中添加测试用例
   - 确保新方法能正确生成LUA代码

#### 修改验证规则

1. **修改`validate_lua()`函数**
   - 在`app.py`中添加新的验证逻辑
   - 确保错误信息清晰

2. **更新`system_prompt.txt`**
   - 在规则部分说明新的验证要求
   - 确保AI知道如何避免触发验证错误

#### 优化Prompt

1. **分析常见错误**
   - 查看错误日志
   - 识别AI常犯的错误

2. **强化规则说明**
   - 在`system_prompt.txt`中明确说明
   - 添加更多Few-shot示例

3. **测试效果**
   - 使用多个故事测试
   - 确保改进有效

### 代码规范

**Python代码**
- 使用类型提示（Type Hints）
- 添加文档字符串（Docstrings）
- 遵循PEP 8规范

**LUA代码生成**
- 确保生成的代码符合`rule.txt`中的所有规则
- 避免硬编码，使用模板化生成
- 注意文本转义，防止LUA脚本错误

**错误处理**
- 使用明确的异常类型
- 提供清晰的错误信息
- 记录详细的错误日志

---

## 部署说明

### 开发环境部署

**Windows**
```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 设置环境变量（可选）
set OPENAI_API_KEY=sk-...
set OPENAI_MODEL=gpt-5.1-codex-max

# 3. 启动服务
python app.py
```

**Linux/Mac**
```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 设置环境变量（可选）
export OPENAI_API_KEY=sk-...
export OPENAI_MODEL=gpt-5.1-codex-max

# 3. 启动服务
python app.py
```

### 生产环境部署

#### 使用Gunicorn（推荐）

1. **安装Gunicorn**
   ```bash
   pip install gunicorn
   ```

2. **创建配置文件`gunicorn_config.py`**
   ```python
   bind = "0.0.0.0:5000"
   workers = 4
   worker_class = "sync"
   timeout = 120
   ```

3. **启动服务**
   ```bash
   gunicorn -c gunicorn_config.py app:app
   ```

#### 使用Docker

1. **创建`Dockerfile`**
   ```dockerfile
   FROM python:3.11-slim
   WORKDIR /app
   COPY requirements.txt .
   RUN pip install --no-cache-dir -r requirements.txt
   COPY . .
   EXPOSE 5000
   CMD ["gunicorn", "-c", "gunicorn_config.py", "app:app"]
   ```

2. **构建和运行**
   ```bash
   docker build -t lua-generator .
   docker run -p 5000:5000 -e OPENAI_API_KEY=sk-... lua-generator
   ```

#### 使用Nginx反向代理

**Nginx配置示例**
```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

### 安全建议

1. **API密钥安全**
   - 不要将API密钥提交到代码仓库
   - 使用环境变量或密钥管理服务
   - 生产环境使用HTTPS

2. **访问控制**
   - 添加认证机制（如JWT）
   - 实现限流（如使用Flask-Limiter）
   - 添加CORS白名单

3. **沙盒安全**
   - 定期审查`execute_python_code_sandboxed()`的安全措施
   - 考虑使用更严格的沙盒（如PyPy沙盒、Docker容器）

---

## 测试指南

### 单元测试

**测试EncounterBuilder API**
```python
# test_examples.py
from encounter_lib import EncounterBuilder

def test_basic_encounter():
    builder = EncounterBuilder()
    builder.set_npcs(["Tag_A"])
    builder.init_actors()
    builder.regroup_from_player()
    builder.npc_say("Tag_A", "Player", "你好", 3)
    lua = builder.build()
    assert "World.SpawnEncounter" in lua
    assert "Tag_A" in lua
```

**运行测试**
```bash
python test_examples.py
```

### 集成测试

**测试完整流程**
```python
# test_integration.py
import requests

def test_generate_api():
    response = requests.post(
        "http://localhost:5000/api/generate",
        json={"story": "玩家遇到一个商人，帮助他击败强盗。"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] == True
    assert "World.SpawnEncounter" in data["lua_script"]
```

### 测试用例

**测试不同类型的故事**

1. **战斗类故事**
   - 输入：涉及敌人/怪物的故事
   - 预期：使用`battle_victory_sequence()`
   - 验证：包含刷怪器、战斗等待、胜利庆祝

2. **非战斗类故事**
   - 输入：纯对话/帮助类故事
   - 预期：使用`peaceful_ending_sequence()`
   - 验证：不包含刷怪器，直接感谢和奖励

3. **拒绝分支**
   - 输入：玩家可能拒绝的故事
   - 预期：使用`early_exit()`
   - 验证：拒绝分支正确终止

4. **复杂分支**
   - 输入：多层分支的故事
   - 预期：嵌套深度≤2层
   - 验证：所有分支都有正确的`end_if()`

### 性能测试

**测试API响应时间**
```python
import time
import requests

def test_performance():
    start = time.time()
    response = requests.post(
        "http://localhost:5000/api/generate",
        json={"story": "测试故事"}
    )
    elapsed = time.time() - start
    print(f"响应时间: {elapsed:.2f}秒")
    assert elapsed < 30  # 应该在30秒内完成
```

---

## 常见问题与故障排除

### Q1: OpenAI API调用失败

**错误信息**：`OpenAI API调用失败: ...`

**可能原因**：
1. API密钥无效或过期
2. 网络连接问题
3. API配额用尽
4. 模型名称错误

**解决方案**：
1. 检查API密钥是否正确
2. 检查网络连接
3. 检查OpenAI账户余额
4. 确认模型名称正确（如`gpt-5.1-codex-max`）

### Q2: Python代码执行错误

**错误信息**：`Python代码执行错误: ...`

**可能原因**：
1. AI生成的代码有语法错误
2. 使用了不存在的API方法
3. 分支不匹配（`if_choice`和`end_if`不配对）

**解决方案**：
1. 查看错误堆栈，定位问题
2. 检查`system_prompt.txt`是否明确说明了API用法
3. 系统会自动重试，如果仍然失败，需要改进prompt

### Q3: LUA验证失败

**错误信息**：`违反 ONLY VICTORY：检测到 UI.AskMany 提供了 "被击败/失败" 选项`

**可能原因**：
1. AI生成了违反规则的选项
2. Prompt约束不够明确

**解决方案**：
1. 系统会自动重试，带上错误信息
2. 如果仍然失败，需要强化`system_prompt.txt`中的规则说明
3. 添加更多Few-shot示例展示正确的做法

### Q4: 生成的LUA脚本没有结尾

**问题**：脚本结尾缺少NPC清理逻辑

**解决方案**：
- 系统已在`build()`方法中添加自动检查
- 如果脚本结尾没有destroy逻辑，会自动添加`npc_exit_and_destroy()`
- 如果问题仍然存在，检查`encounter_lib.py`的`build()`方法

### Q5: 脚本行数不足100行

**问题**：生成的LUA脚本少于100行

**解决方案**：
- 系统会自动补`World.Wait(0)`到100行
- 如果问题仍然存在，检查`build()`方法的自动补行逻辑

### Q6: 前端无法连接后端

**错误信息**：`Failed to fetch`

**可能原因**：
1. 后端服务未启动
2. CORS配置问题
3. 端口被占用

**解决方案**：
1. 确认后端服务已启动（`python app.py`）
2. 检查`app.py`中的CORS配置
3. 检查端口5000是否被占用

### Q7: 沙盒执行被阻止

**错误信息**：`Python代码包含被禁止的危险操作关键字`

**可能原因**：
1. AI生成了危险代码（如`subprocess`、`open(`）
2. 沙盒过滤过于严格

**解决方案**：
1. 检查`execute_python_code_sandboxed()`中的关键字列表
2. 如果误报，调整过滤规则
3. 如果AI确实生成了危险代码，需要改进prompt

---

## 附录

### A. 文件结构

```
system1/
├── app.py                    # Flask后端服务
├── encounter_lib.py          # 核心函数库
├── system_prompt.txt         # AI提示词
├── rule.txt                  # LUA脚本规则
├── design.txt                # 设计文档
├── index.html                # 前端界面
├── requirements.txt          # Python依赖
├── README.md                 # 项目说明
├── ENGINEERING_DOCUMENTATION.md  # 本文档
├── test_examples.py          # 测试用例
├── test_non_combat.py        # 非战斗故事测试
├── sample_fixed_oaktown.py   # 示例代码
└── __pycache__/              # Python缓存
```

### B. 关键常量

**NPC数量限制**
- 最少：1个
- 最多：5个

**Range值**
- 1-2个NPC：200
- 3-5个NPC：450

**等待时间限制**
- 最大：30秒
- 战斗等待：30秒
- 其他等待：建议≤3秒

**脚本行数**
- 最少：100行
- 自动补行：如果不足100行，自动补`World.Wait(0)`

**分支深度**
- 最大：2层

**时长要求**
- 1-3分钟

### C. 资源ID列表

**NPC类型**
- `NPC_Base`（唯一类型）

**道具**
- `武器宝箱1`
- `武器宝箱2`
- `刷怪器_非人`
- `刷怪器_人形`

**动画**
- `Point To`, `Give`, `Wave`, `Pick Up`, `Sit_Ground`, `Sleep`, `Crouch`, `Pray`, `Happy`, `Admiring`, `Shy`, `Frustrated`, `Scared`, `Walk`, `Run`, `Die`, `Melee_Attack_01`, `Hit`

### D. 参考资料

- [OpenAI API文档](https://platform.openai.com/docs)
- [Flask文档](https://flask.palletsprojects.com/)
- [Lua 5.4参考手册](https://www.lua.org/manual/5.4/)

---

## 更新日志

### v1.0.0 (2024)
- 初始版本
- 支持基础的故事生成
- 实现EncounterBuilder API
- 添加沙盒执行和验证机制

### v1.1.0 (2024)
- 添加`peaceful_ending_sequence()`支持非战斗故事
- 添加`early_exit()`支持提前终止
- 添加`ui_show_dialogue()`支持旁白
- 改进验证机制，添加ONLY VICTORY检查

### v1.2.0 (2024)
- 添加自动结尾检查，确保所有故事都有完整结尾
- 改进`system_prompt.txt`，添加更多Few-shot示例
- 增强验证，检查"调停-失败"等变体
- 优化错误处理和重试机制

---

## 联系方式

如有问题或建议，请联系开发团队。

---

**文档版本**：v1.2.0  
**最后更新**：2024年  
**维护者**：开发团队
