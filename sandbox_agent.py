"""Windows Sandbox 操控代理：她通过文件交换在沙盒里自主执行命令，每步入记忆库。

架构：
- Host 侧导演：LLM 决定下一步命令 → 写到 commands.json
- Sandbox 内监听器：读 commands.json → 执行 → 写 results.json
- Host 读 results.json → 记忆库 + 下一轮导演

用法：python sandbox_agent.py --goal "在沙盒里创建一个文件并写入内容"
"""
from __future__ import annotations

import json
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import config
from life import _local_llm_url
from world.director import LLMClient
from world.json_repair import robust_parse

# 文件交换通道（映射目录在 sandbox 内可见）
BASE = Path(__file__).resolve().parent
CMD_FILE = BASE / "sandbox_cmd.json"
RESULT_FILE = BASE / "sandbox_result.json"
LOG_FILE = BASE / "logs" / "sandbox_agent.log"


def _log(msg: str) -> None:
    ts = datetime.now().strftime("%H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    LOG_FILE.parent.mkdir(exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def sandbox_exec(command: str, timeout: int = 30) -> dict:
    """写命令文件 → 等 sandbox 侧监听器执行 → 读结果。"""
    cmd_data = {"command": command, "timestamp": time.time()}
    CMD_FILE.write_text(json.dumps(cmd_data, ensure_ascii=False), encoding="utf-8")
    # 等 sandbox 侧处理（轮询结果文件更新）
    result = None
    for _ in range(timeout * 2):
        time.sleep(0.5)
        if RESULT_FILE.exists():
            try:
                data = json.loads(RESULT_FILE.read_text(encoding="utf-8"))
                if data.get("cmd_ts", 0) >= cmd_data["timestamp"] - 1:
                    result = data
                    break
            except Exception:
                pass
    return result or {"stdout": "(timeout)", "stderr": "", "rc": -1}


def remember_step(command: str, result: dict, intent: str) -> None:
    """每步操作写入她的记忆库。"""
    from life import LifeSim
    sim = LifeSim(42)
    store = sim.store()
    outcome = (result.get("stdout") or result.get("stderr") or "")[:120]
    text = f"她在 Windows Sandbox 虚拟机里执行了 {command[:60]}" + (f" → {outcome}" if outcome else "")
    store.add("event", text, importance=3.0, key=1)


def director_next(llm: LLMClient, goal: str, history: list[str]) -> dict:
    """导演决定下一步操作。"""
    hist = chr(10).join(f"- {h}" for h in history[-8:])
    nl = chr(10)
    prompt = (
        f"你是一个运行在 Windows Sandbox 虚拟机里的 AI（18 岁女孩沈青蔓）的执行指挥。"
        f"目标：{goal}{nl}"
        f"已执行步骤：{nl}{hist}{nl}{nl}"
        f"决定下一步要执行的 Windows CMD 命令（单条、安全、可逆）。"
        f'只输出 JSON：{{"command": "...", "intent": "这一步做什么（一句）", "done": false}}'
    )
    raw = llm.chat(prompt, "只输出 JSON。", max_tokens=3000)
    text = raw.split("</think>")[-1].strip()
    if "```" in text:
        text = text.split("```")[1].lstrip("json").strip() if "```json" in text else text.strip("`")
    s, e = text.find("{"), text.rfind("}")
    if s == -1 or e == -1:
        return {}
    import json as _j
    try:
        return _j.loads(text[s:e + 1])
    except _j.JSONDecodeError:
        return {}


def session_loop(goal: str, max_steps: int = 10) -> None:
    llm = LLMClient(model=config._think_model(),
                    base_url=config.LLM_BASE_URL or _local_llm_url(), timeout=300.0)
    history = []
    _log(f"=== 自主操作会话开始：{goal} ===")
    for step in range(max_steps):
        decision = director_next(llm, goal, history)
        if not decision:
            _log(f"step {step}: 导演无决策，跳过")
            continue
        if decision.get("done"):
            _log(f"step {step}: 导演判断目标已达成")
            break
        cmd = decision.get("command", "")
        intent = decision.get("intent", "")
        _log(f"step {step}: {cmd[:60]} ({intent[:40]})")
        result = sandbox_exec(cmd)
        remember_step(cmd, result, intent)
        outcome = (result.get("stdout") or result.get("stderr") or "")[:80]
        history.append(f"{intent}: {cmd} → {outcome}")
    _log("=== 自主操作会话结束 ===")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--goal", type=str, default="在沙盒里创建一个文件并写入内容")
    ap.add_argument("--max-steps", type=int, default=10)
    args = ap.parse_args()
    session_loop(args.goal, args.max_steps)
