from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from .application import build_orchestrator
from .config import AppConfig
from .gmail import GmailAuthError, GmailClient, build_gmail_service
from .local_llm import check_local_llm
from .orchestration import Request
from .skill_loader import load_domain_skill


def run_web_app(config: AppConfig, host: str = "127.0.0.1", port: int = 8765) -> None:
    orchestrator = build_orchestrator(gmail_factory=lambda: _build_gmail_client(config))

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            if self.path == "/" or self.path.startswith("/?"):
                self._send_html(_index_html())
                return
            if self.path == "/api/status":
                self._send_json(_status(config))
                return
            self.send_error(404)

        def do_POST(self) -> None:
            if self.path != "/api/chat":
                self.send_error(404)
                return
            try:
                payload = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))))
                self._send_json(handle_chat(payload, orchestrator))
            except GmailAuthError as exc:
                self._send_json({"ok": False, "text": f"Gmail authorization error: {exc}"}, status=401)
            except Exception as exc:  # pragma: no cover - final HTTP safety net
                self._send_json({"ok": False, "text": f"Error: {exc}"}, status=500)

        def log_message(self, format: str, *args: Any) -> None:
            return

        def _send_html(self, html: str, status: int = 200) -> None:
            data = html.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _send_json(self, payload: dict[str, Any], status: int = 200) -> None:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    server = ThreadingHTTPServer((host, port), Handler)
    print(f"MyAssistant web UI running at http://{host}:{port}")
    server.serve_forever()


def handle_chat(payload: dict[str, Any], orchestrator: Any) -> dict[str, Any]:
    result = orchestrator.handle(
        Request(
            text=str(payload.get("message") or ""),
            session_id=str(payload.get("session_id") or "web-default"),
            source="web",
            confirmation_id=str(payload["confirmation_id"]) if payload.get("confirmation_id") else None,
        )
    )
    return {
        "ok": True,
        "agent": result.agent.value,
        "status": result.status.value,
        "executed": result.executed,
        "workflow_id": result.workflow_id,
        "confirmation_id": result.confirmation_id,
        "artifacts": list(result.artifacts),
        "text": result.text,
    }


def _build_gmail_client(config: AppConfig) -> GmailClient:
    service = build_gmail_service(
        credentials_file=config.gmail.credentials_file,
        token_file=config.gmail.token_file,
        scopes=config.gmail.scopes,
    )
    return GmailClient(service)


def _status(config: AppConfig) -> dict[str, Any]:
    llm = check_local_llm(config.local_llm_base_url, config.local_llm_model)
    gmail_status: dict[str, Any]
    try:
        profile = _build_gmail_client(config).get_profile()
        gmail_status = {
            "ok": True,
            "email": profile.email_address,
            "messages": profile.messages_total,
            "threads": profile.threads_total,
        }
    except Exception as exc:
        gmail_status = {"ok": False, "detail": str(exc)}
    return {
        "gmail": gmail_status,
        "skills": {
            "gmail": load_domain_skill("gmail") is not None,
        },
        "llm": {
            "ok": llm.available,
            "model": llm.configured_model,
            "base_url": llm.base_url,
            "detail": llm.detail,
        },
    }


def _index_html() -> str:
    return """<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>MyAssistant</title>
  <style>
    :root { color-scheme: light dark; font-family: "Segoe UI", Arial, sans-serif; }
    body { margin: 0; background: #101114; color: #f4f4f5; }
    main { max-width: 1040px; margin: 0 auto; padding: 24px; display: grid; grid-template-columns: 1fr 320px; gap: 20px; }
    h1 { font-size: 24px; margin: 0 0 16px; }
    .panel { border: 1px solid #33363d; border-radius: 8px; background: #181a1f; padding: 16px; }
    .chat { min-height: 420px; white-space: pre-wrap; line-height: 1.5; }
    textarea { width: 100%; min-height: 92px; resize: vertical; border-radius: 6px; border: 1px solid #3d414b; padding: 10px; box-sizing: border-box; background: #101114; color: #f4f4f5; }
    button { margin-top: 10px; border: 0; border-radius: 6px; padding: 10px 14px; background: #18a058; color: white; cursor: pointer; }
    button:disabled { opacity: .55; cursor: not-allowed; }
    .muted { color: #a1a1aa; font-size: 13px; }
    .examples button { display: block; width: 100%; background: #2b2f38; text-align: left; margin: 8px 0; }
    .status { font-size: 13px; line-height: 1.5; white-space: pre-wrap; }
    @media (max-width: 820px) { main { grid-template-columns: 1fr; padding: 14px; } }
  </style>
</head>
<body>
<main>
  <section>
    <h1>MyAssistant</h1>
    <div id="chat" class="panel chat">本地助手已就绪。危险 Gmail 操作默认只预演；要真正执行，请在指令里写“确认执行”。</div>
    <div class="panel" style="margin-top: 12px;">
      <textarea id="message" placeholder="例如：搜索 parchment"></textarea>
      <button id="send">发送</button>
    </div>
  </section>
  <aside>
    <div class="panel status" id="status">加载状态中...</div>
    <div class="panel examples" style="margin-top: 12px;">
      <div class="muted">示例</div>
      <button data-msg="整理今天的邮件">整理今天的邮件</button>
      <button data-msg="搜索 parchment">搜索 parchment</button>
      <button data-msg="清除所有验证码邮件">清除所有验证码邮件</button>
      <button data-msg="确认执行 清除所有验证码邮件">确认执行 清除所有验证码邮件</button>
      <button data-msg="分类整理邮件">分类整理邮件</button>
    </div>
  </aside>
</main>
<script>
const chat = document.getElementById("chat");
const message = document.getElementById("message");
const send = document.getElementById("send");
const statusBox = document.getElementById("status");

async function refreshStatus() {
  const res = await fetch("/api/status");
  const data = await res.json();
  statusBox.textContent =
    `Gmail: ${data.gmail.ok ? data.gmail.email : "未就绪"}\\n` +
    `Messages: ${data.gmail.messages ?? "-"}\\n` +
    `LLM: ${data.llm.ok ? "可用" : "未连接"}\\n` +
    `Model: ${data.llm.model}\\n` +
    `Endpoint: ${data.llm.base_url}\\n` +
    `${data.llm.detail}`;
}

async function submit() {
  const text = message.value.trim();
  if (!text) return;
  send.disabled = true;
  chat.textContent += `\\n\\n你：${text}\\n`;
  message.value = "";
  try {
    const res = await fetch("/api/chat", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({message: text}) });
    const data = await res.json();
    chat.textContent += `助手：${data.text}`;
  } catch (err) {
    chat.textContent += `助手：请求失败：${err}`;
  } finally {
    send.disabled = false;
    chat.scrollTop = chat.scrollHeight;
    refreshStatus();
  }
}

send.addEventListener("click", submit);
message.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) submit();
});
document.querySelectorAll("[data-msg]").forEach(button => {
  button.addEventListener("click", () => { message.value = button.dataset.msg; submit(); });
});
refreshStatus();
</script>
</body>
</html>"""
