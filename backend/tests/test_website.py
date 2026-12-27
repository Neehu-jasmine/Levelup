"""New versions of the website must arrive when somebody opens the app, not after a reload."""

import pytest
from starlette.applications import Starlette
from starlette.testclient import TestClient

from levelup.website import Website


@pytest.fixture
def site(tmp_path):
    for name in ("index.html", "404.html", "_next/static/a1.js", "text/hindi.json", "art/sky.webp"):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x")
    app = Starlette()
    app.mount("/", Website(directory=tmp_path, html=True))
    return TestClient(app)


@pytest.mark.parametrize(
    ("path", "rule"),
    [
        ("/", "no-store"),
        ("/nowhere", "no-store"),
        ("/_next/static/a1.js", "public, max-age=31536000, immutable"),
        ("/text/hindi.json", "no-cache"),
        ("/art/sky.webp", None),
    ],
)
def test_how_long_browsers_keep_files(site, path, rule):
    assert site.get(path).headers.get("cache-control") == rule


def test_an_unchanged_word_list_is_not_sent_again(site):
    etag = site.get("/text/hindi.json").headers["etag"]
    again = site.get("/text/hindi.json", headers={"if-none-match": etag})
    assert again.status_code == 304
    assert again.headers["cache-control"] == "no-cache"
