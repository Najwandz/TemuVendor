document.addEventListener("DOMContentLoaded", () => {
  const user = getStoredUser();
  if (!user || user.role !== "vendor") {
    alert("Halaman ini khusus akun Vendor Pernikahan. Silakan login sebagai Vendor.");
    window.location.href = "login.html";
    return;
  }

  const form = document.getElementById("vendorListingForm");
  const listEl = document.getElementById("myListings");
  const okBox = document.getElementById("vendorSuccess");
  const errBox = document.getElementById("vendorError");

  async function loadMyListings() {
    try {
      const data = await apiGet(`/vendor/listings?owner_user_id=${user.user_id}`);
      if (!data.vendors.length) {
        listEl.innerHTML = `<li><small>Belum ada paket yang Anda tayangkan. Isi formulir di sebelah kiri untuk mulai menjual jasa pernikahan Anda.</small></li>`;
        return;
      }
      listEl.innerHTML = data.vendors
        .map(
          (v) => `
          <li>
            <div>
              <span class="v-kat">${v.kategori} • ${v.kota} • Klaster: ${v.klaster_harga}</span>
              <strong>${v.nama_vendor}</strong>
              <small>${v.spesifikasi} (Maks ${v.kapasitas_maks} org • ${v.gaya_pernikahan})</small>
              ${renderVendorContacts(v)}
            </div>
            <span class="v-harga">${formatRupiah(v.harga)}</span>
          </li>`
        )
        .join("");
    } catch (err) {
      errBox.classList.remove("hidden");
      errBox.innerHTML = `<p>${err.message}</p>`;
    }
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    okBox.classList.add("hidden");
    errBox.classList.add("hidden");
    try {
      const res = await apiPost("/vendor/listings", {
        owner_user_id: user.user_id,
        nama_vendor: document.getElementById("vNama").value,
        kategori: document.getElementById("vKategori").value,
        kota: document.getElementById("vKota").value,
        gaya_pernikahan: document.getElementById("vGaya").value,
        kapasitas_maks: parseInt(document.getElementById("vKapasitas").value, 10),
        harga: parseInt(document.getElementById("vHarga").value, 10),
        spesifikasi: document.getElementById("vSpek").value,
        whatsapp: document.getElementById("vWa").value,
        instagram: document.getElementById("vIg").value,
      });
      okBox.classList.remove("hidden");
      okBox.innerHTML = `<strong>✓ Berhasil!</strong> ${res.pesan} (Kode: <code>${res.kode_vendor}</code>)`;
      form.reset();
      loadMyListings();
    } catch (err) {
      errBox.classList.remove("hidden");
      errBox.innerHTML = `<p>${err.message}</p>`;
    }
  });

  loadMyListings();
});