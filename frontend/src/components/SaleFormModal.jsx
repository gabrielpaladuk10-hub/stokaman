import { useEffect, useState } from "react";
import { getTodayIso } from "../utils/format";

export default function SaleFormModal({
  isOpen,
  products,
  preselectedProductId,
  onClose,
  onSubmit,
}) {
  const [productId, setProductId] = useState("");
  const [tanggal, setTanggal] = useState(getTodayIso());
  const [jumlah, setJumlah] = useState("1");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!isOpen) return;
    const defaultId =
      preselectedProductId ||
      (products.length > 0 ? String(products[0].id) : "");
    setProductId(String(defaultId));
    setTanggal(getTodayIso());
    setJumlah("1");
    setError("");
    setSaving(false);
  }, [isOpen, products, preselectedProductId]);

  if (!isOpen) return null;

  const selectedProduct = products.find(
    (p) => String(p.id) === String(productId)
  );

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");

    if (!productId) {
      setError("Silakan pilih produk terlebih dahulu.");
      return;
    }
    const qty = Number(jumlah);
    if (!Number.isInteger(qty) || qty <= 0) {
      setError("Jumlah terjual harus berupa angka lebih dari 0.");
      return;
    }
    if (selectedProduct && qty > selectedProduct.stok) {
      setError(
        `Jumlah terjual melebihi stok tersedia (${selectedProduct.stok} unit).`
      );
      return;
    }
    if (!tanggal) {
      setError("Tanggal penjualan wajib diisi.");
      return;
    }

    setSaving(true);
    try {
      await onSubmit({
        product_id: Number(productId),
        tanggal,
        jumlah: qty,
      });
    } catch (err) {
      setError(err.message || "Gagal mencatat penjualan.");
      setSaving(false);
    }
  }

  return (
    <div className="backdrop" onClick={onClose}>
      <div
        className="modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="sale-modal-title"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="modal-header">
          <div>
            <h2 id="sale-modal-title" className="modal-title">
              Catat Penjualan
            </h2>
            <p className="modal-subtitle">
              Stok berkurang otomatis dan data tersimpan sebagai riwayat untuk AI.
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

        <form onSubmit={handleSubmit}>
          <div className="modal-body">
            <div className="form-grid">
              {error && <div className="form-error">{error}</div>}

              {products.length === 0 ? (
                <div className="field-hint">
                  Belum ada produk terdaftar. Tambahkan produk terlebih dahulu
                  sebelum mencatat penjualan.
                </div>
              ) : (
                <>
                  <div className="field">
                    <label htmlFor="sale-product">Pilih Produk</label>
                    <select
                      id="sale-product"
                      value={productId}
                      onChange={(e) => setProductId(e.target.value)}
                      required
                    >
                      {products.map((p) => (
                        <option key={p.id} value={p.id}>
                          {p.nama} (Stok: {p.stok} unit)
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="form-row-2">
                    <div className="field">
                      <label htmlFor="sale-date">Tanggal Penjualan</label>
                      <input
                        id="sale-date"
                        type="date"
                        value={tanggal}
                        onChange={(e) => setTanggal(e.target.value)}
                        required
                      />
                    </div>

                    <div className="field">
                      <label htmlFor="sale-qty">Jumlah Terjual</label>
                      <input
                        id="sale-qty"
                        type="number"
                        min="1"
                        max={selectedProduct ? selectedProduct.stok : undefined}
                        step="1"
                        value={jumlah}
                        onChange={(e) => setJumlah(e.target.value)}
                        required
                      />
                    </div>
                  </div>

                  {selectedProduct && (
                    <div className="field-hint">
                      Stok saat ini:{" "}
                      <strong>{selectedProduct.stok} unit</strong>. Setelah
                      dicatat:{" "}
                      <strong>
                        {Math.max(
                          0,
                          selectedProduct.stok - (Number(jumlah) || 0)
                        )}{" "}
                        unit
                      </strong>
                      .
                    </div>
                  )}
                </>
              )}
            </div>
          </div>

          <div className="modal-footer">
            <button
              type="button"
              className="btn btn-secondary"
              onClick={onClose}
              disabled={saving}
            >
              Batal
            </button>
            <button
              type="submit"
              className="btn btn-primary"
              disabled={saving || products.length === 0}
            >
              {saving ? "Menyimpan..." : "Simpan Penjualan"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
