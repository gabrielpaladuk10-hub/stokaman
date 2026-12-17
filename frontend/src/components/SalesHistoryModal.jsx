import { useEffect, useState } from "react";
import { fetchSales } from "../api";
import { formatTanggal } from "../utils/format";

export default function SalesHistoryModal({ isOpen, products, onClose }) {
  const [sales, setSales] = useState([]);
  const [filterProductId, setFilterProductId] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!isOpen) return;
    let cancelled = false;

    async function load() {
      setLoading(true);
      setError("");
      try {
        const res = await fetchSales(filterProductId || null);
        if (!cancelled) {
          setSales(res.sales || []);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.message || "Gagal memuat riwayat penjualan.");
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    load();
    return () => {
      cancelled = true;
    };
  }, [isOpen, filterProductId]);

  if (!isOpen) return null;

  return (
    <div className="backdrop" onClick={onClose}>
      <div
        className="modal modal-wide"
        role="dialog"
        aria-modal="true"
        aria-labelledby="history-modal-title"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="modal-header">
          <div>
            <h2 id="history-modal-title" className="modal-title">
              Riwayat Penjualan
            </h2>
            <p className="modal-subtitle">
              Data historis per produk dan tanggal yang menjadi dasar pelatihan
              Random Forest.
            </p>
          </div>
          <button
            type="button"
            className="close-btn"
            onClick={onClose}
            aria-label="Tutup"
          >
            ×
          </button>
        </div>

        <div className="modal-body">
          <div className="field" style={{ marginBottom: 14 }}>
            <label htmlFor="history-filter">Filter Berdasarkan Produk</label>
            <select
              id="history-filter"
              value={filterProductId}
              onChange={(e) => setFilterProductId(e.target.value)}
            >
              <option value="">Semua Produk</option>
              {products.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.nama}
                </option>
              ))}
            </select>
          </div>

          {error && <div className="form-error">{error}</div>}

          {loading ? (
            <div className="empty-state">Memuat riwayat penjualan...</div>
          ) : sales.length === 0 ? (
            <div className="empty-state">Belum ada catatan penjualan.</div>
          ) : (
            <div className="table-wrap" style={{ border: "1px solid var(--border)", borderRadius: 8 }}>
              <table className="product-table">
                <thead>
                  <tr>
                    <th>Nama Produk</th>
                    <th>Tanggal</th>
                    <th>Jumlah Terjual</th>
                    <th>Sumber</th>
                  </tr>
                </thead>
                <tbody>
                  {sales.map((item) => (
                    <tr key={item.id}>
                      <td>
                        <div className="product-name">{item.nama_produk}</div>
                      </td>
                      <td>{formatTanggal(item.tanggal)}</td>
                      <td>
                        <strong>{item.jumlah} unit</strong>
                      </td>
                      <td>
                        <span
                          className={`badge ${
                            item.is_simulated ? "badge-neutral" : "badge-low"
                          }`}
                        >
                          {item.is_simulated ? "Simulasi" : "Aktual"}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <div className="modal-footer">
          <button
            type="button"
            className="btn btn-secondary"
            onClick={onClose}
          >
            Tutup
          </button>
        </div>
      </div>
    </div>
  );
}
