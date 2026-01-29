@echo off
echo 正在启动LUA脚本生成器后端服务...
echo.
echo 请确保已安装Python依赖：pip install -r requirements.txt
echo.
if "%OPENAI_API_KEY%"=="" (
  echo [提示] 未设置 OPENAI_API_KEY 环境变量。
  echo 你可以在前端页面里直接填写 API Key；也可以在此处设置：
  echo   set OPENAI_API_KEY=你的key
  echo   set OPENAI_MODEL=gpt-5.1-codex-max
  echo.
)
python app.py
pause
