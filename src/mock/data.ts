export type Gift = {
  id: string
  name: string
  shop: string
  category: string
  price: number
  reason: string
  prep: string
  tone: string
}

export const gifts: Gift[] = [
  { id: 'g1', name: 'Blush Garden Bouquet', shop: 'Harbor Blooms', category: 'Flowers', price: 480, reason: 'A warm birthday pick for someone special', prep: 'Ready in 45 min', tone: 'blush' },
  { id: 'g2', name: 'Celebration Mini Cake', shop: 'Mila’s Bakehouse', category: 'Cakes', price: 520, reason: 'Festive, shareable, and within your gift budget', prep: 'Ready in 2 hrs', tone: 'cream' },
  { id: 'g3', name: 'Cacao Keepsake Box', shop: 'Subic Cacao Co.', category: 'Chocolates', price: 395, reason: 'Thoughtful and easy to enjoy together', prep: 'Ready in 30 min', tone: 'cocoa' },
  { id: 'g4', name: 'Slow Morning Set', shop: 'Sunday Studio', category: 'Gift Sets', price: 780, reason: 'A calm, useful gift for a close friend', prep: 'Ready in 1 hr', tone: 'sage' },
  { id: 'g5', name: 'Classic Red Roses', shop: 'Harbor Blooms', category: 'Flowers', price: 920, reason: 'A timeless anniversary gesture', prep: 'Ready in 1 hr', tone: 'red' },
  { id: 'g6', name: 'Butter Cookie Tin', shop: 'Mila’s Bakehouse', category: 'Pastries', price: 260, reason: 'A cheerful thank-you under ₱300', prep: 'Ready now', tone: 'gold' },
]

export const orders = [
  { id: 'ZP-240118', buyer: 'Mika Santos', item: 'Blush Garden Bouquet', vendor: 'Harbor Blooms', total: 555, status: 'Preparing', cash: 'Uncollected', window: '2:00–3:00 PM' },
  { id: 'ZP-240117', buyer: 'Jerome Cruz', item: 'Celebration Mini Cake', vendor: 'Mila’s Bakehouse', total: 610, status: 'Ready for pickup', cash: 'Collected', window: '1:30–2:30 PM' },
  { id: 'ZP-240116', buyer: 'Ana Reyes', item: 'Cacao Keepsake Box', vendor: 'Subic Cacao Co.', total: 470, status: 'Out for delivery', cash: 'Uncollected', window: '2:30–3:30 PM' },
  { id: 'ZP-240115', buyer: 'Rowena Lim', item: 'Butter Cookie Tin', vendor: 'Mila’s Bakehouse', total: 335, status: 'Delivered', cash: 'Remitted', window: '11:00 AM–12:00 PM' },
]

export const peso = (value: number) =>
  new Intl.NumberFormat('en-PH', { style: 'currency', currency: 'PHP', maximumFractionDigits: 0 }).format(value)
