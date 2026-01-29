"""
后端API服务：接收自然语言故事，调用 OpenAI Codex 模型生成 Python 代码，
再运行该 Python（受限沙盒）输出稳定的 Lua（World.SpawnEncounter）。
"""
import io
import os
import re
import sys
import textwrap
import traceback
from contextlib import redirect_stdout

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from openai import OpenAI

from encounter_lib import EncounterBuilder

app = Flask(__name__)
CORS(app)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-5.1-codex-max").strip()

# 读取系统提示词
def load_system_prompt():
    """加载系统提示词"""
    prompt_path = os.path.join(os.path.dirname(__file__), 'system_prompt.txt')
    if os.path.exists(prompt_path):
        with open(prompt_path, 'r', encoding='utf-8') as f:
            return f.read()
    else:
        # 如果文件不存在，返回默认提示词
        return """你是一位专业的Python代码生成助手。你的任务是：根据用户提供的自然语言故事，生成Python代码来创建LUA脚本。

CRITICAL RULES - 你必须严格遵守：

1. **永远不要直接写LUA代码**
   - 你只能编写Python代码
   - 你只能使用encounter_lib.py中的EncounterBuilder类及其方法
   - 禁止在代码中直接输出LUA字符串或LUA代码

2. **必须导入EncounterBuilder**
   ```python
   from encounter_lib import EncounterBuilder
   ```

3. **工作流程**
   - 创建EncounterBuilder实例：`builder = EncounterBuilder()`
   - 使用builder的方法构建脚本
   - 最后调用`builder.build()`获取LUA脚本
   - 打印结果：`print(builder.build())`

4. **可用的API方法（只能使用这些）**
   - set_npcs(tags): 设置NPC标签列表，1-5个
   - init_actors(): 初始化所有NPC和玩家对象
   - regroup_from_player(forward=120): NPC集合到玩家附近
   - npc_say(speaker, target, text, duration=3): NPC说话
   - npc_react(speaker, loop_anim): 其他NPC对说话者的反应
   - start_loop(tag, anim): 开始循环动画
   - stop_all_loops(): 停止所有循环动画
   - ui_ask(var_name, msg, a, b): 双选UI
   - ui_ask_many(var_name, title, options): 多选UI
   - if_choice(var_name, value): if分支开始
   - end_if(): if分支结束
   - spawn_chest(item_id, dx, dy): 生成宝箱
   - spawn_spawner(spawner_id, dx, dy, var_name): 生成刷怪器
   - wait(sec): 等待（最多30秒）
   - npc_exit_and_destroy(dx_start=200): NPC离场并销毁
   - build(): 生成最终的LUA脚本

5. **故事分析要求**
   - 分析故事背景、年代、人物性格
   - 根据故事决定NPC数量（1-5个）
   - 根据故事决定是否需要战斗流程
   - 确保对话符合人物性格，自然不机械化
   - 确保脚本时长在1-3分钟之间
   - 确保生成的LUA代码至少100行

6. **代码生成要求**
   - 必须包含完整的错误处理
   - 代码必须可以直接运行
   - 输出格式：只输出Python代码，不要包含markdown代码块标记
   - 不要添加注释或解释，只输出可执行的Python代码

7. **禁止事项**
   - 禁止直接写LUA代码
   - 禁止使用encounter_lib.py中没有的方法
   - 禁止在代码中添加markdown格式
   - 禁止输出解释性文字，只输出代码

现在，根据用户的故事，生成Python代码："""

def generate_python_code(story: str, api_key: str | None = None, model: str | None = None):
    """调用OpenAI API生成Python代码"""
    use_key = (api_key or "").strip() or OPENAI_API_KEY
    use_model = (model or "").strip() or OPENAI_MODEL
    if not use_key:
        raise Exception("未提供 API key（请在前端填写，或设置 OPENAI_API_KEY 环境变量）")
    if not use_model:
        raise Exception("未提供 model（请在前端选择，或设置 OPENAI_MODEL 环境变量）")

    system_prompt = load_system_prompt()
    # 作为“库文档”上下文：把当前 encounter_lib.py 源码一并喂给模型，只读参考
    lib_path = os.path.join(os.path.dirname(__file__), "encounter_lib.py")
    try:
        with open(lib_path, "r", encoding="utf-8") as f:
            lib_source = f.read()
    except OSError:
        lib_source = ""
    
    try:
        client = OpenAI(api_key=use_key)
        result = client.responses.create(
            model=use_model,
            input=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": (
                        "下面是你可以使用的 Python 函数库源码（只读，不要修改，不要重复定义）。"
                        "注意：你输出时禁止出现任何 ``` 代码块标记：\n\n"
                        f"{lib_source}"
                    ),
                },
                {"role": "user", "content": story},
            ],
            reasoning={"effort": "high"},
        )

        python_code = (getattr(result, "output_text", None) or "").strip()
        if not python_code:
            raise Exception("模型没有返回任何代码")
        
        # 移除可能的markdown代码块标记
        python_code = python_code.replace("\r\n", "\n").strip()
        if python_code.startswith("```"):
            python_code = python_code.split("```", 2)[1].strip()
        
        return python_code.strip()
    except Exception as e:
        raise Exception(f"OpenAI API调用失败: {str(e)}")

