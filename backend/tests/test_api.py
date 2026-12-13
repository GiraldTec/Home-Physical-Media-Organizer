"""End-to-end tests through the HTTP API."""

from __future__ import annotations

from conftest import make_item


def test_empty_library_and_config(client):
    response = client.get("/api/items")
    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0}

    config = client.get("/api/config").json()
    assert config["default_locale"] == "es"
    assert config["tag_max_length"] == 25


def test_seeded_formats_and_tags(client):
    formats = [row["name"] for row in client.get("/api/formats").json()]
    tags = [row["name"] for row in client.get("/api/tags?limit=1000").json()]
    assert "libro" in formats
    assert "videojuego" in formats
    assert "aprendizaje" in tags
    assert "introspección" in tags


def test_create_minimal_item(client):
    response = client.post("/api/items", json=make_item())
    assert response.status_code == 201, response.text
    item = response.json()
    assert item["name"] == "El Quijote"
    assert item["format"]["name"] == "libro"
    assert item["completion"] == "no"
    assert item["tags"] == []
    assert item["worth_revisiting"] is None
    assert item["created_at"]


def test_required_fields_are_validated(client):
    response = client.post("/api/items", json={"format": "libro", "completion": "no"})
    assert response.status_code == 422
    assert response.json()["error"]["fields"]["name"] == "required"

    response = client.post("/api/items", json={"name": "X", "format": "", "completion": "no"})
    assert response.status_code == 422


def test_tags_are_created_shared_and_deduplicated(client):
    first = client.post(
        "/api/items",
        json=make_item(name="Uno", author="A", tags=["regalo de una amiga", "poesía", "POESÍA"]),
    )
    assert first.status_code == 201
    tags = [tag["name"] for tag in first.json()["tags"]]
    assert tags == ["poesía", "regalo de una amiga"]

    second = client.post(
        "/api/items",
        json=make_item(name="Dos", author="B", tags=["regalo de una amiga"]),
    )
    assert second.status_code == 201
    all_tags = client.get("/api/tags?limit=1000").json()
    names = [tag["name"] for tag in all_tags]
    assert names.count("regalo de una amiga") == 1


def test_tag_word_search_finds_verbose_tags(client):
    client.post(
        "/api/items",
        json=make_item(name="Libro", tags=["regalo de una amiga", "releer de vez en cuando"]),
    )
    by_last_word = client.get("/api/tags", params={"q": "amiga"}).json()
    assert [tag["name"] for tag in by_last_word] == ["regalo de una amiga"]

    by_first_word = client.get("/api/tags", params={"q": "regalo"}).json()
    assert [tag["name"] for tag in by_first_word] == ["regalo de una amiga"]

    by_middle_word = client.get("/api/tags", params={"q": "vez"}).json()
    assert [tag["name"] for tag in by_middle_word] == ["releer de vez en cuando"]


