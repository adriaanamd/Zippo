"use client";

import { useState } from "react";
import { GIFTS } from "@/mock/gifts";
import { peso } from "@/lib/format/currency";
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
      <div className={workspaceToolbarClass}>
        <div className={segmentedGroupClass}>
          <button className={segmentedButtonClass(true)}>Active 12</button>
          <button className={segmentedButtonClass(false)}>Out of stock 2</button>
          <button className={segmentedButtonClass(false)}>Archived 4</button>
        </div>
        <button className={buttonClass()} onClick={() => setEditing(true)}>
          Add product
        </button>
      </div>
      <div className="grid grid-cols-3 gap-[13px] max-tablet:grid-cols-2 max-mobile:grid-cols-2">
        {products.map((product) => (
          <article
            className="relative overflow-hidden rounded-[11px] border border-line bg-white"
            key={product.id}
          >
            <GiftVisual tone={product.tone} variant="thumb" />
            <div className="p-[15px]">
              <span className="text-[7px] font-extrabold uppercase text-burgundy">
                {product.category}
              </span>
              <h3 className="my-[5px] text-[12px]">{product.name}</h3>
              <p className="mb-2 text-[8px] text-muted">{product.prep} · In stock</p>
              <strong className="text-[13px]">{peso(product.price)}</strong>
            </div>
            <button
              className="absolute bottom-2.5 right-2.5 rounded-[6px] border-0 bg-rose px-2 py-1.5 text-[8px] font-bold text-burgundy"
              onClick={() => setEditing(true)}
            >
              Edit
            </button>
          </article>
        ))}
      </div>
      {editing && (
        <div className={drawerClass}>
          <div className="relative z-[1]">
            <span className={eyebrowClass()}>{added ? "Edit" : "New"} catalog item</span>
            <h2 className="font-serif text-[30px] font-normal">Product details</h2>
            <div className="grid grid-cols-2 gap-x-3 max-mobile:grid-cols-1">
              <label className={fieldLabelClass}>
                Product name
                <input
                  className={fieldInputClass}
                  defaultValue={added ? "Birthday Bento Box" : ""}
                  placeholder="e.g. Birthday Bento Box"
                />
              </label>
              <label className={fieldLabelClass}>
                Price
                <input className={fieldInputClass} type="number" defaultValue={450} />
              </label>
              <label className={fieldLabelClass}>
                Preparation time
                <select className={fieldInputClass}>
                  <option>90 minutes</option>
                  <option>2 hours</option>
                </select>
              </label>
              <label className={fieldLabelClass}>
                Availability
                <select className={fieldInputClass}>
                  <option>In stock</option>
                  <option>Out of stock</option>
                </select>
              </label>
            </div>
          </div>
          <div className={drawerActionsClass}>
            <button
              className={buttonClass({ variant: "secondary" })}
              onClick={() => setEditing(false)}
            >
              Cancel
            </button>
            <button
              className={buttonClass()}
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
