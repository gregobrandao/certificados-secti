// Tema (claro/escuro)
const root = document.documentElement;
const savedTheme = localStorage.getItem("theme");
if (savedTheme) root.setAttribute("data-theme", savedTheme);

const themeBtn = document.getElementById("themeBtn");
if (themeBtn) {
  themeBtn.addEventListener("click", () => {
    const current = root.getAttribute("data-theme") || "light";
    const next = current === "dark" ? "light" : "dark";
    root.setAttribute("data-theme", next);
    localStorage.setItem("theme", next);
    showToast("Tema", next === "dark" ? "Modo escuro ativado." : "Modo claro ativado.");
  });
}

// Busca/filtragem de cards
const searchInput = document.getElementById("searchInput");
const appsGrid = document.getElementById("appsGrid");
const cards = appsGrid ? Array.from(appsGrid.querySelectorAll(".card")) : [];

if (searchInput && appsGrid) {
  searchInput.addEventListener("input", () => {
    const q = (searchInput.value || "").trim().toLowerCase();
    cards.forEach(card => {
      const title = (card.dataset.title || "").toLowerCase();
      const subtitle = (card.dataset.subtitle || "").toLowerCase();
      const match = title.includes(q) || subtitle.includes(q);
      card.style.display = match ? "flex" : "none";
    });
  });
}

// Modal certificados
const certModal = document.getElementById("certModal");

function openCertModal(){
  if (!certModal) return;
  certModal.style.display = "flex";
  const cpfEl = document.getElementById("cpf");
  setTimeout(() => cpfEl && cpfEl.focus(), 50);
}
function closeCertModal(){
  if (!certModal) return;
  certModal.style.display = "none";
}

window.openCertModal = openCertModal;
window.closeCertModal = closeCertModal;

if (certModal) {
  certModal.addEventListener("click", (e) => {
    if (e.target === certModal) closeCertModal();
  });
}

document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && certModal && certModal.style.display === "flex") {
    closeCertModal();
  }
});

// Máscara simples de CPF (frontend)
const cpfInput = document.getElementById("cpf");
if (cpfInput) {
  cpfInput.addEventListener("input", () => {
    let v = cpfInput.value.replace(/\D/g, "").slice(0, 11);
    v = v.replace(/(\d{3})(\d)/, "$1.$2")
         .replace(/(\d{3})(\d)/, "$1.$2")
         .replace(/(\d{3})(\d{1,2})$/, "$1-$2");
    cpfInput.value = v;
  });
}

// Toast
const toast = document.getElementById("toast");
const toastTitle = document.getElementById("toastTitle");
const toastMsg = document.getElementById("toastMsg");
let toastTimer = null;

function showToast(title, msg){
  if (!toast || !toastTitle || !toastMsg) return;
  toastTitle.textContent = title;
  toastMsg.textContent = msg;
  toast.style.display = "block";
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => {
    toast.style.display = "none";
  }, 3200);
}

window.showToast = showToast;

// Perfil (placeholder)
const profileBtn = document.getElementById("profileBtn");
if (profileBtn) {
  profileBtn.addEventListener("click", () => {
    showToast("Acesso", "Integre com SSO/conta institucional, se necessário.");
  });
}
