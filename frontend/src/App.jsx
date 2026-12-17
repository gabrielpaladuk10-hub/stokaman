import { useCallback, useEffect, useMemo, useState } from "react";
import {
  createProduct,
  deleteProduct,
  fetchDashboard,
  recordSale,
  updateProduct,
} from "./api";
import ProductDetailPanel from "./components/ProductDetailPanel";
import ProductFormModal from "./components/ProductFormModal";
import SaleFormModal from "./components/SaleFormModal";
import SalesHistoryModal from "./components/SalesHistoryModal";
import { formatSisaHari, formatTanggal } from "./utils/format";

const RISK_FILTERS = [
  { key: "Semua", label: "Semua" },
  { key: "Tinggi", label: "Risiko Tinggi" },
  { key: "Sedang", label: "Risiko Sedang" },
  { key: "Rendah", label: "Risiko Rendah" },
];

function RiskBadge({ risk }) {
  const cls =
    risk === "Tinggi"
      ? "badge-high"
      : risk === "Sedang"
        ? "badge-med"
        : "badge-low";
  return <span className={`badge ${cls}`}>{risk}</span>;
}

export default function App() {
  const [dashboard, setDashboard] = useState(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");

  const [searchQuery, setSearchQuery] = useState("");
  const [riskFilter, setRiskFilter] = useState("Semua");

  const [selectedProductId, setSelectedProductId] = useState(null);
  const [productModalOpen, setProductModalOpen] = useState(false);
  const [editingProduct, setEditingProduct] = useState(null);
  const [saleModalOpen, setSaleModalOpen] = useState(false);
  const [salePreselectId, setSalePreselectId] = useState(null);
  const [historyModalOpen, setHistoryModalOpen] = useState(false);

  const [toast, setToast] = useState(null);

  const loadDashboard = useCallback(async () => {
    try {
      const data = await fetchDashboard();
      setDashboard(data);
      setLoadError("");
    } catch (err) {
      setLoadError(
        err.message || "Gagal memuat data dashboard. Pastikan backend berjalan."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  useEffect(() => {
    if (!toast) return;
    const timer = setTimeout(() => setToast(null), 4000);
    return () => clearTimeout(timer);
  }, [toast]);

  const products = dashboard?.products || [];
  const summary = dashboard?.summary || {
    total_produk: 0,
    risiko_tinggi: 0,
    risiko_sedang: 0,
    risiko_rendah: 0,
  };
  const mlInfo = dashboard?.ml_info || null;

  const selectedProduct = useMemo(
    () => products.find((p) => p.id === selectedProductId) || null,
    [products, selectedProductId]
  );

  const filteredProducts = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return products.filter((p) => {
      const matchesRisk =
        riskFilter === "Semua" || p.tingkat_risiko === riskFilter;
      const matchesSearch =
        !q ||
        p.nama.toLowerCase().includes(q) ||
        p.kategori.toLowerCase().includes(q);
      return matchesRisk && matchesSearch;
    });
  }, [products, riskFilter, searchQuery]);

  async function handleSaveProduct(formData) {
    if (editingProduct) {
      const res = await updateProduct(editingProduct.id, formData);
      await loadDashboard();
      setProductModalOpen(false);
      setEditingProduct(null);
      setToast({ type: "success", text: res.message || "Produk diperbarui." });
    } else {
      const res = await createProduct(formData);
      await loadDashboard();
      setProductModalOpen(false);
      setToast({
        type: "success",
        text: res.message || "Produk berhasil ditambahkan.",
      });
    }
  }

  async function handleDeleteProduct(productId) {
    const res = await deleteProduct(productId);
    setSelectedProductId(null);
    await loadDashboard();
    setToast({ type: "success", text: res.message || "Produk dihapus." });
  }

  async function handleSaveSale(saleData) {
    const res = await recordSale(saleData);
    await loadDashboard();
    setSaleModalOpen(false);
    setSalePreselectId(null);
    setToast({
      type: "success",
      text: res.message || "Penjualan berhasil dicatat.",
    });
  }

  function openAddProduct() {
    setEditingProduct(null);
    setProductModalOpen(true);
  }

  function openEditProduct(product) {
    setEditingProduct(product);
    setProductModalOpen(true);
  }

  function openRecordSale(preselectId = null) {
    setSalePreselectId(preselectId);
    setSaleModalOpen(true);
  }

  return (
    <div className="page-shell">
      {/* Header */}
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark" aria-hidden="true">
            SA
          </div>
          <div>
            <h1 className="brand-title">StokAman</h1>
            <p className="brand-tagline">Pantau Stok, Hindari Overstock.</p>
          </div>
        </div>

        <div className="topbar-actions">
          <button
            type="button"
            className="btn btn-primary"
            onClick={openAddProduct}
          >
            + Tambah Produk
          </button>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => openRecordSale(null)}
          >
            Catat Penjualan
          </button>
          <button
            type="button"
            className="btn btn-ghost"
            onClick={() => setHistoryModalOpen(true)}
          >
            Riwayat Penjualan
          </button>
        </div>
      </header>

      {toast && (
        <div
          className={`toast ${toast.type === "error" ? "toast-error" : "toast-success"
            }`}
          role="status"
        >
          <span>{toast.text}</span>
          <button
            type="button"
            className="close-btn"
            onClick={() => setToast(null)}
            aria-label="Tutup notifikasi"
          >
            ×
          </button>
        </div>
      )}

      {loadError && (
        <div className="toast toast-error" role="alert">
          <span>{loadError}</span>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={loadDashboard}
          >
            Coba Lagi
          </button>
        </div>
      )}

      {/* A. Ringkasan Stok */}
      <section className="summary-grid" aria-label="Ringkasan Stok">
        <div className="summary-card">
          <div className="summary-label">
            <span className="dot dot-neutral" />
            Total Produk
          </div>
          <p className="summary-value">{summary.total_produk}</p>
        </div>

        <div className="summary-card">
          <div className="summary-label">
            <span className="dot dot-high" />
            Risiko Tinggi
          </div>
          <p className="summary-value high">{summary.risiko_tinggi}</p>
        </div>

        <div className="summary-card">
          <div className="summary-label">
            <span className="dot dot-med" />
            Risiko Sedang
          </div>
          <p className="summary-value med">{summary.risiko_sedang}</p>
        </div>

        <div className="summary-card">
          <div className="summary-label">
            <span className="dot dot-low" />
            Risiko Rendah
          </div>
          <p className="summary-value low">{summary.risiko_rendah}</p>
        </div>
      </section>

      {/* B. Daftar Produk */}
      <section className="panel" aria-label="Daftar Produk">
        <div className="panel-toolbar">
          <div className="search-box">
            <svg
              className="search-icon"
              width="16"
              height="16"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <circle cx="11" cy="11" r="8" />
              <path d="m21 21-4.3-4.3" />
            </svg>
            <input
              type="search"
              className="search-input"
              placeholder="Cari nama produk..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              aria-label="Cari produk"
            />
          </div>

          <div className="filter-group" role="group" aria-label="Filter risiko">
            {RISK_FILTERS.map((f) => (
              <button
                key={f.key}
                type="button"
                className={`filter-pill ${riskFilter === f.key ? "active" : ""
                  }`}
                onClick={() => setRiskFilter(f.key)}
              >
                {f.label}
              </button>
            ))}
          </div>
        </div>

        {loading ? (
          <div className="empty-state">
            Memuat data stok dan analisis Random Forest...
          </div>
        ) : filteredProducts.length === 0 ? (
          <div className="empty-state">
            <p>
              {products.length === 0
                ? "Belum ada produk terdaftar."
                : "Tidak ada produk yang cocok dengan pencarian atau filter."}
            </p>
            {products.length === 0 && (
              <button
                type="button"
                className="btn btn-primary btn-sm"
                onClick={openAddProduct}
              >
                + Tambah Produk Pertama
              </button>
            )}
          </div>
        ) : (
          <div className="table-wrap">
            <table className="product-table">
              <thead>
                <tr>
                  <th>Nama Produk</th>
                  <th>Jumlah Stok</th>
                  <th>Tanggal Kedaluwarsa</th>
                  <th>Sisa Hari</th>
                  <th>Status Risiko</th>
                  <th style={{ textAlign: "right" }}>Analisis</th>
                </tr>
              </thead>
              <tbody>
                {filteredProducts.map((item) => (
                  <tr
                    key={item.id}
                    className="product-row"
                    onClick={() => setSelectedProductId(item.id)}
                  >
                    <td>
                      <div className="product-name">{item.nama}</div>
                      <div className="product-cat">{item.kategori}</div>
                    </td>
                    <td>{item.stok} unit</td>
                    <td>{formatTanggal(item.tanggal_kedaluwarsa)}</td>
                    <td>{formatSisaHari(item.sisa_hari)}</td>
                    <td>
                      <RiskBadge risk={item.tingkat_risiko} />
                    </td>
                    <td style={{ textAlign: "right" }}>
                      <span className="row-hint">Lihat Detail →</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {mlInfo && (
          <div className="panel-footer">
            <span>
              Metode AI: <strong>{mlInfo.algoritma}</strong>
            </span>
            <span>
              Klik baris produk untuk melihat prediksi dan rekomendasi diskon.
            </span>
          </div>
        )}
      </section>

      {/* Panel Detail Produk & Analisis AI */}
      <ProductDetailPanel
        product={selectedProduct}
        onClose={() => setSelectedProductId(null)}
        onEdit={openEditProduct}
        onDelete={handleDeleteProduct}
        onQuickSale={(id) => openRecordSale(id)}
      />

      {/* Modal Tambah / Edit Produk */}
      <ProductFormModal
        isOpen={productModalOpen}
        initialProduct={editingProduct}
        onClose={() => {
          setProductModalOpen(false);
          setEditingProduct(null);
        }}
        onSubmit={handleSaveProduct}
      />

      {/* Modal Catat Penjualan */}
      <SaleFormModal
        isOpen={saleModalOpen}
        products={products}
        preselectedProductId={salePreselectId}
        onClose={() => {
          setSaleModalOpen(false);
          setSalePreselectId(null);
        }}
        onSubmit={handleSaveSale}
      />

      {/* Modal Riwayat Penjualan */}
      <SalesHistoryModal
        isOpen={historyModalOpen}
        products={products}
        onClose={() => setHistoryModalOpen(false)}
      />
    </div>
  );
}
