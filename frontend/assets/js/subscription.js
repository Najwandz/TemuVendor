/**
 * Mengelola status Login (Customer / Vendor) dan gerbang Trial 1 Hari:
 * - Belum login -> diarahkan ke login.html
 * - Customer dalam masa Trial 1 Hari -> boleh masuk + tampilkan sisa waktu trial & tombol demo expired
 * - Customer setelah Trial 1 Hari habis -> WAJIB BERLANGGANAN (biaya dummy, klik bayar tetap TIDAK bisa masuk)
 * - Vendor -> bebas masuk & tersedia tautan ke Portal Jual Vendor
 */
function getStoredUser() {
  try {
    return JSON.parse(localStorage.getItem("temuvendor_user") || "null");
  } catch (_) {
    return null;
  }
}

function saveStoredUser(user) {
  localStorage.setItem("temuvendor_user", JSON.stringify(user));
}

function logoutUser() {
  localStorage.removeItem("temuvendor_user");
  window.location.href = "login.html";
}

function renderAuthNav() {
  const nav = document.querySelector(".nav-links");
  if (!nav) return;
  const oldPill = nav.querySelector(".free-pill");
  const user = getStoredUser();

  if (user) {
    const labelRole = user.role === "vendor" ? "Vendor" : "Customer";
    const vendorLink =
      user.role === "vendor" && !nav.querySelector('a[href="vendor_dashboard.html"]')
        ? `<a href="vendor_dashboard.html">Portal Jual Vendor</a>`
        : "";
    if (vendorLink && oldPill) {
      oldPill.insertAdjacentHTML("beforebegin", vendorLink);
    }
    if (oldPill) {
      oldPill.outerHTML = `<span class="user-chip">${user.nama} (${labelRole}) <a class="logout-link" onclick="logoutUser()">Keluar</a></span>`;
    }
  } else if (oldPill) {
    oldPill.outerHTML = `<a href="login.html" class="free-pill" style="text-decoration:none;">Login / Daftar</a>`;
  }
}

function formatRemaining(sec) {
  const h = Math.floor(sec / 3600);
  const m = Math.floor((sec % 3600) / 60);
  return `${h} jam ${m} menit`;
}

