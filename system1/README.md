# LUA脚本生成器

这是一个基于AI的自然语言到LUA脚本生成系统。用户输入自然语言故事，系统会调用OpenAI API生成Python代码，执行后生成符合规则的LUA脚本。

## 功能特点

- 🎯 **智能生成**：基于OpenAI GPT-4模型，理解自然语言故事
- 🔒 **规则约束**：严格限制只能使用`encounter_lib.py`中的API，确保生成的LUA代码符合规范
- 🎨 **现代化UI**：美观的前端界面，支持代码查看和复制
- ⚡ **实时执行**：自动执行生成的Python代码，直接输出LUA脚本

## 项目结构

```
system1/
├── encounter_lib.py      # Python函数库（AI只能使用这个库）
├── system_prompt.txt     # 系统提示词（约束AI行为）
├── app.py                # Flask后端API服务
├── index.html            # 前端界面
├── requirements.txt      # Python依赖
└── README.md            # 项目说明
```

## 安装步骤

1. **安装Python依赖**
```bash
pip install -r requirements.txt
```

2. **启动后端服务**
你可以二选一：

- 方式 A：**在前端直接填写 API key 和选择模型**（更方便）
- 方式 B：用环境变量设置默认值（可不填前端）

方式 B 示例：

```bash
set OPENAI_API_KEY=你的key
set OPENAI_MODEL=gpt-5.1-codex-max
```

再启动：

```bash
python app.py
```

3. **打开前端界面**
推荐直接访问：

`http://localhost:5000/`

## 使用方法

1. 在输入框中输入你的自然语言故事
2. 点击"生成LUA脚本"按钮
3. 系统会：
   - 调用OpenAI API生成Python代码
   - 执行Python代码
   - 显示生成的LUA脚本和Python代码
4. 可以复制生成的代码使用

## API说明

### POST /api/generate
生成LUA脚本

**请求体：**
```json
{
  "story": "你的故事内容"
}
```

**响应：**
```json
{
  "success": true,
  "python_code": "生成的Python代码",
  "lua_script": "生成的LUA脚本"
}
```

## 核心设计原则

1. **AI永远不直接写LUA代码**：只能调用Python函数
2. **严格API限制**：只能使用`EncounterBuilder`类中的14个方法
3. **模板化生成**：LUA代码通过Python模板生成，确保格式一致
4. **规则遵循**：生成的代码必须符合`rule.txt`中的所有规则

## 注意事项

- 确保已配置OpenAI API Key（在`app.py`中）
- 生成的Python代码会在服务器端执行，请确保环境安全
- 建议在本地开发环境使用，生产环境需要添加认证和限流

## 技术栈

- **后端**：Flask + OpenAI API
- **前端**：HTML + CSS + JavaScript
- **Python库**：encounter_lib.py（自定义）
