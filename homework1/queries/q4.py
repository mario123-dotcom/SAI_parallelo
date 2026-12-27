"""Filtro condiviso tra Q4 e il suo benchmark: minuti reali in Serie A."""


def q4_player_ids(db):
    # Non basta l'appartenenza a una rosa o il totale dei minuti nei due campionati.
    return sorted(db.appearances.distinct("player_id", {
        "competition": "Serie A", "season": "2015/2016", "minutes": {"$gt": 0},
        "nationality": "Italy"}))


def q4_filter(geometry, ids):
    return {"_id": {"$in": ids}, "nationality": "Italy",
            "wikidata.birth_location": {"$geoWithin": {"$geometry": geometry}}}

Q4_PROJECTION = {"_id": 0, "name": 1, "wikidata.birthplace": 1,
                 "wikidata.dob": 1, "season_totals.minutes": 1}
Q4_SORT = {"wikidata.dob": -1}
