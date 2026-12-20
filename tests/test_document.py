PDF = b"%PDF-1.4\n%fake invoice\n"


def pdf_file(content: bytes = PDF, name: str = "invoice.pdf") :
    return {"file": (name, content, "application/pdf")}



async def test_upload_and_list(client, make_user, make_org, storage):
    user = await make_user("user@gmail.com")
    org = await make_org(user)
    r = await client.post(
        "/documents",
        params={"org_id": org},
        headers=user,
        files=pdf_file()
    )
    assert r.status_code == 201, r.text
    doc = r.json()
    assert list(storage.files.values()) == [PDF]

    r = await client.get(
        "/documents",
        params={"org_id": org, "limit": 10, "offset": 0},
        headers=user
    )
    assert r.status_code == 200, r.text
    assert [d["id"] for d in r.json()] == [doc["id"]]



async def test_non_pdf_is_415(client, make_user, make_org, storage):
    user = await make_user("user@gmail.com")
    org = await make_org(user)
    data = b"Hello, World!"
    r = await client.post(
        "/documents",
        params={"org_id": org},
        headers=user,
        files={"file": ("test.txt", data, "text/plain")}
    )

    assert r.status_code == 415
    assert storage.files == {}


async def test_cannot_upload_to_foreign_org(client, make_user, make_org, storage):
    user1 = await make_user("user1@gmail.com")
    user2 = await make_user("user2@gmail.com")
    org1 = await make_org(user1)
    await make_org(user2)
    r = await client.post(
        "/documents",
        params={"org_id": org1},
        headers=user2,
        files=pdf_file()
    )

    assert r.status_code == 404
    assert storage.files == {}

async def test_cannot_read_foreign_document(client, make_user, make_org):
    alice = await make_user("alice@example.com")
    bob = await make_user("bob@example.com")
    alice_org = await make_org(alice, "Alice Inc")
    bob_org = await make_org(bob, "Bob Ltd")

    uploaded = await client.post(
        "/documents", params={"org_id": alice_org}, files=pdf_file(), headers=alice
    )
    assert uploaded.status_code == 201, uploaded.text
    doc_id = uploaded.json()["id"]

    # Alice can read her own document (otherwise the 404s below prove nothing)
    r = await client.get(f"/documents/{doc_id}", params={"org_id": alice_org}, headers=alice)
    assert r.status_code == 200, r.text

    # via Alice's organization: Bob is not a member
    r = await client.get(f"/documents/{doc_id}", params={"org_id": alice_org}, headers=bob)
    assert r.status_code == 404
    # via his own organization with Alice's document id
    r = await client.get(f"/documents/{doc_id}", params={"org_id": bob_org}, headers=bob)
    assert r.status_code == 404
    # and his own list is empty
    r = await client.get("/documents", params={"org_id": bob_org}, headers=bob)
    assert r.status_code == 200, r.text
    assert r.json() == []


async def test_pages_of_foreign_document_is_404(client, make_user, make_org):
    alice = await make_user("alice@example.com")
    bob = await make_user("bob@example.com")
    alice_org = await make_org(alice, "Alice Inc")
    bob_org = await make_org(bob, "Bob Ltd")

    uploaded = await client.post(
        "/documents", params={"org_id": alice_org}, files=pdf_file(), headers=alice
    )
    assert uploaded.status_code == 201, uploaded.text
    doc_id = uploaded.json()["id"]

    r = await client.get(f"/documents/{doc_id}/pages", params={"org_id": bob_org}, headers=bob)
    assert r.status_code == 404
