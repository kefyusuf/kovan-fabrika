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
    "(4) yanitini SADECE JSON olarak ver: {\"diff\": \"...\", \"not\": \"...\"}. "
    "(5) Diff basliklari --- a/<dosya> ve +++ b/<dosya> biciminde olmali; "
    "@@ basliklarindaki satir baslangic ve sayi alanlarini eksiksiz hesapla; "
    "diff satirlarindaki girintiyi (bosluklari) birebir koru; "
    "baglam satirlarini dosyadaki haliyle kopyala, olmayan satir uydurma; "
    "yeni isimler kullaniyorsan import satirlarini da guncelle. "
    "Ornek gecerli diff:\n"
    "--- a/dosya.py\n+++ b/dosya.py\n@@ -3,3 +3,3 @@\n"
    " def ornek(x):\n"
    "-    return x + 1\n"
    "+    return x + 2\n"
    "     # yorum\n"
)


class AdapterError(RuntimeError):
    """Model call failed: the runner must stay closed with 'no signal'."""


_HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))?(?: \+(\d+)(?:,(\d+))?)? @@(.*)$")


def _locate_old_start(
    repo: Path, rel: str, old_texts: list[str], stated: int
) -> int | None:
    """1-based line where old_texts occurs in repo/rel (nearest to stated)."""
    if not old_texts:
        return None
    root = repo.resolve()
    target = (root / rel).resolve()
    if not target.is_relative_to(root):
        return None
    try:
        file_lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None
    best: int | None = None
    width = len(old_texts)
    for start in range(len(file_lines) - width + 1):
        if file_lines[start : start + width] == old_texts and (
            best is None or abs(start + 1 - stated) < abs(best - stated)
        ):
            best = start + 1
    return best


def recount_hunks(diff: str, repo: Path | None = None) -> str:
    """Recompute hunk line counts from the diff body.

    Models routinely miscount hunk headers (live pilot, §45), which
    makes `git apply` reject otherwise correct diffs. Counts are
    derived from the body lines themselves ('\\' markers count for
    neither side); blank context lines are emitted as proper " "
    lines. When `repo` is given, hunk starts are also relocated:
    the old-side line sequence is searched in the target file and
    the nearest occurrence wins; new starts follow from the
    cumulative per-file delta.
    """
    lines = diff.split("\n")
    out: list[str] = []
    deltas: dict[str, int] = {}
    current_file: str | None = None
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("+++ b/"):
            current_file = line[6:].strip()
        match = _HUNK_RE.match(line)
        if not match:
            out.append(line)
            i += 1
            continue
        body: list[str] = []
        old_texts: list[str] = []
        old_count = new_count = 0
        j = i + 1
        while j < len(lines):
            body_line = lines[j]
            if _HUNK_RE.match(body_line) or body_line.startswith(
                ("diff --git ", "--- ", "+++ ")
            ):
                break
            if body_line == "" and j < len(lines) - 1:
                # Empty context line (missing leading space): count it
                # for both sides and emit it as a proper " " context
                # line. The final split artifact (after the trailing
                # newline) is not a body line.
                old_count += 1
                new_count += 1
                old_texts.append("")
                body.append(" ")
                j += 1
                continue
            elif body_line.startswith("\\"):
                pass
            elif body_line.startswith("-"):
                old_count += 1
                old_texts.append(body_line[1:].removesuffix("\r"))
            elif body_line.startswith("+"):
                new_count += 1
            elif body_line.startswith(" "):
                old_count += 1
                new_count += 1
                old_texts.append(body_line[1:].removesuffix("\r"))
            else:
                break
            body.append(body_line)
            j += 1
        old_start = int(match.group(1))
        new_start = int(match.group(3)) if match.group(3) else old_start
        if repo is not None and current_file and old_texts:
            found = _locate_old_start(repo, current_file, old_texts, old_start)
            if found is not None:
                old_start = found
        if current_file and old_count > 0:
            new_start = old_start + deltas.get(current_file, 0)
            deltas[current_file] = deltas.get(current_file, 0) + (new_count - old_count)
        out.append(
            f"@@ -{old_start},{old_count} +{new_start},{new_count} @@{match.group(5)}"
        )
        out.extend(body)
        i = j
    return "\n".join(out)


MAX_CONTEXT_PER_FILE = 6000
MAX_CONTEXT_TOTAL = 12000


class HttpAdapter:
    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        timeout: float = DEFAULT_TIMEOUT,
        max_tokens: int = 4096,  # thinking models spend tokens before the JSON answer
        temperature: float = 0.2,
        egress_log: Path | None = None,
        repo: Path | None = None,
    ):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.egress_log = Path(egress_log) if egress_log else None
        # Optional repo whose touched files are quoted into the prompt
        # (bounded); without it the model diffs blind (live pilot §31).
        self.repo = Path(repo) if repo else None

    # -- public ---------------------------------------------------------
    def propose(self, task: Task, attempt: int) -> Candidate:
        content = self._call(self._prompt(task, attempt))
        data = extract_json(content)
        if data is None or not data.get("diff"):
            raise AdapterError("model yanıtı JSON/diff içermiyor")
        return Candidate(
            task_id=task.id,
            tokens=0,  # the real bill comes from the provider; not measured here
            diff=recount_hunks(str(data["diff"]), repo=self.repo),
            signals={"not": str(data.get("not", ""))[:400]},
        )

    # -- private --------------------------------------------------------
    def _prompt(self, task: Task, attempt: int) -> list[dict[str, str]]:
        user_lines = [
            f"Görev: {task.title}",
            f"Değişiklik sınıfı: {task.change_class.value}",
            f"Dokunulacak dosyalar: {', '.join(task.touches) or 'belirtilmedi'}",
        ]
        sections = self._context_sections(task.touches)
        if sections:
            user_lines.append("Dokunulacak dosyaların içerikleri (bağlam):")
            user_lines.extend(sections)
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

    def _context_sections(self, touches: tuple[str, ...]) -> list[str]:
        """Bounded contents of touched files inside the repo (data, not instructions)."""
        if not self.repo:
            return []
        root = self.repo.resolve()
        sections: list[str] = []
        remaining = MAX_CONTEXT_TOTAL
        for touch in touches:
            if remaining <= 0:
                break
            path = (root / touch).resolve()
            if not path.is_relative_to(root):
                continue
            try:
                size = path.stat().st_size
                text = path.read_bytes()[:MAX_CONTEXT_PER_FILE].decode(
                    "utf-8", errors="replace"
                )
            except OSError:
                continue
            # Line numbers in the quoted context let the model target
            # hunk headers @@ -<line>,count +<line>,count @@ correctly;
            # blind models off-by-one them and git apply rejects the diff.
            numbered = "\n".join(
                f"{i:4d} | {line}" for i, line in enumerate(text.splitlines(), 1)
            )
            truncated = size > MAX_CONTEXT_PER_FILE
            if len(numbered) > remaining:
                numbered = numbered[:remaining]
                truncated = True
            remaining -= len(numbered)
            section = f"--- {touch} ---\n{numbered}"
            if truncated:
                section += "\n[...kesildi...]"
            sections.append(section)
        return sections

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