async function initDummySubscriptionGate(pageLabel) {
  renderAuthNav();
  const mainEl = document.querySelector("main.main-wrap");
  if (!mainEl) return;

  const localUser = getStoredUser();

  // 1. Wajib Login terlebih dahulu sebelum melihat halaman
  if (!localUser) {
    mainEl.classList.add("paywall-blur");
    const overlay = document.createElement("div");
    overlay.className = "paywall-overlay";
    overlay.innerHTML = `
      <div class="paywall-modal" role="dialog" aria-modal="true">
        <span class="paywall-badge">AKSES TERBATAS • WAJIB LOGIN</span>
        <h2>Masuk untuk Melihat ${pageLabel}</h2>
        <p class="paywall-desc">
          Silakan login sebagai <strong>Customer</strong> (gratis <strong>Trial 1 Hari</strong> untuk pengguna baru) atau sebagai <strong>Vendor Pernikahan</strong> untuk menjual paket Anda.
        </p>
        <div class="paywall-footer">
          <a href="login.html" class="btn-primary" style="text-decoration:none; text-align:center;">Login / Daftar Akun →</a>
          <a href="index.html" class="paywall-cancel">← Kembali ke Halaman Utama</a>
        </div>
      </div>
    `;
    document.body.appendChild(overlay);
    return;
  }

  // 2. Sinkronkan status trial terbaru dari Backend
  let user = localUser;
  try {
    const res = await apiGet(`/auth/status/${localUser.user_id}`);
    if (res.sukses && res.user) {
      user = res.user;
      saveStoredUser(user);
    }
  } catch (_) {}

  // 3. Jika Vendor -> bebas akses
  if (user.role === "vendor") return;

  // 4. Jika Customer dan Trial 1 Hari masih aktif -> izinkan masuk + tampilkan bar sisa trial
  if (user.can_access && user.trial_active) {
    const bar = document.createElement("div");
    bar.className = "trial-bar";
    bar.innerHTML = `
      <span>⏳ Masa <strong>Trial 1 Hari</strong> Aktif — Sisa waktu: <strong>${formatRemaining(user.remaining_seconds)}</strong> (Setelah habis, wajib berlangganan)</span>
      <button type="button" id="simExpireTrialBtn" class="trial-demo-btn">Simulasikan Trial Habis (Demo)</button>
    `;
    mainEl.prepend(bar);

    document.getElementById("simExpireTrialBtn").addEventListener("click", async () => {
      try {
        const expRes = await apiPost(`/auth/demo-expire-trial/${user.user_id}`, {});
        if (expRes.sukses && expRes.user) {
          saveStoredUser(expRes.user);
          window.location.reload();
        }
      } catch (err) {
        alert("Gagal mensimulasikan akhir trial: " + err.message);
      }
    });
    return;
  }

  // 5. Jika Trial 1 Hari SUDAH HABIS -> KUNCI TOTAL (Biaya Langganan Dummy, TIDAK BISA MASUK)
  mainEl.classList.add("paywall-blur");
  const overlay = document.createElement("div");
  overlay.className = "paywall-overlay";
  overlay.innerHTML = `
    <div class="paywall-modal" role="dialog" aria-modal="true">
      <span class="paywall-badge" style="background:#FFE4E6; color:#9B1C1C;">TRIAL 1 HARI BERAKHIR • WAJIB BERLANGGANAN</span>
      <h2>Berlangganan untuk Melihat ${pageLabel}</h2>
      <p class="paywall-desc">
        Masa <strong>Trial 1 Hari</strong> akun <strong>${user.email}</strong> telah berakhir. Pilih paket langganan di bawah ini untuk melanjutkan akses:
      </p>
      <div id="dummyLockedMsg" class="paywall-locked-msg hidden"></div>
      <div class="plan-list">
        <label class="plan-option active">
          <div style="display:flex; align-items:flex-start;">
            <input type="radio" name="dummyPlan" value="Paket 7 Hari (Rp 15.000)" checked>
            <div>
              <div class="plan-title">Paket Akses 7 Hari (Dummy)</div>
              <div class="plan-sub">Buka 3 Paket AI + Pilih Manual + Kontak WA &amp; IG</div>
            </div>
          </div>
          <div class="plan-price">Rp 15.000</div>
        </label>
        <label class="plan-option">
          <div style="display:flex; align-items:flex-start;">
            <input type="radio" name="dummyPlan" value="Paket Bulanan (Rp 29.000/bln)">
            <div>
              <div class="plan-title">Paket Langganan Bulanan (Dummy)</div>
              <div class="plan-sub">Akses penuh tanpa batas + perbandingan vendor lintas kota</div>
            </div>
          </div>
          <div class="plan-price">Rp 29.000/bln</div>
        </label>
      </div>
      <div class="paywall-footer">
        <button type="button" id="payDummyLockedBtn" class="btn-primary">
          Bayar &amp; Aktifkan Langganan (Dummy) →
        </button>
        <a href="index.html" class="paywall-cancel">← Kembali ke Halaman Utama</a>
      </div>
    </div>
  `;
  document.body.appendChild(overlay);

  const options = overlay.querySelectorAll(".plan-option");
  options.forEach((opt) => {
    opt.addEventListener("click", () => {
      options.forEach((o) => o.classList.remove("active"));
      opt.classList.add("active");
    });
  });

  // Sengaja TIDAK membuka blur/akses karena pembayaran masih dummy
  document.getElementById("payDummyLockedBtn").addEventListener("click", async () => {
    const msgEl = document.getElementById("dummyLockedMsg");
    msgEl.classList.remove("hidden");
    try {
      await apiPost("/subscription/dummy-pay", { user_id: user.user_id });
    } catch (err) {
      msgEl.textContent = "⛔ " + err.message;
    }
  });
}

document.addEventListener("DOMContentLoaded", renderAuthNav);