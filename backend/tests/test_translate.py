PATH = "/api/v1/companion/translate"
LINE = "Tomorrow has resigned. Shoes on!"


def test_a_friend_gets_the_line_in_their_language(player, sarvam):
    answer = player.post(PATH, json={"text": LINE, "to": "telugu"})
    assert answer.status_code == 200
    assert answer.json()["line"] == f"{LINE} en-IN to te-IN"
    assert answer.json()["step"]["model"] == "sarvam-translate:v1"


def test_an_unsafe_translation_is_not_shown(player, sarvam):
    sarvam.reply_scores = [{"body": 0.9}]
    answer = player.post(PATH, json={"text": LINE, "to": "hindi"})
    assert answer.status_code == 422
    assert LINE not in answer.text


def test_an_unchecked_translation_is_not_shown(player, sarvam):
    sarvam.broken = {"judge"}
    assert player.post(PATH, json={"text": LINE, "to": "hindi"}).status_code == 502


def test_the_language_it_was_said_in_is_refused(player):
    assert player.post(PATH, json={"text": LINE, "to": "english"}).status_code == 422


def test_translating_needs_a_character_and_spends_a_turn(client, player):
    left = [player.post(PATH, json={"text": LINE, "to": "hindi"}).status_code for _ in range(41)]
    assert left[39:] == [200, 429]
    client.cookies.clear()
    assert client.post(PATH, json={"text": LINE, "to": "hindi"}).status_code == 401
