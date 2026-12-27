"""The built website, with how long a browser may keep each file.

Without these headers a browser guesses. It then opens yesterday's page from its own memory, and new
things appear only after a reload.
"""

from starlette.responses import Response
from starlette.staticfiles import StaticFiles
from starlette.types import Scope

ONE_YEAR = 60 * 60 * 24 * 365


def keep(path: str, content_type: str) -> str | None:
    if content_type.startswith("text/html"):
        return "no-store"  # Phones reopen old tabs without asking the server about "no-cache".
    if path.startswith("_next/static/"):
        return f"public, max-age={ONE_YEAR}, immutable"  # A changed file gets a new name.
    if path.startswith("text/"):
        return "no-cache"
    return None


class Website(StaticFiles):
    async def get_response(self, path: str, scope: Scope) -> Response:
        response = await super().get_response(path, scope)
        rule = keep(path, response.headers.get("content-type", ""))
        if rule:
            response.headers["Cache-Control"] = rule
        return response
