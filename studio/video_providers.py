"""Provider-neutral video generation adapters.

Manual adapters always preserve provenance without automating external services.
Optional API adapters are key-gated and use only documented provider endpoints.
"""
from __future__ import annotations

import base64
import json
import mimetypes
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import quote, urlsplit

RUNWAY_VERSION = "2024-11-06"
RUNWAY_DEFAULT_BASE_URL = "https://api.dev.runwayml.com"


def _clean_settings(value):
    secret_markers = ("key", "secret", "token", "password", "authorization", "credential")
    if isinstance(value, dict):
        return {
            str(k): _clean_settings(v)
            for k, v in value.items()
            if not any(marker in str(k).lower() for marker in secret_markers)
        }
    if isinstance(value, list): return [_clean_settings(v) for v in value]
    return value


class ManualVideoProvider:
    """Record a manual video generation step with full provenance."""

    def __init__(self, name: str = "manual"):
        self.name = name

    def generate_clip(self, prompt: str, output: Path, settings: dict | None = None, *, cancel=None, on_operation=None, max_bytes=None) -> dict:
        output = Path(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        manifest = {
            "provider": self.name,
            "mode": "manual",
            "prompt": prompt,
            "settings": _clean_settings(settings or {}),
            "created_at": time.time(),
            "output": str(output),
            "note": "Manual step: a human must generate the clip externally and place it at the output path.",
        }
        manifest_path = output.with_suffix(".provider.json")
        manifest_path.write_text(json.dumps(manifest, indent=2))
        return manifest


class FlowProvider(ManualVideoProvider):
    """Google Flow manual adapter. No official Flow API is claimed."""

    def __init__(self):
        super().__init__("google-flow")


class RunwayProvider(ManualVideoProvider):
    """Legacy Runway manual adapter. API mode is opt-in through `runway-api`."""

    def __init__(self):
        super().__init__("runway")


def _atomic_download(url: str, output: Path, headers: dict | None = None, timeout: int = 300, max_bytes=None, cancel=None) -> None:
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_name(output.name + ".tmp")
    request = urllib.request.Request(url, headers=headers or {}, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            total = 0
            with temporary.open("wb") as stream:
                while True:
                    if cancel is not None and cancel.is_set(): raise RuntimeError("Download canceled")
                    chunk = response.read(65536)
                    if not chunk: break
                    total += len(chunk)
                    if max_bytes is not None and total > max_bytes: raise ValueError("Download limit exceeded")
                    stream.write(chunk)
            if not total: raise ValueError("Provider returned an empty video")
        temporary.replace(output)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise


class RunwayAPIProvider(ManualVideoProvider):
    """Optional Runway Dev API adapter for documented async video generation.

    Supports `image_to_video` when `settings["image"]` (or `promptImage` /
    `prompt_image`) is supplied, otherwise `text_to_video`. Inputs and outputs
    are stored locally; generated provider output URLs are ephemeral.
    """

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        base_url: str | None = None,
        ratio: str = "720:1280",
        duration: int = 5,
        timeout: int = 600,
        poll_interval: float = 3.0,
        request_timeout: int = 60,
    ):
        super().__init__("runway")
        self.api_key = api_key if api_key is not None else os.getenv("RUNWAYML_API_SECRET") or os.getenv("RUNWAY_API_KEY") or ""
        self.model = model or os.getenv("RUNWAY_MODEL") or ""
        self.base_url = (base_url or os.getenv("RUNWAYML_BASE_URL") or os.getenv("RUNWAY_BASE_URL") or RUNWAY_DEFAULT_BASE_URL).rstrip("/")
        self.ratio = ratio
        self.duration = duration
        self.timeout = timeout
        self.poll_interval = poll_interval
        self.request_timeout = request_timeout

    def _request(self, method: str, path: str, payload: dict | None = None) -> dict:
        url = path if path.startswith(("http://", "https://")) else self.base_url + path
        headers = {
            "Accept": "application/json",
            "Authorization": "Bearer " + self.api_key,
            "X-Runway-Version": RUNWAY_VERSION,
        }
        data = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=self.request_timeout) as response:
                result = json.load(response)
        except urllib.error.HTTPError as exc:
            raise RuntimeError(f"Runway API returned HTTP {exc.code}") from None
        except (urllib.error.URLError, TimeoutError, ValueError):
            raise RuntimeError("Runway API request failed or returned invalid JSON") from None
        if not isinstance(result, dict):
            raise RuntimeError("Runway API returned an invalid response")
        return result

    def _download(self, url: str, output: Path, max_bytes=None, cancel=None) -> None:
        try:
            _atomic_download(url, output, timeout=self.request_timeout, max_bytes=max_bytes, cancel=cancel)
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError, OSError):
            raise RuntimeError("Runway output download failed") from None

    @staticmethod
    def _prompt_image(value: str) -> str:
        text = str(value)
        if text.startswith(("https://", "http://", "data:", "runway://")):
            return text
        path = Path(text).expanduser()
        if not path.is_file():
            raise ValueError("image must be an HTTPS URL, Runway upload URI, data URI, or readable local file")
        if path.stat().st_size > 5 * 1024 * 1024:
            raise ValueError("local image input exceeds Runway's documented 5MB limit")
        mime = mimetypes.guess_type(path.name)[0] or "image/png"
        encoded = base64.b64encode(path.read_bytes()).decode("ascii")
        return f"data:{mime};base64,{encoded}"

    def generate_managed(self, prompt, output, settings, *, cancel, on_operation, max_bytes):
        return self.generate_clip(prompt, output, settings, cancel=cancel,
                                  on_operation=on_operation, max_bytes=max_bytes)

    def generate_clip(self, prompt: str, output: Path, settings: dict | None = None, *, cancel=None, on_operation=None, max_bytes=None) -> dict:
        if not self.api_key:
            raise ValueError("Runway API mode requires RUNWAYML_API_SECRET or RUNWAY_API_KEY")
        if not prompt.strip():
            raise ValueError("prompt required")
        settings = settings or {}
        output = Path(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        image = settings.get("image") or settings.get("promptImage") or settings.get("prompt_image")
        ratio = str(settings.get("ratio") or self.ratio)
        duration_value = settings.get("duration", settings.get("duration_seconds", self.duration))
        model = str(settings.get("model") or self.model or ("gen4_turbo" if image else "gemini_omni_flash"))
        common = {"model": model, "promptText": prompt, "ratio": ratio, "duration": duration_value}
        if image:
            payload = dict(common)
            payload["promptImage"] = self._prompt_image(str(image))
            endpoint = "/v1/image_to_video"
            provider_settings = _clean_settings({
                k: v for k, v in settings.items()
                if k not in {"image", "promptImage", "prompt_image"}
            })
        else:
            payload = dict(common)
            endpoint = "/v1/text_to_video"
            provider_settings = _clean_settings(dict(settings))
        if cancel is not None and cancel.is_set(): raise RuntimeError("Canceled before provider submission")
        created = self._request("POST", endpoint, payload)
        task_id = created.get("id") or created.get("taskId")
        if not task_id or not isinstance(task_id, str):
            raise RuntimeError("Runway API did not return a task id")
        if on_operation is not None: on_operation(task_id)
        deadline = time.monotonic() + self.timeout
        status = str(created.get("status") or "PENDING").upper()
        result: dict = created
        while True:
            if cancel is not None and cancel.is_set():
                raise RuntimeError("Local polling canceled; remote task requires reconciliation")
            if status == "SUCCEEDED":
                break
            if status in {"FAILED", "CANCELLED"}:
                raise RuntimeError(f"Runway task {status.lower()}")
            if status not in {"PENDING", "RUNNING", "THROTTLED"}:
                raise RuntimeError("Runway API returned an unknown task status")
            if time.monotonic() >= deadline:
                raise TimeoutError("Runway task timed out")
            if self.poll_interval:
                time.sleep(min(self.poll_interval, max(0, deadline - time.monotonic())))
            result = self._request("GET", "/v1/tasks/" + quote(task_id, safe=""))
            status = str(result.get("status", "")).upper()
        outputs = result.get("output") or []
        if not outputs or not isinstance(outputs, list) or not isinstance(outputs[0], str):
            raise RuntimeError("Runway task succeeded without an output URL")
        source_url = outputs[0]
        if max_bytes is None and cancel is None:
            self._download(source_url, output)
        else:
            self._download(source_url, output, max_bytes=max_bytes, cancel=cancel)
        manifest = {
            "provider": self.name,
            "mode": "api",
            "model": model,
            "prompt": prompt,
            "settings": provider_settings,
            "request_settings": {k: v for k, v in payload.items() if k not in {"promptImage", "promptText"}},
            "created_at": time.time(),
            "output": str(output),
            "task_id": task_id,
            "source_url": source_url,
            "status": status,
            "cost": result.get("cost"),
            "estimated_cost": result.get("estimatedCost") or result.get("estimated_cost"),
            "rights": "Provider account terms, output rights, disclosure, consent and source rights must be reviewed.",
        }
        output.with_suffix(".provider.json").write_text(json.dumps(manifest, indent=2) + "\n")
        return manifest


class GoogleVeoProvider(ManualVideoProvider):
    """Optional Google Gemini API Veo adapter using `predictLongRunning`.

    Model availability is provider-specific. `GOOGLE_VEO_MODEL` can select a
    currently supported model without changing Reeler. Google Flow is separate
    and remains manual-only.
    """

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        base_url: str | None = None,
        aspect_ratio: str = "9:16",
        duration_seconds: str = "8",
        resolution: str = "720p",
        timeout: int = 600,
        poll_interval: float = 10.0,
        request_timeout: int = 60,
    ):
        super().__init__("google-veo")
        self.api_key = api_key if api_key is not None else os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY") or ""
        self.model = model or os.getenv("GOOGLE_VEO_MODEL") or "veo-3.1-generate-preview"
        self.base_url = (base_url or os.getenv("GOOGLE_VEO_BASE_URL") or os.getenv("GOOGLE_GENAI_BASE_URL") or "https://generativelanguage.googleapis.com/v1beta").rstrip("/")
        self.aspect_ratio = aspect_ratio
        self.duration_seconds = duration_seconds
        self.resolution = resolution
        self.timeout = timeout
        self.poll_interval = poll_interval
        self.request_timeout = request_timeout

    def _request(self, method: str, url: str, payload: dict | None = None) -> dict:
        headers = {"Accept": "application/json", "x-goog-api-key": self.api_key}
        data = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=self.request_timeout) as response:
                result = json.load(response)
        except urllib.error.HTTPError as exc:
            raise RuntimeError(f"Google Veo API returned HTTP {exc.code}") from None
        except (urllib.error.URLError, TimeoutError, ValueError):
            raise RuntimeError("Google Veo API request failed or returned invalid JSON") from None
        if not isinstance(result, dict):
            raise RuntimeError("Google Veo API returned an invalid response")
        return result

    def _download(self, url: str, output: Path, max_bytes=None, cancel=None) -> None:
        headers = {}
        host = urlsplit(url).netloc.lower()
        if urlsplit(url).scheme == "https" and (host == "googleapis.com" or host.endswith(".googleapis.com")):
            headers["x-goog-api-key"] = self.api_key
        try:
            _atomic_download(url, output, headers=headers, timeout=self.request_timeout, max_bytes=max_bytes, cancel=cancel)
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError, OSError):
            raise RuntimeError("Google Veo output download failed") from None

    @staticmethod
    def _operation_video_uri(operation: dict) -> str | None:
        response = operation.get("response") or {}
        generate_response = response.get("generateVideoResponse") or {}
        samples = generate_response.get("generatedSamples") or response.get("generatedVideos") or response.get("generatedSamples") or []
        if not samples or not isinstance(samples, list) or not isinstance(samples[0], dict):
            return None
        first = samples[0]
        video = first.get("video") or {}
        if not isinstance(video, dict):
            video = {}
        return video.get("uri") or video.get("url") or first.get("uri") or first.get("url")

    def generate_managed(self, prompt, output, settings, *, cancel, on_operation, max_bytes):
        return self.generate_clip(prompt, output, settings, cancel=cancel,
                                  on_operation=on_operation, max_bytes=max_bytes)

    def generate_clip(self, prompt: str, output: Path, settings: dict | None = None, *, cancel=None, on_operation=None, max_bytes=None) -> dict:
        if not self.api_key:
            raise ValueError("Google Veo API mode requires GOOGLE_API_KEY or GEMINI_API_KEY")
        if not prompt.strip():
            raise ValueError("prompt required")
        settings = settings or {}
        output = Path(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        model = str(settings.get("model") or self.model)
        parameters = {
            "aspectRatio": settings.get("aspectRatio") or settings.get("aspect_ratio") or self.aspect_ratio,
            "durationSeconds": str(settings.get("durationSeconds") or settings.get("duration") or self.duration_seconds),
            "resolution": settings.get("resolution") or self.resolution,
        }
        if "personGeneration" in settings:
            parameters["personGeneration"] = settings["personGeneration"]
        payload = {"instances": [{"prompt": prompt}], "parameters": parameters}
        operation_url = self.base_url + "/models/" + quote(model, safe="") + ":predictLongRunning"
        if cancel is not None and cancel.is_set(): raise RuntimeError("Canceled before provider submission")
        created = self._request("POST", operation_url, payload)
        operation_name = created.get("name") or created.get("id")
        if not operation_name or not isinstance(operation_name, str):
            raise RuntimeError("Google Veo API did not return an operation name")
        if on_operation is not None: on_operation(operation_name)
        operation_name = operation_name.lstrip("/")
        poll_url = self.base_url + "/" + operation_name
        deadline = time.monotonic() + self.timeout
        operation = created
        while not operation.get("done"):
            if cancel is not None and cancel.is_set():
                raise RuntimeError("Local polling canceled; remote operation requires reconciliation")
            if operation.get("error"):
                raise RuntimeError("Google Veo operation failed")
            if time.monotonic() >= deadline:
                raise TimeoutError("Google Veo operation timed out")
            if self.poll_interval:
                time.sleep(min(self.poll_interval, max(0, deadline - time.monotonic())))
            operation = self._request("GET", poll_url)
        if operation.get("error"):
            raise RuntimeError("Google Veo operation failed")
        source_url = self._operation_video_uri(operation)
        if not source_url or not isinstance(source_url, str):
            raise RuntimeError("Google Veo operation completed without a video output")
        if max_bytes is None and cancel is None:
            self._download(source_url, output)
        else:
            self._download(source_url, output, max_bytes=max_bytes, cancel=cancel)
        manifest = {
            "provider": self.name,
            "mode": "api",
            "model": model,
            "prompt": prompt,
            "settings": parameters,
            "created_at": time.time(),
            "output": str(output),
            "task_id": operation_name,
            "source_url": source_url,
            "status": "done",
            "rights": "Provider account terms, output rights, disclosure, consent and source rights must be reviewed.",
            "model_availability": "Verify that the selected model is available in the configured Google project/runtime.",
        }
        output.with_suffix(".provider.json").write_text(json.dumps(manifest, indent=2) + "\n")
        return manifest


def create_video_provider(kind: str):
    kind = kind.replace("_", "-").lower()
    if kind in ("manual", "none"):
        return ManualVideoProvider()
    if kind in ("flow", "google-flow"):
        return FlowProvider()
    if kind == "runway":
        if os.getenv("RUNWAYML_API_SECRET") or os.getenv("RUNWAY_API_KEY"):
            return RunwayAPIProvider()
        return RunwayProvider()
    if kind in ("runway-api", "runwayml", "runway-ml"):
        return RunwayAPIProvider()
    if kind in ("google-veo", "veo", "google-veo-api"):
        return GoogleVeoProvider()
    raise ValueError("Unsupported video provider: " + kind)
