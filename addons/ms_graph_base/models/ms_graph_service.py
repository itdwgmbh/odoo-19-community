import contextlib
import logging
import time

import requests
from odoo import models

_logger = logging.getLogger(__name__)

GRAPH_BASE = "https://graph.microsoft.com/v1.0"
GRAPH_SCOPE = "https://graph.microsoft.com/.default"

# 429 and 503 mean Graph did not process the request, so even a POST such as
# sendMail is safe to repeat. Retry-After is honoured up to _RETRY_MAX_DELAY.
_RETRY_STATUSES = (429, 503)
_RETRY_DELAYS = (1, 2)
_RETRY_MAX_DELAY = 5


class GraphError(str):
    """Error message of a failed request; `status` is the HTTP status, or None
    when no response arrived (network error, token failure)."""

    def __new__(cls, message, status=None):
        obj = super().__new__(cls, message)
        obj.status = status
        return obj


def _retry_delay(resp, default):
    try:
        return min(float(resp.headers.get("Retry-After", default)), _RETRY_MAX_DELAY)
    except (TypeError, ValueError):
        return default


class MsGraphService(models.AbstractModel):
    _name = "ms.graph.service"
    _description = "Microsoft Graph low-level client"

    def _graph_request(self, method, path, json_data=None, raw=False):
        """Low-level Graph request. Returns (success, response_or_error_message).

        - Authenticates through `ms.entra.auth`, which owns the credential and
          the per-worker token cache.
        - `path` is appended to GRAPH_BASE; pass a full URL only when paging
          via @odata.nextLink (caller's job to strip GRAPH_BASE if reusing).
        - On 204, returns (True, {}) — or (True, b"") when raw=True.
        - When `raw=True`, returns (True, response_bytes) on success instead
          of decoding JSON — used by callers that need RFC822 / binary
          payloads (e.g. /messages/{id}/$value).
        - 429 and 503 are retried up to len(_RETRY_DELAYS) times.
        - On failure, returns (False, GraphError): a str holding the server's
          error.message when parseable, else the exception string, with the
          HTTP status in `.status` (None without a response).
        """
        ok, headers = self.env["ms.entra.auth"]._auth_headers(GRAPH_SCOPE)
        if not ok:
            return False, GraphError(headers)

        url = path if path.startswith("http") else f"{GRAPH_BASE}{path}"
        headers["Content-Type"] = "application/json"
        try:
            for default_delay in (*_RETRY_DELAYS, None):
                resp = requests.request(
                    method, url, headers=headers, json=json_data, timeout=30
                )
                if resp.status_code not in _RETRY_STATUSES or default_delay is None:
                    break
                delay = _retry_delay(resp, default_delay)
                _logger.info(
                    "ms_graph_request_retry",
                    extra={
                        "event": "ms_graph_request_retry",
                        "method": method,
                        "path": path,
                        "status": resp.status_code,
                        "delay": delay,
                    },
                )
                time.sleep(delay)
            resp.raise_for_status()
            if resp.status_code == 204 or not resp.content:
                return True, (b"" if raw else {})
            if raw:
                return True, resp.content
            return True, resp.json()
        except requests.HTTPError as e:
            msg = str(e)
            with contextlib.suppress(Exception):
                msg = e.response.json().get("error", {}).get("message", msg)
            status = getattr(e.response, "status_code", None)
            _logger.warning(
                "ms_graph_request_failed",
                extra={
                    "event": "ms_graph_request_failed",
                    "method": method,
                    "path": path,
                    "status": status,
                    "error": msg,
                },
            )
            return False, GraphError(msg, status)
        except Exception as e:
            _logger.warning(
                "ms_graph_request_failed",
                extra={
                    "event": "ms_graph_request_failed",
                    "method": method,
                    "path": path,
                    "error": str(e),
                },
            )
            return False, GraphError(str(e))
