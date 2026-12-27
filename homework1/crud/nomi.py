"""Nomi canonici dei giocatori: helpers condivisi da import, OP5/OP6 e audit.
Solo i riferimenti a players sono modificati, mai squadre o allenatori.
"""

EVENT_SCALARS = ("player", "pass.recipient", "substitution.replacement")
EVENT_ARRAYS = ("tactics.lineup", "shot.freeze_frame")


def nested(doc, path):
    for key in path.split("."):
        if not isinstance(doc, dict):
            return None
        doc = doc.get(key)
    return doc


def references(collection, doc):
    """Produce (path del nome, oggetto, chiave ID, chiave nome)."""
    if collection == "matches":
        for i, row in enumerate(doc.get("lineups", [])):
            yield f"lineups.{i}.name", row, "player_id", "name"
    elif collection == "appearances":
        yield "player_name", doc, "player_id", "player_name"
    elif collection == "events":
        for path in EVENT_SCALARS:
            ref = nested(doc, path)
            if isinstance(ref, dict) and "id" in ref:
                yield path + ".name", ref, "id", "name"
        for path in EVENT_ARRAYS:
            for i, row in enumerate(nested(doc, path) or []):
                ref = row.get("player")
                if isinstance(ref, dict) and "id" in ref:
                    yield f"{path}.{i}.player.name", ref, "id", "name"


def changes(collection, doc, names, *, apply=False):
    """Rileva le copie discordanti, opzionalmente riallineandole in memoria."""
    out = []
    for path, ref, id_key, name_key in references(collection, doc):
        pid = ref.get(id_key)
        if pid in names and ref.get(name_key) != names[pid]:
            out.append({"path": path, "player_id": pid, "prima": ref.get(name_key), "dopo": names[pid]})
            if apply:
                ref[name_key] = names[pid]
    return out


def canonical_names(db, pids=None, *, session=None):
    query = {} if pids is None else {"_id": {"$in": sorted(set(pids))}}
    return {p["_id"]: p["name"] for p in db.players.find(query, {"name": 1}, session=session)}


def name_ids(collection, docs):
    return {ref.get(id_key) for doc in docs for _, ref, id_key, _ in references(collection, doc)
            if ref.get(id_key) is not None}
