"use client";

import { useState, type ChangeEvent } from "react";
import { ApiClientError, apiFetch, resolveMediaUrl, type BackendProduct } from "@/lib/api/client";
import { GIFT_CATEGORIES, OCCASION_OPTIONS, RELATIONSHIP_OPTIONS } from "@/lib/constants/zippo";
import { peso } from "@/lib/format/currency";
import { VENDOR_COPY, type VendorLocale } from "@/lib/i18n/vendor";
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
  locale?: VendorLocale;
  onRefresh: () => Promise<void>;
};

const TIER_OPTIONS = ["budget", "standard", "premium"] as const;
const CSV_TEMPLATE =
  "name,category,price_php,lead_time_minutes,stock_qty,tier,is_food,allergen_info,occasion_tags,recipient_tags,style_tags,description\n" +
  'Ube Bento Cake,Cakes,450,90,8,standard,true,"Contains wheat, dairy, eggs",Birthday|Anniversary,Close friend|Partner,sweet|artisan,Mini ube chiffon bento cake\n';

export function VendorProductsTab({
  products,
  locale = "en",
  onRefresh,
}: VendorProductsTabProps) {
  const { showNotice } = useNotice();
  const t = VENDOR_COPY[locale].products;
  const [filter, setFilter] = useState<"active" | "out" | "archived">("active");
  const [editingProduct, setEditingProduct] = useState<BackendProduct | null>(null);
  const [creating, setCreating] = useState(false);
  const [importingCsv, setImportingCsv] = useState(false);
  const [csvText, setCsvText] = useState("");

  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [categoryName, setCategoryName] = useState("Cakes");
  const [pricePhp, setPricePhp] = useState(450);
  const [leadMinutes, setLeadMinutes] = useState(90);
  const [stockQty, setStockQty] = useState(10);
  const [tier, setTier] = useState<string>("standard");
  const [isFood, setIsFood] = useState(false);
  const [allergenInfo, setAllergenInfo] = useState("");
  const [occasionTags, setOccasionTags] = useState<string[]>(["Birthday"]);
  const [recipientTags, setRecipientTags] = useState<string[]>(["Close friend"]);
  const [styleTagsText, setStyleTagsText] = useState("warm, classic");
  const [imageUrl, setImageUrl] = useState<string | null>(null);
  const [uploadingImage, setUploadingImage] = useState(false);
  const [saving, setSaving] = useState(false);

  const activeItems = products.filter((p) => p.is_active !== false && p.stock_qty > 0);
  const outItems = products.filter((p) => p.is_active !== false && p.stock_qty === 0);
  const archivedItems = products.filter((p) => p.is_active === false);
  const shown = filter === "active" ? activeItems : filter === "out" ? outItems : archivedItems;

  const toggleTag = (list: string[], value: string, setter: (next: string[]) => void) => {
    setter(list.includes(value) ? list.filter((t) => t !== value) : [...list, value]);
  };

  const openCreate = () => {
    setEditingProduct(null);
    setCreating(true);
    setName("");
    setDescription("");
    setCategoryName("Cakes");
    setPricePhp(450);
    setLeadMinutes(90);
    setStockQty(10);
    setTier("standard");
    setIsFood(false);
    setAllergenInfo("");
    setOccasionTags(["Birthday"]);
    setRecipientTags(["Close friend"]);
    setStyleTagsText("warm, classic");
    setImageUrl(null);
  };

  const openEdit = (p: BackendProduct) => {
    setCreating(false);
    setEditingProduct(p);
    setName(p.name);
    setDescription(p.description ?? "");
    setCategoryName(p.category_name);
    setPricePhp(Math.round(p.price_php));
    setLeadMinutes(p.lead_time_minutes);
    setStockQty(p.stock_qty);
    setTier(p.tier || "standard");
    setIsFood(p.is_food);
    setAllergenInfo(p.allergen_info);
    setOccasionTags(p.occasion_tags ?? []);
    setRecipientTags(p.recipient_tags ?? []);
    setStyleTagsText((p.style_tags ?? []).join(", "));
    setImageUrl(p.image_url ?? null);
  };

  const handleImageUpload = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadingImage(true);
    try {
      const form = new FormData();
      form.append("file", file);
      const res = await apiFetch<{ image_url: string }>("/v1/vendor/products/image-upload", {
        method: "POST",
        body: form,
      });
      setImageUrl(res.image_url);
      showNotice("Product image uploaded.");
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Failed to upload image.");
    } finally {
      setUploadingImage(false);
    }
  };

  const handleToggleArchive = async (p: BackendProduct) => {
    const nextActive = p.is_active === false;
    try {
      await apiFetch(`/v1/vendor/products/${p.id}`, {
        method: "PATCH",
        body: JSON.stringify({ is_active: nextActive }),
      });
      showNotice(nextActive ? `${p.name} restored.` : `${p.name} archived.`);
      setEditingProduct(null);
      await onRefresh();
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Failed to update product status.");
    }
  };

  const handleDownloadCsvTemplate = () => {
    const blob = new Blob([CSV_TEMPLATE], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "zippo-products-template.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleCsvFileChange = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const text = await file.text();
    setCsvText(text);
  };

  const handleImportCsv = async () => {
    if (!csvText.trim()) {
      showNotice("Select a CSV file or paste CSV rows first.");
      return;
    }
    setSaving(true);
    try {
      const res = await apiFetch<{ imported_count: number }>("/v1/vendor/products/import", {
        method: "POST",
        body: JSON.stringify({ csv_text: csvText }),
      });
      showNotice(`Imported ${res.imported_count} product(s).`);
      setCsvText("");
      setImportingCsv(false);
      await onRefresh();
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "CSV import failed.");
    } finally {
      setSaving(false);
    }
  };

  const handleSave = async () => {
    setSaving(true);
    const parsedStyleTags = styleTagsText
      .split(",")
      .map((t) => t.trim())
      .filter(Boolean);
    try {
      if (editingProduct) {
        await apiFetch(`/v1/vendor/products/${editingProduct.id}`, {
          method: "PATCH",
          body: JSON.stringify({
            name: name.trim(),
            description: description.trim(),
            category_name: categoryName,
            price_centavos: Math.round(pricePhp * 100),
            stock_qty: stockQty,
            lead_time_minutes: leadMinutes,
            tier,
            is_food: isFood,
            allergen_info: allergenInfo.trim(),
            occasion_tags: occasionTags,
            recipient_tags: recipientTags,
            style_tags: parsedStyleTags,
            image_url: imageUrl,
          }),
        });
        showNotice("Product updated.");
      } else {
        await apiFetch("/v1/vendor/products", {
          method: "POST",
          body: JSON.stringify({
            category_name: categoryName,
            name: name.trim(),
            description: description.trim(),
            price_centavos: Math.round(pricePhp * 100),
            lead_time_minutes: leadMinutes,
            stock_qty: stockQty,
            tier,
            is_food: isFood,
            allergen_info: allergenInfo.trim(),
            occasion_tags: occasionTags,
            recipient_tags: recipientTags,
            style_tags: parsedStyleTags,
            image_url: imageUrl,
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
            {t.inStock} ({activeItems.length})
          </button>
          <button
            className={segmentedButtonClass(filter === "out")}
            onClick={() => setFilter("out")}
          >
            {t.outOfStock} ({outItems.length})
          </button>
          <button
            className={segmentedButtonClass(filter === "archived")}
            onClick={() => setFilter("archived")}
          >
            {t.archived} ({archivedItems.length})
          </button>
        </div>
        <div className="flex items-center gap-2">
          <button
            className={buttonClass({ variant: "secondary" })}
            type="button"
            onClick={() => {
              setCreating(false);
              setEditingProduct(null);
              setImportingCsv(true);
            }}
          >
            {t.importCsv}
          </button>
          <button className={buttonClass()} onClick={openCreate}>
            {t.addProduct}
          </button>
        </div>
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
                  {product.category_name} · {product.tier}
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
      {importingCsv && (
        <div className={drawerClass}>
          <div className="relative z-[1]">
            <span className={eyebrowClass()}>Bulk catalog import</span>
            <h2 className="font-serif text-[30px] font-normal">Import products via CSV</h2>
            <p className="mb-3 text-[10px] text-muted">
              Required columns: name, category, price_php, lead_time_minutes, stock_qty. Food items
              must include allergen_info.
            </p>
            <div className="mb-3 flex flex-wrap items-center gap-2">
              <button
                type="button"
                className={buttonClass({ variant: "secondary", size: "compact" })}
                onClick={handleDownloadCsvTemplate}
              >
                Download CSV template
              </button>
              <input
                type="file"
                accept=".csv,text/csv"
                onChange={(e) => void handleCsvFileChange(e)}
                className="text-[9px] text-muted file:mr-2 file:rounded-[6px] file:border file:border-line file:bg-white file:px-2 file:py-1 file:text-[9px] file:font-bold"
              />
            </div>
            <label className={fieldLabelClass}>
              CSV contents
              <textarea
                className={`${fieldInputClass} min-h-[140px] font-mono text-[10px]`}
                value={csvText}
                onChange={(e) => setCsvText(e.target.value)}
                placeholder={CSV_TEMPLATE}
              />
            </label>
          </div>
          <div className={drawerActionsClass}>
            <button
              className={buttonClass({ variant: "secondary" })}
              type="button"
              onClick={() => setImportingCsv(false)}
            >
              Cancel
            </button>
            <button
              className={buttonClass()}
              type="button"
              disabled={saving}
              onClick={() => void handleImportCsv()}
            >
              {saving ? "Importing…" : "Import products"}
            </button>
          </div>
        </div>
      )}
      {(creating || editingProduct) && (
        <div className={drawerClass}>
          <div className="relative z-[1] max-h-[75vh] overflow-y-auto pr-1">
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
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g. Birthday Bento Box"
                />
              </label>
              <label className={fieldLabelClass}>
                Category
                <select
                  className={fieldInputClass}
                  value={categoryName}
                  onChange={(e) => setCategoryName(e.target.value)}
                >
                  {GIFT_CATEGORIES.filter((c) => c !== "All").map((cat) => (
                    <option key={cat}>{cat}</option>
                  ))}
                </select>
              </label>
              <label className={`${fieldLabelClass} col-span-full max-mobile:col-auto`}>
                Description
                <textarea
                  className={`${fieldInputClass} min-h-[70px]`}
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Short gift description for buyers"
                />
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
                Price tier
                <select
                  className={fieldInputClass}
                  value={tier}
                  onChange={(e) => setTier(e.target.value)}
                >
                  {TIER_OPTIONS.map((t) => (
                    <option key={t} value={t}>
                      {t}
                    </option>
                  ))}
                </select>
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
              <label className={fieldLabelClass}>
                Style tags (comma-separated)
                <input
                  className={fieldInputClass}
                  value={styleTagsText}
                  onChange={(e) => setStyleTagsText(e.target.value)}
                  placeholder="warm, sweet, artisan, classic"
                />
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
              <div className={`${fieldLabelClass} col-span-full max-mobile:col-auto`}>
                <span>Occasion tags</span>
                <div className="mt-1 flex flex-wrap gap-1.5">
                  {OCCASION_OPTIONS.filter((o) => o !== "Other").map((occ) => (
                    <button
                      type="button"
                      key={occ}
                      onClick={() => toggleTag(occasionTags, occ, setOccasionTags)}
                      className={`rounded-full border px-2.5 py-1 text-[9px] font-bold ${
                        occasionTags.includes(occ)
                          ? "border-burgundy bg-rose text-burgundy"
                          : "border-line bg-white text-muted"
                      }`}
                    >
                      {occ}
                    </button>
                  ))}
                </div>
              </div>
              <div className={`${fieldLabelClass} col-span-full max-mobile:col-auto`}>
                <span>Recipient tags</span>
                <div className="mt-1 flex flex-wrap gap-1.5">
                  {RELATIONSHIP_OPTIONS.map((rel) => (
                    <button
                      type="button"
                      key={rel}
                      onClick={() => toggleTag(recipientTags, rel, setRecipientTags)}
                      className={`rounded-full border px-2.5 py-1 text-[9px] font-bold ${
                        recipientTags.includes(rel)
                          ? "border-burgundy bg-rose text-burgundy"
                          : "border-line bg-white text-muted"
                      }`}
                    >
                      {rel}
                    </button>
                  ))}
                </div>
              </div>
              <div className={`${fieldLabelClass} col-span-full max-mobile:col-auto`}>
                <span>Product photo</span>
                <div className="mt-1 flex items-center gap-3">
                  {imageUrl && (
                    <img
                      src={resolveMediaUrl(imageUrl) ?? imageUrl}
                      alt={name || "Product preview"}
                      className="h-12 w-12 rounded-[8px] border border-line object-cover"
                    />
                  )}
                  <input
                    type="file"
                    accept="image/jpeg,image/png,image/webp"
                    disabled={uploadingImage}
                    onChange={(e) => void handleImageUpload(e)}
                    className="block w-full text-[9px] text-muted file:mr-2 file:rounded-[6px] file:border file:border-line file:bg-white file:px-2 file:py-1 file:text-[9px] file:font-bold"
                  />
                </div>
              </div>
            </div>
          </div>
          <div className={drawerActionsClass}>
            {editingProduct && (
              <button
                className={buttonClass({ variant: "secondary" })}
                type="button"
                disabled={saving}
                onClick={() => void handleToggleArchive(editingProduct)}
              >
                {editingProduct.is_active === false ? "Restore" : "Archive"}
              </button>
            )}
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
              disabled={saving || uploadingImage}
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