def test_tag_length_limit_is_enforced(client):
    response = client.post(
        "/api/items",
        json=make_item(name="Largo", tags=["x" * 26]),
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "tag_too_long"
    assert response.json()["error"]["params"]["max"] == 25

    ok = client.post("/api/items", json=make_item(name="Justo", tags=["x" * 25]))
    assert ok.status_code == 201


def test_duplicate_warning_and_force(client):
    assert client.post("/api/items", json=make_item()).status_code == 201

    duplicate = client.post("/api/items", json=make_item())
    assert duplicate.status_code == 409
    body = duplicate.json()["error"]
    assert body["code"] == "possible_duplicate"
    assert len(body["candidates"]) == 1
    assert body["candidates"][0]["name"] == "El Quijote"

    forced = client.post("/api/items", json=make_item(force=True))
    assert forced.status_code == 201

    total = client.get("/api/items").json()["total"]
    assert total == 2


def test_duplicate_detection_is_case_and_accent_insensitive(client):
    client.post("/api/items", json=make_item(name="Poesía", author="Ana"))
    response = client.post("/api/items", json=make_item(name="poesia", author="ana"))
    assert response.status_code == 409


def test_duplicate_detection_by_isbn(client):
    first = client.post(
        "/api/items",
        json=make_item(name="Uno", isbn="0-306-40615-2"),
    )
    assert first.status_code == 201
    assert first.json()["isbn"] == "9780306406157"

    second = client.post(
        "/api/items",
        json=make_item(name="Otro título", author="Otro", isbn="9780306406157"),
    )
    assert second.status_code == 409


def test_invalid_isbn_is_rejected(client):
    response = client.post("/api/items", json=make_item(isbn="1234567890"))
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_isbn"


def test_new_format_is_created_inline(client):
    response = client.post("/api/items", json=make_item(format="Fanzine"))
    assert response.status_code == 201
    assert response.json()["format"]["name"] == "Fanzine"

    formats = [row["name"] for row in client.get("/api/formats", params={"q": "fanz"}).json()]
    assert formats == ["Fanzine"]


def test_update_item_replaces_tags_and_fields(client):
    created = client.post(
        "/api/items",
        json=make_item(tags=["viejo"]),
    ).json()

    response = client.put(
        f"/api/items/{created['id']}",
        json=make_item(
            name="Título nuevo",
            author="Otra autora",
            completion="started",
            worth_revisiting=True,
            tags=["nuevo", "regalo de una amiga"],
            release_year=1999,
        ),
    )
    assert response.status_code == 200, response.text
    item = response.json()
    assert item["name"] == "Título nuevo"
    assert item["completion"] == "started"
    assert item["worth_revisiting"] is True
    assert item["release_year"] == 1999
    assert sorted(tag["name"] for tag in item["tags"]) == ["nuevo", "regalo de una amiga"]


def test_update_warns_about_duplicates_but_allows_force(client):
    first = client.post(
        "/api/items",
        json=make_item(name="Primero", author="Autora"),
    ).json()
    second = client.post(
        "/api/items",
        json=make_item(name="Segundo", author="Otra"),
    ).json()

    conflict = client.put(
        f"/api/items/{second['id']}",
        json=make_item(name="primero", author="AUTORA"),
    )
    assert conflict.status_code == 409
    assert conflict.json()["error"]["candidates"][0]["id"] == first["id"]

    forced = client.put(
        f"/api/items/{second['id']}",
        json=make_item(name="primero", author="AUTORA", force=True),
    )
    assert forced.status_code == 200
    assert forced.json()["name"] == "primero"


def test_update_does_not_conflict_with_itself(client):
    created = client.post("/api/items", json=make_item()).json()
    response = client.put(f"/api/items/{created['id']}", json=make_item())
    assert response.status_code == 200


def test_soft_delete_hides_item_and_frees_duplicate(client):
    created = client.post("/api/items", json=make_item()).json()
    assert client.delete(f"/api/items/{created['id']}").status_code == 204

    assert client.get("/api/items").json()["total"] == 0
    assert client.get(f"/api/items/{created['id']}").status_code == 404
    assert client.delete(f"/api/items/{created['id']}").status_code == 404
    assert client.post("/api/items", json=make_item()).status_code == 201


def test_filters_combine(client):
    client.post(
        "/api/items",
        json=make_item(
            name="Aprendizaje profundo",
            author="Ana",
            editorial="Acme",
            completion="yes",
            tags=["regalo de una amiga"],
            got_from="Ana",
        ),
    )
    client.post(
        "/api/items",
        json=make_item(
            name="Novela negra",
            author="Bruno",
            format="novela",
            completion="no",
            tags=["vida"],
        ),
    )

    by_text = client.get("/api/items", params={"q": "aprendizaje"}).json()
    assert by_text["total"] == 1

    by_tag_word = client.get("/api/items", params={"q": "amiga"}).json()
    assert by_tag_word["total"] == 1

    by_isbn_author = client.get("/api/items", params={"q": "ana acme"}).json()
    assert by_isbn_author["total"] == 1

    format_id = client.get("/api/formats", params={"q": "novela"}).json()[0]["id"]
    by_format = client.get("/api/items", params={"format_id": format_id}).json()
    assert by_format["total"] == 1

    by_completion = client.get("/api/items", params={"completion": "yes"}).json()
    assert by_completion["total"] == 1

    tag_id = client.get("/api/tags", params={"q": "amiga"}).json()[0]["id"]
    by_tag = client.get("/api/items", params={"tag_id": tag_id}).json()
    assert by_tag["total"] == 1

    combined = client.get(
        "/api/items",
        params={"q": "ana", "completion": "no"},
    ).json()
    assert combined["total"] == 0


def test_list_is_newest_first(client):
    client.post("/api/items", json=make_item(name="Primero", author="A"))
    client.post("/api/items", json=make_item(name="Segundo", author="B"))
    names = [item["name"] for item in client.get("/api/items").json()["items"]]
    assert names == ["Segundo", "Primero"]


def test_got_from_suggestions(client):
    client.post("/api/items", json=make_item(got_from="Ana"))
    client.post("/api/items", json=make_item(name="Otro", author="B", got_from="Librería del barrio"))
    values = client.get("/api/got-from").json()["values"]
    assert values == ["Ana", "Librería del barrio"]


def test_index_and_static_assets_are_served(client):
    assert client.get("/").status_code == 200
    assert client.get("/static/app.js").status_code == 200
