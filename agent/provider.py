"""
智赋香江｜可替换模型供应商适配器 (Provider Adapter)

对应规范：docs/03_TECH_SPEC_DRAFT.md 第 6 节（模型 API）
- 统一读取 .env / 环境变量：MODEL_PROVIDER、MODEL_API_KEY、MODEL_BASE_URL、MODEL_NAME
- 默认 MODEL_PROVIDER=mock，零密钥即可运行与演示。
- 预留 OpenAI 兼容协议 HTTP 调用（纯标准库 urllib），待团队完成 API smoke test 后即可切换真实模型。
- 所有外部请求均带硬超时，失败返回结构化错误，绝不让前端无限等待。
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass(frozen=True)
class ModelConfig:
    """模型配置对象（只从本地环境变量或 .env 读取，绝不硬编码密钥）。"""

    provider: str = "mock"
    api_key: str = ""
    base_url: str = ""
    model_name: str = ""
    timeout_seconds: float = 15.0


@dataclass
class ProviderResponse:
    """模型调用的统一结构化返回。"""

    ok: bool
    content: Optional[str] = None
    error_code: Optional[str] = None


def _parse_dotenv(dotenv_path: Path) -> Dict[str, str]:
    """轻量读取本地 .env 文件（不依赖 python-dotenv）。"""
    env_map: Dict[str, str] = {}
    if not dotenv_path.is_file():
        return env_map
    try:
        for raw_line in dotenv_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key:
                env_map[key] = val
    except OSError:
        return {}
    return env_map


def load_model_config(project_root: Optional[Path] = None) -> ModelConfig:
    """
    加载模型配置：优先读取进程环境变量，其次读取项目根目录 .env，默认回退到 mock。
    """
    root = project_root or Path(__file__).resolve().parent.parent
    dotenv_vals = _parse_dotenv(root / ".env")

    def _get(name: str, default: str = "") -> str:
        return os.environ.get(name, dotenv_vals.get(name, default)).strip()

    provider = (_get("MODEL_PROVIDER", "mock") or "mock").lower()
    timeout_raw = _get("MODEL_TIMEOUT_SECONDS", "15")
    try:
        timeout_seconds = max(1.0, float(timeout_raw))
    except ValueError:
        timeout_seconds = 15.0

    return ModelConfig(
        provider=provider,
        api_key=_get("MODEL_API_KEY", ""),
        base_url=_get("MODEL_BASE_URL", ""),
        model_name=_get("MODEL_NAME", ""),
        timeout_seconds=timeout_seconds,
    )


class ModelProviderAdapter:
    """
    可替换模型客户端：
    - provider == "mock" 时不发任何网络请求；
    - 其他供应商走 OpenAI 兼容 `/chat/completions` 接口（支持阿里云百炼、DeepSeek、OpenAI 等）。
    """

    def __init__(self, config: Optional[ModelConfig] = None) -> None:
        self.config = config or load_model_config()

    @property
    def is_mock(self) -> bool:
        return self.config.provider == "mock"

    def chat_json(self, messages: List[Dict[str, str]]) -> ProviderResponse:
        """
        向外部模型请求 JSON 格式分析结果，强制超时与结构化错误捕获。
        """
        if self.is_mock:
            return ProviderResponse(ok=False, error_code="MOCK_MODE_NO_REMOTE_CALL")

        if not self.config.api_key or not self.config.base_url or not self.config.model_name:
            return ProviderResponse(ok=False, error_code="MODEL_CONFIG_INCOMPLETE")

        endpoint = self.config.base_url.rstrip("/") + "/chat/completions"
        payload = {
            "model": self.config.model_name,
            "messages": messages,
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
        }
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            endpoint,
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.config.api_key}",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=self.config.timeout_seconds) as resp:
                raw_resp = resp.read().decode("utf-8")
            parsed = json.loads(raw_resp)
            content = parsed["choices"][0]["message"]["content"]
            return ProviderResponse(ok=True, content=content, error_code=None)
        except TimeoutError:
            return ProviderResponse(ok=False, error_code="MODEL_TIMEOUT")
        except urllib.error.HTTPError as exc:
            return ProviderResponse(ok=False, error_code=f"MODEL_HTTP_{exc.code}")
        except urllib.error.URLError:
            return ProviderResponse(ok=False, error_code="MODEL_NETWORK_ERROR")
        except (KeyError, IndexError, TypeError, json.JSONDecodeError):
            return ProviderResponse(ok=False, error_code="MODEL_RESPONSE_PARSE_ERROR")
        except Exception:
            return ProviderResponse(ok=False, error_code="MODEL_UNKNOWN_ERROR")
