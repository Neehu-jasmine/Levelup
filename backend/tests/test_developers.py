"""The developers' portraits: everybody sees them on the main page, only the maker changes them."""

import pytest

from levelup import developers
from levelup.db import get_pool
from levelup.settings import get_settings

KEY = "a-long-key-made-by-render"
JPEG = b"\xff\xd8\xff" + b"face" * 20
PHOTO = "/api/v1/developers/neeha/photo"


@pytest.fixture(autouse=True)
def clean(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "feedback_key", KEY)
    with get_pool().connection() as connection:
        connection.execute("truncate developer_photos")


def hang(client, picture=JPEG, key=KEY, path=PHOTO):
    headers = {"Authorization": f"Bearer {key}"}
    return client.put(path, files={"picture": ("p.jpg", picture, "image/jpeg")}, headers=headers)


def test_without_a_photo_there_is_only_a_name(client):
    assert client.get("/api/v1/developers").json() == []
    assert client.get(PHOTO).status_code == 404


def test_the_maker_hangs_a_photo_and_everybody_sees_it(client):
    assert hang(client).status_code == 204
    (one,) = client.get("/api/v1/developers").json()
    assert one["developer"] == "neeha"
    photo = client.get(PHOTO)
    assert photo.content == JPEG
    assert photo.headers["cache-control"] == "private, no-store"


def test_a_new_photo_has_a_new_version(client):
    hang(client)
    (old,) = client.get("/api/v1/developers").json()
    hang(client, JPEG + b"new")
    (new,) = client.get("/api/v1/developers").json()
    assert new["version"] > old["version"]
    assert client.get(PHOTO).content == JPEG + b"new"


@pytest.mark.parametrize("site", ["none", "cross-site", "same-site"])
def test_the_photo_does_not_open_outside_the_main_page(client, site):
    hang(client)
    assert client.get(PHOTO, headers={"sec-fetch-site": site}).status_code == 404
    assert client.get(PHOTO, headers={"sec-fetch-site": "same-origin"}).status_code == 200


def test_only_the_maker_changes_photos(client):
    assert hang(client, key="wrong").status_code == 403
    hang(client)
    assert client.delete(PHOTO).status_code == 403
    assert client.get(PHOTO).status_code == 200
    client.delete(PHOTO, headers={"Authorization": f"Bearer {KEY}"})
    assert client.get("/api/v1/developers").json() == []


def test_only_small_jpegs_of_the_developers_are_taken(client):
    assert hang(client, b"GIF89a").status_code == 415
    assert hang(client, JPEG + b"x" * developers.MAX_PICTURE_BYTES).status_code == 413
    assert hang(client, path="/api/v1/developers/stranger/photo").status_code == 422
