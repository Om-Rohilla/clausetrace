import asyncio, json, uuid
from graph import QUERY
from engine import Index


async def smoke():
    doc = json.load(open("data/contract-nli/dev.json"))["documents"][0]
    idx = Index(doc["text"], "smoke" + uuid.uuid4().hex)
    await idx.persist()
    print(idx.count, idx.warnings, QUERY, flush=True)
    claim = "The Receiving Party must destroy or return all confidential information at the end of this Agreement without exception."
    for mode in ("dense", "graph"):
        r = await idx.answer(claim, mode, k=3)
        print(json.dumps(r), flush=True)
        for i in r["ids"]:
            print(i, idx.by[i].text[:85])
    assert not r["error"] and r["cite"] and r["added"] and r["paths"]
    for i in r["cite"]:
        u = idx.by[i]
        assert doc["text"][u.start : u.end] == u.text


if __name__ == "__main__":
    asyncio.run(smoke())
