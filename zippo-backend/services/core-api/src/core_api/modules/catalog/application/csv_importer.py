"""CSV bulk product importer matching the prototype products.csv template (FR-VEN-06)."""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from uuid import UUID

from core_api.modules.catalog.domain.models import Product, ProductTier
from zippo_shared.application.ports import IdGenerator
from zippo_shared.domain.exceptions import ValidationError
from zippo_shared.domain.value_objects import Money


@dataclass(frozen=True, slots=True)
class CsvImportResult:
    imported_count: int
    products: list[Product]


def parse_products_csv(
    *,
    csv_text: str,
    vendor_id: UUID,
    ids: IdGenerator,
) -> CsvImportResult:
    """Parse vendor product CSV rows into validated Product domain entities."""
    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    required_cols = {"name", "category", "price_php", "lead_time_minutes", "stock_qty"}
    if not reader.fieldnames or not required_cols.issubset(set(reader.fieldnames)):
        raise ValidationError(
            "CSV missing required columns: name, category, price_php, lead_time_minutes, stock_qty"
        )

    products: list[Product] = []
    for idx, row in enumerate(reader, start=2):
        try:
            price = Money.from_pesos(float(row["price_php"]))
            lead_time = int(row["lead_time_minutes"])
            stock_qty = int(row["stock_qty"])
            tier = ProductTier(row.get("tier", "standard").strip().lower() or "standard")
            is_food = row.get("is_food", "false").strip().lower() in {"1", "true", "yes"}
            allergen_info = row.get("allergen_info", "").strip()
            occasion_tags = [
                t.strip() for t in row.get("occasion_tags", "").split("|") if t.strip()
            ]
            recipient_tags = [
                t.strip() for t in row.get("recipient_tags", "").split("|") if t.strip()
            ]
            style_tags = [t.strip() for t in row.get("style_tags", "").split("|") if t.strip()]
        except (ValueError, KeyError) as exc:
            raise ValidationError(f"Invalid CSV row {idx}: {exc}") from exc

        products.append(
            Product(
                id=ids.next_id(),
                vendor_id=vendor_id,
                category_name=row["category"].strip(),
                name=row["name"].strip(),
                description=row.get("description", "").strip(),
                price=price,
                lead_time_minutes=lead_time,
                stock_qty=stock_qty,
                tier=tier,
                is_food=is_food,
                allergen_info=allergen_info,
                occasion_tags=occasion_tags,
                recipient_tags=recipient_tags,
                style_tags=style_tags,
            )
        )

    return CsvImportResult(imported_count=len(products), products=products)
