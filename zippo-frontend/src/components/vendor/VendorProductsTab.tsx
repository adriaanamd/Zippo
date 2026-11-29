"use client";

import { useState } from "react";
import { ApiClientError, apiFetch, type BackendProduct } from "@/lib/api/client";
import { GIFT_CATEGORIES } from "@/lib/constants/zippo";
import { peso } from "@/lib/format/currency";
import { useNotice } from "@/providers/NoticeProvider";
import {
  buttonClass,
  drawerActionsClass,
  drawerClass,
  eyebrowClass,
  fieldInputClass,
  fieldLabelClass,
  segmentedButtonClass,
  segmentedGroupClass,
  workspaceToolbarClass,
} from "@/lib/styles/primitives";
import { GiftVisual } from "@/components/ui/GiftVisual";

type VendorProductsTabProps = {
  products: BackendProduct[];
  onRefresh: () => Promise<void>;
};

export function VendorProductsTab({ products, onRefresh }: VendorProductsTabProps) {
  const { showNotice } = useNotice();
  const [filter, setFilter] = useState<"active" | "out" | "archived">("active");
  const [editingProduct, setEditingProduct] = useState<BackendProduct | null>(null);
  const [creating, setCreating] = useState(false);

  const [name, setName] = useState("");
  const [categoryName, setCategoryName] = useState("Cakes");
  const [pricePhp, setPricePhp] = useState(450);
  const [leadMinutes, setLeadMinutes] = useState(90);
  const [stockQty, setStockQty] = useState(10);
  const [isFood, setIsFood] = useState(false);
  const [allergenInfo, setAllergenInfo] = useState("");
  const [saving, setSaving] = useState(false);

  const activeItems = products.filter((p) => p.stock_qty > 0);
  const outItems = products.filter((p) => p.stock_qty === 0);
  const shown = filter === "active" ? activeItems : outItems;

  const openCreate = () => {
    setEditingProduct(null);
    setCreating(true);
    setName("");
    setCategoryName("Cakes");
    setPricePhp(450);
    setLeadMinutes(90);
    setStockQty(10);
    setIsFood(false);
    setAllergenInfo("");
  };

  const openEdit = (p: BackendProduct) => {
    setCreating(false);
    setEditingProduct(p);
    setName(p.name);
    setCategoryName(p.category_name);
    setPricePhp(Math.round(p.price_php));
    setLeadMinutes(p.lead_time_minutes);
    setStockQty(p.stock_qty);
    setIsFood(p.is_food);
    setAllergenInfo(p.allergen_info);
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      if (editingProduct) {
        await apiFetch(`/v1/vendor/products/${editingProduct.id}`, {
          method: "PATCH",
          body: JSON.stringify({
            price_centavos: Math.round(pricePhp * 100),
            stock_qty: stockQty,
            lead_time_minutes: leadMinutes,
          }),
        });
        showNotice("Product updated.");
      } else {
        await apiFetch("/v1/vendor/products", {
          method: "POST",
          body: JSON.stringify({
            category_name: categoryName,
            name: name.trim(),
            price_centavos: Math.round(pricePhp * 100),
            lead_time_minutes: leadMinutes,
            stock_qty: stockQty,
            is_food: isFood,
            allergen_info: allergenInfo.trim(),
          }),
        });
        showNotice("Product added to catalog.");
      }
      setCreating(false);
      setEditingProduct(null);
      await onRefresh();
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Failed to save product.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <>
      <div className={workspaceToolbarClass}>
        <div className={segmentedGroupClass}>
          <button
            className={segmentedButtonClass(filter === "active")}
            onClick={() => setFilter("active")}
          >
            In stock ({activeItems.length})
          </button>
          <button
            className={segmentedButtonClass(filter === "out")}
            onClick={() => setFilter("out")}
          >
            Out of stock ({outItems.length})
          </button>
        </div>
        <button className={buttonClass()} onClick={openCreate}>
          Add product
        </button>
      </div>
      {shown.length === 0 ? (
        <p className="rounded-[11px] border border-line bg-white p-6 text-center text-[11px] text-muted">
          No products in this category.
        </p>
      ) : (
        <div className="grid grid-cols-3 gap-[13px] max-tablet:grid-cols-2 max-mobile:grid-cols-2">
          {shown.map((product) => (
            <article
              className="relative overflow-hidden rounded-[11px] border border-line bg-white"
              key={product.id}
            >
              <GiftVisual
                tone={
                  product.category_name === "Flowers"
                    ? "blush"
                    : product.category_name === "Chocolates"
                      ? "cocoa"
                      : "cream"
                }
                imageUrl={product.image_url ?? undefined}
                variant="thumb"
              />
              <div className="p-[15px]">
                <span className="text-[7px] font-extrabold uppercase text-burgundy">
                  {product.category_name}
                </span>
                <h3 className="my-[5px] text-[12px]">{product.name}</h3>
                <p className="mb-2 text-[8px] text-muted">
                  {product.lead_time_minutes} min · {product.stock_qty} in stock
                </p>
                <strong className="text-[13px]">{peso(Math.round(product.price_php))}</strong>
              </div>
              <button
                className="absolute bottom-2.5 right-2.5 rounded-[6px] border-0 bg-rose px-2 py-1.5 text-[8px] font-bold text-burgundy"
                onClick={() => openEdit(product)}
              >
                Edit
              </button>
            </article>
          ))}
        </div>
      )}
      {(creating || editingProduct) && (
        <div className={drawerClass}>
          <div className="relative z-[1]">
            <span className={eyebrowClass()}>
              {editingProduct ? "Edit catalog item" : "New catalog item"}
            </span>
            <h2 className="font-serif text-[30px] font-normal">Product details</h2>
            <div className="grid grid-cols-2 gap-x-3 max-mobile:grid-cols-1">
              <label className={fieldLabelClass}>
                Product name
                <input
                  className={fieldInputClass}
                  value={name}
                  readOnly={Boolean(editingProduct)}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g. Birthday Bento Box"
                />
              </label>
              <label className={fieldLabelClass}>
                Category
                <select
                  className={fieldInputClass}
                  value={categoryName}
                  disabled={Boolean(editingProduct)}
                  onChange={(e) => setCategoryName(e.target.value)}
                >
                  {GIFT_CATEGORIES.filter((c) => c !== "All").map((cat) => (
                    <option key={cat}>{cat}</option>
                  ))}
                </select>
              </label>
              <label className={fieldLabelClass}>
                Price (PHP)
                <input
                  className={fieldInputClass}
                  type="number"
                  value={pricePhp}
                  onChange={(e) => setPricePhp(Number(e.target.value))}
                />
              </label>
              <label className={fieldLabelClass}>
                Preparation time (minutes)
                <input
                  className={fieldInputClass}
                  type="number"
                  value={leadMinutes}
                  onChange={(e) => setLeadMinutes(Number(e.target.value))}
                />
              </label>
              <label className={fieldLabelClass}>
                Stock quantity
                <input
                  className={fieldInputClass}
                  type="number"
                  value={stockQty}
                  onChange={(e) => setStockQty(Number(e.target.value))}
                />
              </label>
              {!editingProduct && (
                <>
                  <label className={fieldLabelClass}>
                    Food item?
                    <select
                      className={fieldInputClass}
                      value={isFood ? "yes" : "no"}
                      onChange={(e) => setIsFood(e.target.value === "yes")}
                    >
                      <option value="no">No (non-food)</option>
                      <option value="yes">Yes (requires allergen info)</option>
                    </select>
                  </label>
                  {isFood && (
                    <label className={`${fieldLabelClass} col-span-full max-mobile:col-auto`}>
                      Allergen information
                      <input
                        className={fieldInputClass}
                        value={allergenInfo}
                        onChange={(e) => setAllergenInfo(e.target.value)}
                        placeholder="e.g. Contains wheat, dairy, eggs"
                      />
                    </label>
                  )}
                </>
              )}
            </div>
          </div>
          <div className={drawerActionsClass}>
            <button
              className={buttonClass({ variant: "secondary" })}
              onClick={() => {
                setCreating(false);
                setEditingProduct(null);
              }}
            >
              Cancel
            </button>
            <button
              className={buttonClass()}
              disabled={saving}
              onClick={() => void handleSave()}
            >
              {saving ? "Saving…" : "Save product"}
            </button>
          </div>
        </div>
      )}
    </>
  );
}
