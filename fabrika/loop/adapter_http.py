"""KOVAN — HTTP model adapter (OpenAI-compatible /chat/completions).

Purpose: connect the loop runner's `Adapter` interface to a real model.
Contract:
- the adapter ONLY produces the diff (the proposed change); signals such as
  "tests passed" are NOT reported by the model. Signals come from the
  verification layer (verify.py). This is the code-level counterpart of the
  rule "the agent's own test does not validate its own code".
- On a network/JSON error it tries twice, then raises AdapterError.
  The runner sees this as "no signal" and the gates stay closed (fail-closed).

Usage:
    from adapter_http import HttpAdapter
    a = HttpAdapter(base_url="https://api.x.com/v1",
                    api_key="...", model="...")
    cand = a.propose(task, attempt=1)
"""

from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from runner import Candidate, Task

DEFAULT_TIMEOUT = 60.0
MAX_ATTEMPTS = 2
SYSTEM_PROMPT = (
    "Sen KOVAN fabrikasinin kodlayicisisin. Gorev icin TEK bir unified diff "
    "uretirsin. Kurallar: (1) yalnizca verilen dosyalara dokun, (2) kod "
    "yazmadan once test ekle, (3) .secrets/ ve anayasa/ altina yazma, "
    "(4) yanitini SADECE JSON olarak ver: {\"diff\": \"...\", \"not\": \"...\"}."
)


class AdapterError(RuntimeError):
    """Model call failed: the runner must stay closed with 'no signal'."""


class HttpAdapter:
    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        timeout: float = DEFAULT_TIMEOUT,
        max_tokens: int = 1200,
        temperature: float = 0.2,
        egress_log: Path | None = None,
    ):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.egress_log = Path(egress_log) if egress_log else None

    # -- public ---------------------------------------------------------
    def propose(self, task: Task, attempt: int) -> Candidate:
        content = self._call(self._prompt(task, attempt))
        data = extract_json(content)
        if data is None or not data.get("diff"):
            raise AdapterError("model yanıtı JSON/diff içermiyor")
        return Candidate(
            task_id=task.id,
            tokens=0,  # the real bill comes from the provider; not measured here
            diff=str(data["diff"]),
            signals={"not": str(data.get("not", ""))[:400]},
        )

    # -- private --------------------------------------------------------
    def _prompt(self, task: Task, attempt: int) -> list[dict[str, str]]:
        user_lines = [
            f"Görev: {task.title}",
            f"Değişiklik sınıfı: {task.change_class.value}",
            f"Dokunulacak dosyalar: {', '.join(task.touches) or 'belirtilmedi'}",
        ]
        if attempt > 1:
            user_lines.append(
                "Önceki deneme kapılarda düştü. Diff'i KÜÇÜLT ve testleri güçlendir; "
                "testi zayıflatmak yasak."
            )
        user_lines.append("Unified diff üret ve JSON alanına yaz.")
        return [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "\n".join(user_lines)},
        ]

    def _call(self, messages: list[dict[str, str]]) -> str:
        last_error = ""
        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                content = self._post(messages)
                self._log_egress("ok")
                return content
            except AdapterError as e:
                self._log_egress(f"hata: {str(e)[:80]}")
                last_error = str(e)
                if attempt < MAX_ATTEMPTS:
                    time.sleep(0.5 * attempt)
        raise AdapterError(last_error)

    def _log_egress(self, result: str) -> None:
        """Writes every outbound call to the audit file (GOVERNANCE §4)."""
        if not self.egress_log:
            return
        record = {
            "ts": round(time.time(), 3),
            "host": self.base_url,
            "model": self.model,
            "sonuc": result[:120],
        }
        with self.egress_log.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    def _post(self, messages: list[dict[str, str]]) -> str:
        request = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(
                {
                    "model": self.model,
                    "messages": messages,
                    "temperature": self.temperature,
                    "max_tokens": self.max_tokens,
                }
            ).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            raise AdapterError(f"HTTP {e.code}: {e.read()[:200]!r}")
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            raise AdapterError(f"bağlantı hatası: {e}")
        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as e:
            raise AdapterError(f"yanıt biçimi beklenmedik: {e}")


def extract_json(text: str) -> dict[str, Any] | None:
    """Extracts the first JSON object from the response (tolerates code fences)."""
    if not text:
        return None
    cleaned = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    try:
        data = json.loads(cleaned)
        return data if isinstance(data, dict) else None
    except json.JSONDecodeError:
        pass
    match = re.search(r"\{.*\}", cleaned, re.S)
    if match:
        try:
            data = json.loads(match.group(0))
            return data if isinstance(data, dict) else None
        except json.JSONDecodeError:
            return None
    return None
