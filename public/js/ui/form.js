/* 表单与通用 DOM 小工具 */
import { openModal } from "./modal.js";

export function esc(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

export function qs(selector, root = document) {
  return root.querySelector(selector);
}

export function qsa(selector, root = document) {
  return Array.from(root.querySelectorAll(selector));
}

export function clearErrors(form) {
  qsa(".field-error", form).forEach((el) => {
    el.textContent = "";
  });
  const box = form.querySelector(".error-box");
  if (box) box.remove();
}

export function setFieldError(form, field, message) {
  if (!field) {
    showFormError(form, message);
    return false;
  }
  const el = form.querySelector(`[data-error-for="${field}"]`);
  if (el) {
    el.textContent = message;
    return true;
  }
  showFormError(form, message);
  return false;
}

export function showFormError(form, message) {
  let box = form.querySelector(".error-box");
  if (!box) {
    box = document.createElement("div");
    box.className = "error-box";
    form.prepend(box);
  }
  box.textContent = message;
}

export function setBusy(btn, busy, busyText = "处理中…") {
  if (!btn) return;
  if (busy) {
    if (!btn.dataset.originalText) btn.dataset.originalText = btn.textContent;
    btn.disabled = true;
    btn.textContent = busyText;
  } else {
    btn.disabled = false;
    if (btn.dataset.originalText) btn.textContent = btn.dataset.originalText;
  }
}

export function fieldValue(form, name) {
  const el = form.elements.namedItem(name);
  if (!el) return "";
  return typeof el.value === "string" ? el.value : "";
}

export function checkboxValue(form, name) {
  const el = form.elements.namedItem(name);
  return !!(el && el.checked);
}

/* 确认弹窗，返回 Promise<boolean> */
export function confirmDialog({
  title = "确认操作",
  message = "",
  confirmText = "确认",
  cancelText = "取消",
  danger = false,
} = {}) {
  return new Promise((resolve) => {
    let decided = false;
    const body = document.createElement("div");
    body.className = "confirm-text";
    body.textContent = message;

    const footer = document.createElement("div");
    footer.style.display = "contents";
    const cancelBtn = document.createElement("button");
    cancelBtn.type = "button";
    cancelBtn.className = "btn btn-secondary";
    cancelBtn.textContent = cancelText;
    const okBtn = document.createElement("button");
    okBtn.type = "button";
    okBtn.className = `btn ${danger ? "btn-danger" : "btn-primary"}`;
    okBtn.textContent = confirmText;

    const modal = openModal({
      title,
      body,
      footer,
      size: "sm",
      onClose: () => {
        if (!decided) {
          decided = true;
          resolve(false);
        }
      },
    });
    // footer 里的按钮以节点方式并入弹窗容器
    footer.remove();
    modal.footerEl.append(cancelBtn, okBtn);

    cancelBtn.addEventListener("click", () => {
      decided = true;
      resolve(false);
      modal.close();
    });
    okBtn.addEventListener("click", () => {
      decided = true;
      resolve(true);
      modal.close();
    });
  });
}
