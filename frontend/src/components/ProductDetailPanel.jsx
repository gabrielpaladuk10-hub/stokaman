import { useEffect, useState } from "react";
import { formatRupiah, formatSisaHari, formatTanggal } from "../utils/format";

function RiskBadge({ risk }) {
    const cls =
        risk === "Tinggi"
            ? "badge-high"
            : risk === "Sedang"
                ? "badge-med"
                : "badge-low";
    return <span className={`badge ${cls}`}>{risk}</span>;
}

export default function ProductDetailPanel({
    product,
    onClose,
    onEdit,
    onDelete,
    onQuickSale,
}) {
    const [confirmDelete, setConfirmDelete] = useState(false);
    const [deleting, setDeleting] = useState(false);
    const [deleteError, setDeleteError] = useState("");

    useEffect(() => {
        setConfirmDelete(false);
        setDeleting(false);
        setDeleteError("");
    }, [product?.id]);

    if (!product) return null;

    const rec = product.rekomendasi || {};
    const isDiscount = rec.jenis_rekomendasi === "diskon";
    const isNonDiscountWarn =
        rec.jenis_rekomendasi === "non_diskon" ||
        rec.jenis_rekomendasi === "kedaluwarsa";

    async function handleConfirmDelete() {
        setDeleting(true);
        setDeleteError("");
        try {
            await onDelete(product.id);
        } catch (err) {
            setDeleteError(err.message || "Gagal menghapus produk.");
            setDeleting(false);
        }
    }

    return (
        <div className="backdrop backdrop-drawer" onClick={onClose}>
            <aside
                className="drawer"
                role="dialog"
                aria-modal="true"
                aria-labelledby="detail-panel-title"
                onClick={(e) => e.stopPropagation()}
            >
                <div className="modal-header">
                    <div>
                        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                            <h2 id="detail-panel-title" className="modal-title">
                                {product.nama}
                            </h2>
                            <RiskBadge risk={product.tingkat_risiko} />
                        </div>
                        <p className="modal-subtitle">
                            {product.kategori} • {product.sumber_data_label}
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
                    {/* Informasi Produk */}
                    <div className="detail-section">
                        <h3 className="section-heading">Informasi Produk</h3>
                        <div className="kv-grid">
                            <div className="kv-item">
                                <div className="kv-label">Stok Tersedia</div>
                                <div className="kv-value">{product.stok} unit</div>
                            </div>
                            <div className="kv-item">
                                <div className="kv-label">Sisa Waktu Kedaluwarsa</div>
                                <div className="kv-value">
                                    {formatSisaHari(product.sisa_hari)}
                                </div>
                            </div>
                            <div className="kv-item">
                                <div className="kv-label">Tanggal Kedaluwarsa</div>
                                <div className="kv-value">
                                    {formatTanggal(product.tanggal_kedaluwarsa)}
                                </div>
                            </div>
                            <div className="kv-item">
                                <div className="kv-label">Harga Normal / Modal</div>
                                <div className="kv-value">
                                    {formatRupiah(product.harga_jual)}{" "}
                                    <span
                                        style={{
                                            fontSize: 12,
                                            fontWeight: 500,
                                            color: "var(--text-muted)",
                                        }}
                                    >
                                        (Modal {formatRupiah(product.harga_modal)})
                                    </span>
                                </div>
                            </div>
                        </div>

                        {deleteError && (
                            <div className="form-error" style={{ marginTop: 12 }}>
                                {deleteError}
                            </div>
                        )}

                        <div className="detail-actions">
                            <button
                                type="button"
                                className="btn btn-secondary btn-sm"
                                onClick={() => onQuickSale(product.id)}
                                disabled={product.stok <= 0}
                            >
                                Catat Penjualan
                            </button>
                            <button
                                type="button"
                                className="btn btn-secondary btn-sm"
                                onClick={() => onEdit(product)}
                            >
                                Edit Produk
                            </button>
                            {!confirmDelete ? (
                                <button
                                    type="button"
                                    className="btn btn-danger-outline btn-sm"
                                    onClick={() => setConfirmDelete(true)}
                                >
                                    Hapus
                                </button>
                            ) : (
                                <>
                                    <button
                                        type="button"
                                        className="btn btn-danger-outline btn-sm"
                                        onClick={handleConfirmDelete}
                                        disabled={deleting}
                                    >
                                        {deleting ? "Menghapus..." : "Konfirmasi Hapus"}
                                    </button>
                                    <button
                                        type="button"
                                        className="btn btn-ghost btn-sm"
                                        onClick={() => setConfirmDelete(false)}
                                        disabled={deleting}
                                    >
                                        Batal
                                    </button>
                                </>
                            )}
                        </div>
                    </div>

                    {/* Hasil Analisis AI */}
                    <div className="detail-section">
                        <h3 className="section-heading">
                            Analisis AI (Random Forest Regressor)
                        </h3>
                        <div className="kv-grid">
                            <div className="kv-item">
                                <div className="kv-label">Prediksi Penjualan AI</div>
                                <div className="kv-value">
                                    {product.prediksi_penjualan} unit
                                </div>
                            </div>
                            <div className="kv-item">
                                <div className="kv-label">Estimasi Stok Tersisa</div>
                                <div className="kv-value">
                                    {product.estimasi_stok_tersisa} unit
                                </div>
                            </div>
                            <div className="kv-item">
                                <div className="kv-label">Rata-rata Penjualan Harian</div>
                                <div className="kv-value">
                                    {product.rata_penjualan_harian} unit/hari
                                </div>
                            </div>
                            <div className="kv-item">
                                <div className="kv-label">Tingkat Risiko</div>
                                <div className="kv-value">
                                    <RiskBadge risk={product.tingkat_risiko} />
                                </div>
                            </div>
                        </div>
                    </div>

                    {/* Rekomendasi AI */}
                    <div className="detail-section">
                        <h3 className="section-heading">Rekomendasi Tindakan & Harga</h3>

                        <div
                            className={`rec-box ${rec.jenis_rekomendasi === "kedaluwarsa"
                                    ? "danger"
                                    : isNonDiscountWarn
                                        ? "warn"
                                        : ""
                                }`}
                        >
                            <h4 className="rec-title">{rec.judul_rekomendasi}</h4>
                            <p className="rec-summary">{rec.ringkasan}</p>
                        </div>

                        {isDiscount && (
                            <ul className="breakdown-list">
                                <li>
                                    <span>Diskon yang disarankan</span>
                                    <strong>{rec.persentase_diskon}%</strong>
                                </li>
                                <li>
                                    <span>Harga jual normal</span>
                                    <span>{formatRupiah(rec.harga_normal)}</span>
                                </li>
                                <li>
                                    <span>Potongan harga</span>
                                    <span>-{formatRupiah(rec.nominal_diskon)}</span>
                                </li>
                                <li className="highlight">
                                    <span>Harga setelah diskon</span>
                                    <span>{formatRupiah(rec.harga_setelah_diskon)}</span>
                                </li>
                                <li>
                                    <span>Harga modal per unit</span>
                                    <span>{formatRupiah(rec.harga_modal)}</span>
                                </li>
                                <li className="highlight">
                                    <span>Estimasi keuntungan per unit</span>
                                    <span>{formatRupiah(rec.estimasi_keuntungan_unit)}</span>
                                </li>
                            </ul>
                        )}

                        {Array.isArray(rec.alternatif_tindakan) &&
                            rec.alternatif_tindakan.length > 0 && (
                                <>
                                    <div
                                        style={{
                                            marginTop: 12,
                                            fontSize: 13,
                                            fontWeight: 600,
                                            color: "var(--text-secondary)",
                                        }}
                                    >
                                        Langkah yang disarankan:
                                    </div>
                                    <ul className="action-list">
                                        {rec.alternatif_tindakan.map((step, idx) => (
                                            <li key={idx}>{step}</li>
                                        ))}
                                    </ul>
                                </>
                            )}

                        {Array.isArray(rec.opsi_dibandingkan) &&
                            rec.opsi_dibandingkan.length > 1 && (
                                <div style={{ marginTop: 14 }}>
                                    <div
                                        style={{
                                            fontSize: 12.5,
                                            fontWeight: 600,
                                            color: "var(--text-muted)",
                                        }}
                                    >
                                        Perbandingan Alternatif Diskon (Simulasi Optimasi):
                                    </div>
                                    <table className="compare-table">
                                        <thead>
                                            <tr>
                                                <th>Diskon</th>
                                                <th>Harga Jual</th>
                                                <th>Profit/Unit</th>
                                                <th>Est. Terjual</th>
                                            </tr>
                                        </thead>
                                        <tbody>
                                            {rec.opsi_dibandingkan.map((opt) => (
                                                <tr
                                                    key={opt.persentase_diskon}
                                                    style={
                                                        opt.persentase_diskon === rec.persentase_diskon
                                                            ? {
                                                                background: "var(--accent-soft)",
                                                                fontWeight: 600,
                                                            }
                                                            : undefined
                                                    }
                                                >
                                                    <td>{opt.persentase_diskon}%</td>
                                                    <td>{formatRupiah(opt.harga_setelah_diskon)}</td>
                                                    <td>{formatRupiah(opt.estimasi_keuntungan_unit)}</td>
                                                    <td>{opt.simulasi_terjual} unit</td>
                                                </tr>
                                            ))}
                                        </tbody>
                                    </table>
                                </div>
                            )}

                        <div className="sim-note">
                            Rekomendasi ini hanya berupa saran berbasis simulasi optimasi
                            (batas keuntungan minimum{" "}
                            {formatRupiah(rec.batas_keuntungan_minimum || 0)}/unit) dan tidak
                            mengubah harga produk secara otomatis.
                        </div>
                    </div>
                </div>
            </aside>
        </div>
    );
}
