"""Repara mojibake español existente. Sin --apply solo muestra un resumen.

Ejecutar desde la terminal que tiene las variables PG de Flask configuradas.
No cambia credenciales, esquema ni configuración de la aplicación.
"""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path

import psycopg
from psycopg import sql
from psycopg.rows import dict_row

FIELDS = {
    "categories": ("name",),
    "products": ("name", "description"),
    "users": ("name",),
    "collections": ("name",),
    "order_items": ("name",),
    "invoices": ("buyer_name",),
}


def repair_text(value):
    # Sustituir solo secuencias conocidas; conservar Unicode correcto, emojis
    # y signos de interrogación cuyo carácter original no puede recuperarse.
    replacements = {}
    for character in "áéíóúÁÉÍÓÚñÑüÜ¿¡":
        for encoding in ("cp1252", "latin1"):
            try:
                broken = character.encode("utf-8").decode(encoding)
                replacements[broken] = character
                replacements[broken.encode("utf-8").decode(encoding)] = character
            except UnicodeError:
                continue
    for broken in sorted(replacements, key=len, reverse=True):
        value = value.replace(broken, replacements[broken])
    return value


def plan_changes(rows):
    updates, merges = [], []
    categories = rows["categories"]
    canonical = {}
    # Preferir el ID cuyo nombre ya está bien escrito.
    for row in sorted(
        categories, key=lambda r: (repair_text(r["name"]) != r["name"], r["id"])
    ):
        name = repair_text(row["name"])
        if name in canonical:
            merges.append({"source": row["id"], "target": canonical[name]})
        else:
            canonical[name] = row["id"]
    merged_ids = {item["source"] for item in merges}
    for table, fields in FIELDS.items():
        for row in rows[table]:
            if table == "categories" and row["id"] in merged_ids:
                continue
            for field in fields:
                before = row[field]
                after = repair_text(before)
                if before != after:
                    updates.append(
                        dict(
                            table=table,
                            id=row["id"],
                            field=field,
                            before=before,
                            after=after,
                        )
                    )
    return updates, merges


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--apply", action="store_true", help="Guardar reparación y respaldo local"
    )
    args = parser.parse_args()
    with psycopg.connect(
        host=os.environ.get("PGHOST", "127.0.0.1"),
        port=os.environ.get("PGPORT", "5432"),
        dbname=os.environ.get("PGDATABASE", "mercadolab"),
        user=os.environ.get("PGUSER", "mercadolab"),
        password=os.environ.get("PGPASSWORD", ""),
        connect_timeout=5,
        row_factory=dict_row,
    ) as db:
        db.execute("SET LOCAL lock_timeout = '5s'")
        if args.apply:
            db.execute(
                sql.SQL("LOCK TABLE {} IN SHARE ROW EXCLUSIVE MODE").format(
                    sql.SQL(", ").join(map(sql.Identifier, FIELDS))
                )
            )
        else:
            db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        rows = {}
        for table, fields in FIELDS.items():
            rows[table] = db.execute(
                sql.SQL("SELECT {} FROM {} ORDER BY id").format(
                    sql.SQL(", ").join(map(sql.Identifier, ("id", *fields))),
                    sql.Identifier(table),
                )
            ).fetchall()
        updates, merges = plan_changes(rows)
        print(
            f"Campos a corregir: {len(updates)}; categorias a unificar: {len(merges)}"
        )
        for item in updates:
            print(f"  {item['table']} id={item['id']} campo={item['field']}")
        for item in merges:
            print(f"  Categoria {item['source']} -> {item['target']}")
        if not args.apply or not (updates or merges):
            print("Sin escrituras." if not args.apply else "No hay cambios pendientes.")
            return
        references = db.execute(
            "SELECT id, category_id FROM products ORDER BY id"
        ).fetchall()
        backup_dir = (
            Path(__file__).resolve().parents[1] / "instance" / "encoding-backups"
        )
        backup_dir.mkdir(parents=True, exist_ok=True)
        backup = backup_dir / (
            datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ") + ".json"
        )
        with backup.open("x", encoding="utf-8") as file:
            json.dump(
                dict(
                    database=db.info.dbname,
                    updates=updates,
                    merges=merges,
                    categories=rows["categories"],
                    product_categories=references,
                ),
                file,
                ensure_ascii=True,
                indent=2,
            )
        for item in merges:
            db.execute(
                "UPDATE products SET category_id=%s WHERE category_id=%s",
                (item["target"], item["source"]),
            )
            db.execute("DELETE FROM categories WHERE id=%s", (item["source"],))
        for item in updates:
            db.execute(
                sql.SQL("UPDATE {} SET {}=%s WHERE id=%s").format(
                    sql.Identifier(item["table"]), sql.Identifier(item["field"])
                ),
                (item["after"], item["id"]),
            )
        db.commit()
        print(f"Reparacion confirmada. Respaldo: {backup}")


if __name__ == "__main__":
    main()
