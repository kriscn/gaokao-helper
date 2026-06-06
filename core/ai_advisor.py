"""AI 选校顾问 — 多 API 支持（DeepSeek / Claude / GPT）。"""

import json
import os
import requests

_PROMPT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "prompts")
_PROMPT_PATH = os.path.join(_PROMPT_DIR, "zhangxuefeng.txt")


def load_prompt_template():
    """加载提示词模板。"""
    if not os.path.exists(_PROMPT_PATH):
        return ""
    with open(_PROMPT_PATH, "r", encoding="utf-8") as f:
        return f.read()


def _get_env(key):
    """从 .env 或环境变量取值。"""
    val = os.environ.get(key)
    if val:
        return val
    # 从 .env 文件读取
    env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line.startswith(key + "="):
                    return line.split("=", 1)[1].strip().strip("\"'")
    return ""


def _render_prompt(template, variables):
    """简单的模板渲染，替换 {{var}} 占位符。"""
    result = template
    for key, val in variables.items():
        result = result.replace("{{" + key + "}}", str(val))
    return result


# ── API 调用器 ────────────────────────────────────


def call_deepseek(system_prompt, user_message, model="deepseek-chat"):
    """调用 DeepSeek API。"""
    api_key = _get_env("DEEPSEEK_API_KEY")
    if not api_key:
        return {"error": "未配置 DEEPSEEK_API_KEY"}
    try:
        resp = requests.post(
            "https://api.deepseek.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                "temperature": 0.7,
                "max_tokens": 2048,
            },
            timeout=60,
        )
        resp.raise_for_status()
        data = resp.json()
        return {"text": data["choices"][0]["message"]["content"], "provider": "deepseek"}
    except Exception as e:
        return {"error": f"DeepSeek API 调用失败: {e}"}


def call_claude(system_prompt, user_message, model="claude-sonnet-4-20250514"):
    """调用 Claude API。"""
    api_key = _get_env("ANTHROPIC_API_KEY")
    if not api_key:
        return {"error": "未配置 ANTHROPIC_API_KEY"}
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=api_key)
        resp = client.messages.create(
            model=model,
            system=system_prompt,
            messages=[{"role": "user", "content": user_message}],
            max_tokens=2048,
            temperature=0.7,
        )
        return {"text": resp.content[0].text, "provider": "claude"}
    except Exception as e:
        return {"error": f"Claude API 调用失败: {e}"}


def call_gpt(system_prompt, user_message, model="gpt-4o"):
    """调用 OpenAI GPT API。"""
    api_key = _get_env("OPENAI_API_KEY")
    if not api_key:
        return {"error": "未配置 OPENAI_API_KEY"}
    try:
        resp = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                "temperature": 0.7,
                "max_tokens": 2048,
            },
            timeout=60,
        )
        resp.raise_for_status()
        data = resp.json()
        return {"text": data["choices"][0]["message"]["content"], "provider": "gpt"}
    except Exception as e:
        return {"error": f"GPT API 调用失败: {e}"}


# ── 统一接口 ──────────────────────────────────────

AVAILABLE_PROVIDERS = []

if _get_env("DEEPSEEK_API_KEY"):
    AVAILABLE_PROVIDERS.append(("deepseek", "DeepSeek"))
if _get_env("ANTHROPIC_API_KEY"):
    AVAILABLE_PROVIDERS.append(("claude", "Claude"))
if _get_env("OPENAI_API_KEY"):
    AVAILABLE_PROVIDERS.append(("gpt", "GPT"))


def ask_advisor(rank, subjects, plan_summary, policy_hotspots="", provider="deepseek", system_prompt_override=None):
    """统一接口：用指定 AI 分析选校方案。

    参数：
        rank: 位次
        subjects: 选科字符串
        plan_summary: 方案摘要文本
        policy_hotspots: 当前政策热点文本
        provider: deepseek / claude / gpt
        system_prompt_override: 可选，覆盖默认的提示词
    返回：
        {"text": "...", "provider": "deepseek"} 或 {"error": "..."}
    """
    template = system_prompt_override or load_prompt_template()
    if not template:
        return {"error": "提示词模板未找到，请检查 prompts/zhangxuefeng.txt"}

    user_msg = _render_prompt(template, {
        "rank": str(rank),
        "subjects": subjects,
        "plan_summary": plan_summary,
        "policy_hotspots": policy_hotspots,
    })

    callers = {
        "deepseek": call_deepseek,
        "claude": call_claude,
        "gpt": call_gpt,
    }
    caller = callers.get(provider)
    if not caller:
        return {"error": f"不支持的 API 提供商: {provider}，可选: {list(callers.keys())}"}
    return caller(template, user_msg)
