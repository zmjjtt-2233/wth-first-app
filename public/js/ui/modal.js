/* 弹窗：支持堆叠、Esc 关闭、点击遮罩关闭 */
const stack = [];

function normalizeNode(content) {
  if (content instanceof Node) return content;
  const wrapper = document.createElement("div");
  wrapper.innerHTML = content == null ? "" : String(content);
  return wrapper;
}

export function isModalOpen() {
  return stack.length > 0;
}

export function closeModal() {
  const top = stack[stack.length - 1];
  if (top) top.close();
}

export function openModal({
  title = "",
  body = "",
  footer = null,
  size = "md",
  dismissible = true,
  onClose = null,
} = {}) {
  const overlay = document.createElement("div");
  overlay.className = "modal-overlay";
  const modal = document.createElement("div");
  modal.className = `modal${size === "lg" ? " modal-lg" : size === "sm" ? " modal-sm" : ""}`;
  modal.setAttribute("role", "dialog");
  modal.setAttribute("aria-modal", "true");

  if (title) {
    const header = document.createElement("div");
    header.className = "modal-header";
    const h = document.createElement("h3");
    h.className = "modal-title";
    h.textContent = title;
    const closeBtn = document.createElement("button");
    closeBtn.className = "modal-close";
    closeBtn.type = "button";
    closeBtn.setAttribute("aria-label", "关闭");
    closeBtn.textContent = "×";
    closeBtn.addEventListener("click", () => controller.close());
    header.append(h, closeBtn);
    modal.append(header);
  }

  const bodyEl = document.createElement("div");
  bodyEl.className = "modal-body";
  if (body instanceof Node) bodyEl.append(body);
  else bodyEl.innerHTML = body == null ? "" : String(body);
  modal.append(bodyEl);

  let footerEl = null;
  if (footer) {
    footerEl = document.createElement("div");
    footerEl.className = "modal-footer";
    if (footer instanceof Node) footerEl.append(footer);
    else footerEl.innerHTML = String(footer);
    modal.append(footerEl);
  }

  overlay.append(modal);

  let closed = false;
  const controller = {
    overlay,
    modal,
    bodyEl,
    footerEl,
    dismissible,
    close() {
      if (closed) return;
      closed = true;
      const idx = stack.indexOf(controller);
      if (idx >= 0) stack.splice(idx, 1);
      overlay.remove();
      if (stack.length === 0) document.body.classList.remove("modal-open");
      if (typeof onClose === "function") onClose();
    },
  };

  overlay.addEventListener("mousedown", (event) => {
    if (event.target === overlay && controller.dismissible) controller.close();
  });

  stack.push(controller);
  document.body.classList.add("modal-open");
  document.getElementById("modal-root")?.append(overlay);

  // 自动聚焦第一个可编辑控件
  setTimeout(() => {
    if (closed) return;
    const focusable = bodyEl.querySelector(
      "input:not([type=hidden]):not([disabled]), select:not([disabled]), textarea:not([disabled]), button:not([disabled])"
    );
    if (focusable) focusable.focus();
  }, 0);

  return controller;
}

window.addEventListener("keydown", (event) => {
  if (event.key !== "Escape" || stack.length === 0) return;
  const top = stack[stack.length - 1];
  if (top.dismissible) {
    event.preventDefault();
    top.close();
  }
});
