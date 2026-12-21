"""Read-only balance display, independent of generation and its billing guard."""
import asyncio

import requests

from .nai_api import SUBSCRIPTION_URL, get_nai_token


def parse_balance(state):
    def count(group, key):
        data = state.get(group)
        value = data.get(key) if isinstance(data, dict) else None
        return value if type(value) is int and value >= 0 else None

    if not isinstance(state, dict):
        raise ValueError("Unexpected subscription response")
    usage = state.get("usage")
    percent = count("usage", "percent")
    if not isinstance(usage, dict) or usage.get("isNegative") is not False:
        percent = None
    balance = {
        "base": percent,
        "boost": count("usage", "purchasedPercent"),
        "included": count("trainingStepsLeft", "fixedTrainingStepsLeft"),
        "purchased": count("trainingStepsLeft", "purchasedTrainingSteps"),
    }
    if all(value is None for value in balance.values()):
        raise ValueError("Missing balance")
    return balance


def fetch_balance():
    # Use a separate connection so a UI refresh never touches the generation session.
    with requests.get(SUBSCRIPTION_URL, headers={"Authorization": f"Bearer {get_nai_token()}"},
                      timeout=(5, 10), allow_redirects=False) as response:
        if response.status_code != 200:
            raise ValueError("Balance unavailable")
        return parse_balance(response.json())


def register_balance():
    try:
        from aiohttp import web
        from server import PromptServer
    except ImportError:
        return
    if not getattr(PromptServer, "instance", None):
        return

    @PromptServer.instance.routes.get("/rs_nai/balance")
    async def balance(request):
        headers = {"Cache-Control": "no-store"}
        try:
            data = await asyncio.to_thread(fetch_balance)
        except (ValueError, RuntimeError, requests.RequestException):
            return web.json_response({"error": "BALANCE_UNAVAILABLE"}, status=502, headers=headers)
        return web.json_response(data, headers=headers)
