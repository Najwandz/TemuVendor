document.addEventListener("DOMContentLoaded", () => {
  const tabLogin = document.getElementById("tabLogin");
  const tabRegister = document.getElementById("tabRegister");
  const loginForm = document.getElementById("loginForm");
  const registerForm = document.getElementById("registerForm");
  const alertBox = document.getElementById("authAlert");

  function showErr(msg) {
    alertBox.classList.remove("hidden");
    alertBox.innerHTML = `<p><strong>Gagal:</strong> ${msg}</p>`;
  }

  tabLogin.addEventListener("click", () => {
    tabLogin.classList.add("active");
    tabRegister.classList.remove("active");
    loginForm.classList.remove("hidden");
    registerForm.classList.add("hidden");
    alertBox.classList.add("hidden");
  });

  tabRegister.addEventListener("click", () => {
    tabRegister.classList.add("active");
    tabLogin.classList.remove("active");
    registerForm.classList.remove("hidden");
    loginForm.classList.add("hidden");
    alertBox.classList.add("hidden");
  });

  function redirectAfterAuth(user) {
    saveStoredUser(user);
    if (user.role === "vendor") {
      window.location.href = "vendor_dashboard.html";
    } else {
      window.location.href = "index.html";
    }
  }

  loginForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    alertBox.classList.add("hidden");
    try {
      const res = await apiPost("/auth/login", {
        email: document.getElementById("loginEmail").value,
        password: document.getElementById("loginPassword").value,
      });
      redirectAfterAuth(res.user);
    } catch (err) {
      showErr(err.message);
    }
  });

  registerForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    alertBox.classList.add("hidden");
    try {
      const res = await apiPost("/auth/register", {
        role: document.getElementById("regRole").value,
        nama: document.getElementById("regNama").value,
        email: document.getElementById("regEmail").value,
        password: document.getElementById("regPassword").value,
      });
      redirectAfterAuth(res.user);
    } catch (err) {
      showErr(err.message);
    }
  });
});