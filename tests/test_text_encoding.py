from scripts.repair_text_encoding import FIELDS, plan_changes, repair_text


def test_repairs_mixed_correct_and_broken_spanish_without_losing_unicode():
    original = "Colección, diseño, pingüino, ÁÉÍÓÚÑÜ, ¿qué? ¡sí! 🧸 日本語"
    for encoding in ("cp1252", "latin1"):
        broken = "colección y diseño".encode("utf-8").decode(encoding)
        double = broken.encode("utf-8").decode(encoding)
        for text in (broken, double):
            result = repair_text(original + " " + text)
            assert result == original + " colección y diseño"
            assert repair_text(result) == result
    assert repair_text("Veh?culo �") == "Veh?culo �"


def test_merge_prefers_correct_category_and_preserves_other_text():
    rows = {table: [] for table in FIELDS}
    rows["categories"] = [
        dict(id=1, name="colección".encode("utf-8").decode("latin1")),
        dict(id=4, name="colección"),
        dict(id=7, name="Arte"),
    ]
    rows["products"] = [
        dict(id=9, name="Cámara", description="diseño".encode("utf-8").decode("latin1"))
    ]
    updates, merges = plan_changes(rows)
    assert merges == [dict(source=1, target=4)]
    assert updates == [
        dict(
            table="products",
            id=9,
            field="description",
            before=rows["products"][0]["description"],
            after="diseño",
        )
    ]


def test_category_without_correct_duplicate_is_renamed_in_place():
    rows = {table: [] for table in FIELDS}
    rows["categories"] = [dict(id=12, name="diseño".encode("utf-8").decode("latin1"))]
    updates, merges = plan_changes(rows)
    assert merges == []
    assert updates[0]["id"] == 12
    assert updates[0]["after"] == "diseño"
