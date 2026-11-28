"use client";

import { useState } from "react";
import { GIFTS } from "@/mock/gifts";
import { peso } from "@/lib/format/currency";

type VendorProductsTabProps = {
  added: boolean;
  onSaveProduct: () => void;
};

export function VendorProductsTab({ added, onSaveProduct }: VendorProductsTabProps) {
  const [editing, setEditing] = useState(false);
  const products = [
    ...GIFTS.filter((g) => g.shop === "Mila’s Bakehouse"),
    ...(added
      ? [
          {
            ...GIFTS[3],
            id: "new",
            name: "Birthday Bento Box",
            shop: "Mila’s Bakehouse",
            price: 450,
            category: "Cakes" as const,
            prep: "90 min",
          },
        ]
      : []),
  ];

  return (
    <>
      <div className="workspace-toolbar">
        <div className="segmented">
          <button className="active">Active 12</button>
          <button>Out of stock 2</button>
          <button>Archived 4</button>
        </div>
        <button className="button" onClick={() => setEditing(true)}>
          Add product
        </button>
      </div>
      <div className="product-admin-grid">
        {products.map((product) => (
          <article className="product-admin-card" key={product.id}>
            <div className={`product-thumb ${product.tone}`}>
              <div className="gift-shape">
                <span />
              </div>
            </div>
            <div>
              <span>{product.category}</span>
              <h3>{product.name}</h3>
              <p>{product.prep} · In stock</p>
              <strong>{peso(product.price)}</strong>
            </div>
            <button onClick={() => setEditing(true)}>Edit</button>
          </article>
        ))}
      </div>
      {editing && (
        <div className="action-drawer product-drawer">
          <div>
            <span className="eyebrow">{added ? "Edit" : "New"} catalog item</span>
            <h2>Product details</h2>
            <div className="drawer-form">
              <label className="field-label">
                Product name
                <input
                  defaultValue={added ? "Birthday Bento Box" : ""}
                  placeholder="e.g. Birthday Bento Box"
                />
              </label>
              <label className="field-label">
                Price
                <input type="number" defaultValue={450} />
              </label>
              <label className="field-label">
                Preparation time
                <select>
                  <option>90 minutes</option>
                  <option>2 hours</option>
                </select>
              </label>
              <label className="field-label">
                Availability
                <select>
                  <option>In stock</option>
                  <option>Out of stock</option>
                </select>
              </label>
            </div>
          </div>
          <div className="drawer-actions">
            <button className="button secondary" onClick={() => setEditing(false)}>
              Cancel
            </button>
            <button
              className="button"
              onClick={() => {
                onSaveProduct();
                setEditing(false);
              }}
            >
              Save product
            </button>
          </div>
        </div>
      )}
    </>
  );
}
