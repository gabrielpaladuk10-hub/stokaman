import { useEffect, useState } from "react";
import { PRODUCT_CATEGORIES, formatRupiah, getTodayIso } from "../utils/format";

export default function ProductFormModal({
  isOpen,
  initialProduct,
  onClose,
  onSubmit,
}) {
  const isEdit = Boolean(initialProduct);

  const [nama, setNama] = useState("");
  const [kategori, setKategori] = useState(PRODUCT_CATEGORIES[0]);
  const [stok, setStok] = useState("");
  const [hargaJual, setHargaJual] = useState("");
  const [hargaModal, setHargaModal] = useState("");
  const [tanggalKedaluwarsa, setTanggalKedaluwarsa] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!isOpen) return;
    if (initialProduct) {
      setNama(initialProduct.nama || "");
      setKategori(initialProduct.kategori || PRODUCT_CATEGORIES[0]);
      setStok(String(initialProduct.stok ?? ""));
      setHargaJual(String(initialProduct.harga_jual ?? ""));
      setHargaModal(String(initialProduct.harga_modal ?? ""));
      setTanggalKedaluwarsa(initialProduct.tanggal_kedaluwarsa || getTodayIso());
    } else {
      setNama("");
      setKategori(PRODUCT_CATEGORIES[0]);
      setStok("");
      setHargaJual("");
      setHargaModal("");
      setTanggalKedaluwarsa("");
    }
    setError("");
    setSaving(false);
  }, [isOpen, initialProduct]);

  if (!isOpen) return null;

  const marginPreview =
    hargaJual !== "" && hargaModal !== ""
      ? Number(hargaJual) - Number(hargaModal)
      : null;

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");

    if (!nama.trim()) {
      setError("Nama produk wajib diisi.");
      return;
    }
    if (stok === "" || Number(stok) < 0) {
      setError("Jumlah stok harus 0 atau lebih.");
      return;
    }
    if (hargaJual === "" || Number(hargaJual) < 0) {
      setError("Harga jual per unit tidak valid.");
      return;
    }
    if (hargaModal === "" || Number(hargaModal) < 0) {
      setError("Harga modal per unit tidak valid.");
      return;
    }
    if (!tanggalKedaluwarsa) {
      setError("Tanggal kedaluwarsa wajib diisi.");
      return;
    }

    setSaving(true);
    try {
      await onSubmit({
        nama: nama.trim(),
        kategori,
        stok: Number(stok),
        harga_jual: Number(hargaJual),
        harga_modal: Number(hargaModal),
        tanggal_kedaluwarsa: tanggalKedaluwarsa,
      });
    } catch (err) {
      setError(err.message || "Gagal menyimpan produk.");
      setSaving(false);
    }
  }

  return (
    <div className="backdrop" onClick={onClose}>
      <div
        className="modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="product-modal-title"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="modal-header">
          <div>
            <h2 id="product-modal-title" className="modal-title">
              {isEdit ? "Edit Produk" : "Tambah Produk Baru"}
            </h2>
            <p className="modal-subtitle">
              {isEdit
                ? "Perbarui informasi stok, harga, atau tanggal kedaluwarsa."
                : "Masukkan informasi produk untuk mulai dipantau oleh AI."}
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

              <div className="field">
                <label htmlFor="prod-nama">Nama Produk</label>
                <input
                  id="prod-nama"
                  type="text"
                  placeholder="Contoh: Roti Cokelat"
                  value={nama}
                  onChange={(e) => setNama(e.target.value)}
                  required
                />
              </div>

              <div className="form-row-2">
                <div className="field">
                  <label htmlFor="prod-kategori">Kategori Produk</label>
                  <select
                    id="prod-kategori"
                    value={kategori}
                    onChange={(e) => setKategori(e.target.value)}
                  >
                    {PRODUCT_CATEGORIES.map((cat) => (
                      <option key={cat} value={cat}>
                        {cat}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="field">
                  <label htmlFor="prod-stok">Jumlah Stok Saat Ini</label>
                  <input
                    id="prod-stok"
                    type="number"
                    min="0"
                    step="1"
                    placeholder="50"
                    value={stok}
                    onChange={(e) => setStok(e.target.value)}
                    required
                  />
                </div>
              </div>

              <div className="form-row-2">
                <div className="field">
                  <label htmlFor="prod-harga-jual">Harga Jual per Unit (Rp)</label>
                  <input
                    id="prod-harga-jual"
                    type="number"
                    min="0"
                    step="100"
                    placeholder="10000"
                    value={hargaJual}
                    onChange={(e) => setHargaJual(e.target.value)}
                    required
                  />
                </div>

                <div className="field">
                  <label htmlFor="prod-harga-modal">
                    Harga Modal per Unit (Rp)
                  </label>
                  <input
                    id="prod-harga-modal"
                    type="number"
                    min="0"
                    step="100"
                    placeholder="6000"
                    value={hargaModal}
                    onChange={(e) => setHargaModal(e.target.value)}
                    required
                  />
                </div>
              </div>

              {marginPreview !== null && (
                <div className="field-hint">
                  Margin normal per unit:{" "}
                  <strong>{formatRupiah(marginPreview)}</strong>
                </div>
              )}

              <div className="field">
                <label htmlFor="prod-expiry">Tanggal Kedaluwarsa</label>
                <input
                  id="prod-expiry"
                  type="date"
                  value={tanggalKedaluwarsa}
                  onChange={(e) => setTanggalKedaluwarsa(e.target.value)}
                  required
                />
              </div>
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
            <button type="submit" className="btn btn-primary" disabled={saving}>
              {saving
                ? "Menyimpan..."
                : isEdit
                ? "Simpan Perubahan"
                : "Simpan Produk"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
