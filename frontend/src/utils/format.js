export function formatRupiah(value) {
  const num = Number(value) || 0;
  return new Intl.NumberFormat("id-ID", {
    style: "currency",
    currency: "IDR",
    maximumFractionDigits: 0,
  }).format(num);
}

export function formatTanggal(isoDate) {
  if (!isoDate) return "-";
  const [y, m, d] = isoDate.split("-").map(Number);
  if (!y || !m || !d) return isoDate;
  const dateObj = new Date(y, m - 1, d);
  return new Intl.DateTimeFormat("id-ID", {
    day: "numeric",
    month: "short",
    year: "numeric",
  }).format(dateObj);
}

export function formatSisaHari(sisaHari) {
  if (sisaHari < 0) {
    return `Lewat ${Math.abs(sisaHari)} hari`;
  }
  if (sisaHari === 0) {
    return "Hari ini";
  }
  return `${sisaHari} hari`;
}

export function getTodayIso() {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, "0");
  const d = String(now.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

export const PRODUCT_CATEGORIES = [
  "Roti & Kue",
  "Minuman",
  "Produk Segar",
  "Makanan Olahan",
  "Bumbu & Sambal",
  "Camilan",
  "Lainnya",
];
