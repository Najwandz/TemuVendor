document.addEventListener("DOMContentLoaded", async () => {
  const tamuSlider = document.getElementById("jumlah_tamu");
  const tamuLabel = document.getElementById("tamuLabel");
  const paguInput = document.getElementById("pagu_anggaran");
  const paguPreview = document.getElementById("paguPreview");
  const form = document.getElementById("plannerForm");
  const submitBtn = document.getElementById("submitBtn");
  const manualModeBtn = document.getElementById("manualModeBtn");
  const apiError = document.getElementById("apiError");

  const updatePagu = () => {
    const val = parseInt(paguInput.value || "0", 10);
    paguPreview.textContent = `${formatRupiah(val)} — Dijamin tidak melampaui pagu`;
  };
  tamuSlider.addEventListener("input", () => {
    tamuLabel.textContent = `${tamuSlider.value} Orang`;
  });
  paguInput.addEventListener("input", updatePagu);
  updatePagu();

  try {
    const cfg = await apiGet("/config");
    if (cfg.kota_list && cfg.kota_list.length) {
      document.getElementById("kota").innerHTML = cfg.kota_list
        .map((k) => `<option value="${k}" ${k === "Tasikmalaya" ? "selected" : ""}>${k}</option>`)
        .join("");
    }
    if (cfg.gaya_list && cfg.gaya_list.length) {
      document.getElementById("gaya_pernikahan").innerHTML = cfg.gaya_list
        .map((g) => `<option value="${g}">${g}</option>`)
        .join("");
    }
  } catch (err) {
    apiError.classList.remove("hidden");
    apiError.innerHTML = `<h3>Backend API Belum Aktif</h3><p>Pastikan server backend sudah dijalankan di terminal (<code>python app.py</code> pada folder <code>backend/</code> di port 5000).</p>`;
  }

  function collectPayload() {
    const checkedKat = Array.from(document.querySelectorAll('input[name="kategori"]:checked')).map(
      (el) => el.value
    );
    return {
      kota: document.getElementById("kota").value,
      jumlah_tamu: parseInt(tamuSlider.value, 10),
      pagu_anggaran: parseInt(paguInput.value, 10),
      gaya_pernikahan: document.getElementById("gaya_pernikahan").value,
      kategori: checkedKat,
    };
  }

  if (manualModeBtn) {
    manualModeBtn.addEventListener("click", () => {
      sessionStorage.setItem("temuvendor_payload", JSON.stringify(collectPayload()));
      window.location.href = "manual.html";
    });
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    apiError.classList.add("hidden");

    const payload = collectPayload();
    if (payload.kategori.length === 0) {
      apiError.classList.remove("hidden");
      apiError.innerHTML = "<p>Pilih minimal 1 kategori vendor pernikahan terlebih dahulu.</p>";
      return;
    }

    submitBtn.disabled = true;
    submitBtn.textContent = "Meracik 3 Paket AI...";

    try {
      const hasil = await apiPost("/rekomendasi", payload);
      sessionStorage.setItem("temuvendor_payload", JSON.stringify(payload));
      sessionStorage.setItem("temuvendor_hasil", JSON.stringify(hasil));
      window.location.href = "results.html";
    } catch (err) {
      apiError.classList.remove("hidden");
      apiError.innerHTML = `<h3>Gagal Memproses Rekomendasi</h3><p>${err.message}. Pastikan server backend (<code>http://127.0.0.1:5000</code>) sedang berjalan.</p>`;
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = "Racik 3 Paket Pernikahan Otomatis (AI) →";
    }
  });
});