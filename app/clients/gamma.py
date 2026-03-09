from __future__ import annotations

from datetime import datetime
from app.core.time import utc_now_naive
from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.core.config import get_settings
from app.core.errors import UpstreamBadPayloadError, UpstreamTimeoutError, UpstreamUnavailableError


class GammaClient:
    def __init__(self, base_url: str | None = None, timeout: float | None = None):
        settings = get_settings()
        self.base_url = base_url or settings.gamma_base_url
        self.timeout = timeout or settings.gamma_timeout_seconds
        self.retry_attempts = settings.gamma_retry_attempts

    @retry(
        stop=stop_after_attempt(get_settings().gamma_retry_attempts),
        wait=wait_exponential(multiplier=0.5, min=0.5, max=2),
        retry=retry_if_exception_type((httpx.ReadTimeout, httpx.ConnectTimeout, httpx.ConnectError)),
        reraise=True,
    )
    async def get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        try:
            async with httpx.AsyncClient(base_url=self.base_url, timeout=self.timeout) as client:
                response = await client.get(path, params=params)
                response.raise_for_status()
                return response.json()
        except (httpx.ReadTimeout, httpx.ConnectTimeout) as exc:
            raise UpstreamTimeoutError(f'gamma timeout on {path}') from exc
        except httpx.ConnectError as exc:
            raise UpstreamUnavailableError(f'gamma unavailable on {path}: connect error') from exc
        except httpx.HTTPStatusError as exc:
            raise UpstreamUnavailableError(f'gamma unavailable on {path}: {exc.response.status_code}') from exc
        except ValueError as exc:
            raise UpstreamBadPayloadError(f'gamma bad payload on {path}') from exc


    @staticmethod
    def _extract_reference_price(m: dict[str, Any]) -> float:
        candidates: list[float] = []
        for key in ('lastTradePrice', 'price', 'probability', 'yesPrice'):
            value = m.get(key)
            try:
                if value is not None:
                    candidates.append(float(value))
            except Exception:
                pass
        outcome_prices = m.get('outcomePrices') or m.get('outcome_prices')
        if isinstance(outcome_prices, list) and outcome_prices:
            try:
                candidates.append(float(outcome_prices[0]))
            except Exception:
                pass
        elif isinstance(outcome_prices, str) and outcome_prices:
            try:
                parts = [float(p.strip()) for p in outcome_prices.split(',') if p.strip()]
                if parts:
                    candidates.append(parts[0])
            except Exception:
                pass
        for value in candidates:
            if 0.0 <= value <= 1.0:
                return value
        return 0.5

    async def list_events(self, limit: int = 100, active: bool = True, closed: bool = False) -> list[dict[str, Any]]:
        data = await self.get('/events', params={'limit': limit, 'active': str(active).lower(), 'closed': str(closed).lower()})
        if not isinstance(data, list):
            raise UpstreamBadPayloadError('events payload is not a list')
        return data

    @staticmethod
    def normalize_markets(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
        now = utc_now_naive()
        normalized: list[dict[str, Any]] = []
        for event in events:
            event_id = str(event.get('id') or event.get('slug') or '')
            markets = event.get('markets') or []
            for m in markets:
                if not isinstance(m, dict):
                    continue
                end_date = None
                raw_end = m.get('endDate') or m.get('end_date')
                if raw_end:
                    try:
                        end_date = datetime.fromisoformat(str(raw_end).replace('Z', '+00:00')).replace(tzinfo=None)
                    except Exception:
                        end_date = None
                active = bool(m.get('active', True))
                closed = bool(m.get('closed', False))
                resolved = bool(m.get('resolved', False))
                accepting_orders = bool(m.get('acceptingOrders', active))
                yes_asset_id = None
                no_asset_id = None
                clob_ids = m.get('clobTokenIds')
                if isinstance(clob_ids, list) and clob_ids:
                    yes_asset_id = str(clob_ids[0]) if len(clob_ids) > 0 else None
                    no_asset_id = str(clob_ids[1]) if len(clob_ids) > 1 else None
                elif isinstance(clob_ids, str) and clob_ids:
                    parts = [p.strip() for p in clob_ids.split(',') if p.strip()]
                    yes_asset_id = parts[0] if len(parts) > 0 else None
                    no_asset_id = parts[1] if len(parts) > 1 else None
                asset_id = yes_asset_id or no_asset_id or (str(m.get('asset_id')) if m.get('asset_id') else None)
                live = (
                    not closed
                    and not resolved
                    and (end_date is None or end_date > now)
                    and (accepting_orders or active)
                    and asset_id is not None
                )
                if not live:
                    continue
                normalized.append({
                    'market_id': str(m.get('id') or m.get('conditionId') or m.get('slug') or ''),
                    'event_id': event_id or None,
                    'slug': m.get('slug'),
                    'question': str(m.get('question') or m.get('title') or 'Untitled market'),
                    'category': event.get('category') or m.get('category'),
                    'asset_id': asset_id,
                    'yes_asset_id': yes_asset_id,
                    'no_asset_id': no_asset_id,
                    'active': active,
                    'closed': closed,
                    'resolved': resolved,
                    'accepting_orders': accepting_orders,
                    'end_date': end_date,
                    'volume_24h': float(m.get('volume24hr') or m.get('volume24h') or 0.0),
                    'reference_price': GammaClient._extract_reference_price(m),
                })
        return normalized
