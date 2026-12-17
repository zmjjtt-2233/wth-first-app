/* 轻量提示条 */
export function toast(message, type = "info", duration = 2800) {
  const root = document.getElementById("toast-root");
  if (!root) return;
  const el = document.createElement("div");
  el.className = `toast${type === "error" ? " toast-error" : type === "success" ? " toast-success" : ""}`;
  el.textContent = String(message);
  root.append(el);
  setTimeout(() => {
    el.style.opacity = "0";
    el.style.transition = "opacity 0.2s ease";
    setTimeout(() => el.remove(), 220);
  }, duration);
}