def _safe_import(name, globals=None, locals=None, fromlist=(), level=0):
    # 只允许导入 encounter_lib（让“from encounter_lib import EncounterBuilder”可用）
    if name != "encounter_lib":
        raise ImportError(f"Import blocked: {name}")
    import encounter_lib  # noqa: F401
    return sys.modules["encounter_lib"]


def execute_python_code_sandboxed(python_code: str) -> str:
    """受限沙盒执行 LLM 生成的 Python，并返回 stdout"""
    if not isinstance(python_code, str) or not python_code.strip():
        raise Exception("Python代码为空")

    # 基础防护：禁止明显危险的关键字（仍以沙盒为准）
    banned = ("subprocess", "socket", "shutil", "ctypes", "winreg", "pathlib", "open(", "eval(", "exec(")
    lower = python_code.lower()
    if any(b in lower for b in banned):
        raise Exception("Python代码包含被禁止的危险操作关键字")

    safe_builtins = {
        "print": print,
        "len": len,
        "range": range,
        "enumerate": enumerate,
        "min": min,
        "max": max,
        "sum": sum,
        "str": str,
        "int": int,
        "float": float,
        "bool": bool,
        "list": list,
        "dict": dict,
        "set": set,
        "tuple": tuple,
        # 允许常见异常与错误处理（否则 except Exception 会 NameError）
        "Exception": Exception,
        "ValueError": ValueError,
        "TypeError": TypeError,
        "RuntimeError": RuntimeError,
        "__import__": _safe_import,
    }

    # 允许代码按提示去 import encounter_lib，但也直接提供 EncounterBuilder，减少失败率
    sandbox_globals = {
        "__builtins__": safe_builtins,
        "EncounterBuilder": EncounterBuilder,
        # 兼容常见脚手架写法：if __name__ == "__main__"
        "__name__": "__main__",
        "__file__": "<llm_generated>",
        "__package__": None,
    }

    buf = io.StringIO()
    try:
        code = textwrap.dedent(python_code).strip() + "\n"
        with redirect_stdout(buf):
            exec(compile(code, "<llm_generated>", "exec"), sandbox_globals, {})
    except Exception as e:
        tb = traceback.format_exc(limit=8)
        raise Exception(f"Python代码执行错误: {e}\n{tb}")

    out = buf.getvalue().strip()
    if not out:
        raise Exception("Python代码没有打印任何输出（需要 print(builder.build())）")
    return out


def validate_lua(lua_script: str) -> None:
    lua_script = (lua_script or "").strip()
    if not lua_script.startswith("World.SpawnEncounter("):
        raise Exception("Lua输出不以 World.SpawnEncounter( 开头")
    if "--" in lua_script:
        raise Exception("Lua输出包含注释符号 --（规则禁止）")
    # 拒绝出现非ASCII的 npc 变量后缀（常见错误：把“玩家”当tag导致 npc家）
    if re.search(r"npc[^\x00-\x7F]", lua_script):
        raise Exception("Lua输出包含非法 npc 变量名（疑似使用了非ASCII的Tag/目标，比如“玩家”）")
    # 粗略行数约束：至少100行
    if lua_script.count("\n") + 1 < 100:
        raise Exception("Lua输出行数不足100行（规则要求至少100行）")

    # ONLY VICTORY（启发式校验）：禁止把“被击败/失败”作为战斗结果选项
    if re.search(r'UI\.Ask\([^\n]*"被击败"', lua_script) or re.search(r'UI\.Ask\([^\n]*"失败"', lua_script):
        raise Exception("违反 ONLY VICTORY：检测到 UI.Ask 提供了 “被击败/失败” 选项")
    if re.search(r'UI\.AskMany\([^\n]*\{[^\}]*"被击败"', lua_script) or re.search(r'UI\.AskMany\([^\n]*\{[^\}]*"失败"', lua_script):
        raise Exception("违反 ONLY VICTORY：检测到 UI.AskMany 提供了 “被击败/失败” 选项")

@app.route("/", methods=["GET"])
def index():
    """提供前端页面（避免访问 / 出现 404）"""
    return send_from_directory(os.path.dirname(__file__), "index.html")

@app.route("/api", methods=["GET"])
def api_root():
    """API 根路径提示（避免访问 /api 出现 404）"""
    return jsonify({"ok": True, "endpoints": ["/api/health", "/api/generate"]})

@app.route('/api/generate', methods=['POST'])
def generate_lua():
    """生成LUA脚本的主接口"""
    try:
        data = request.get_json()
        story = data.get('story', '').strip()
        api_key = (data.get("api_key") or "").strip()
        model = (data.get("model") or "").strip()
        
        if not story:
            return jsonify({'error': '故事内容不能为空'}), 400

        # 允许最多重试2次（当 Lua 校验不通过时，让模型修正 Python）
        last_err = None
        python_code = ""
        lua_script = ""
        for attempt in range(1, 3):
            prompt = story if attempt == 1 else (
                story
                + "\n\n上一次生成失败，错误如下，请修正并重新生成 Python 代码：\n"
                + str(last_err)
            )
            python_code = generate_python_code(prompt, api_key=api_key, model=model)
            lua_script = execute_python_code_sandboxed(python_code)
            try:
                validate_lua(lua_script)
                last_err = None
                break
            except Exception as ve:
                last_err = ve
                continue

        if last_err is not None:
            raise last_err

        return jsonify({
            'success': True,
            'python_code': python_code,
            'lua_script': lua_script
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/health', methods=['GET'])
def health():
    """健康检查接口"""
    return jsonify({'status': 'ok'})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
