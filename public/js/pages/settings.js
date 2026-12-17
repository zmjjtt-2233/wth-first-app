/* 数据与设置：外观/城市/主题/壁纸/刷新间隔；本机数据备份、恢复与清空 */
import { clearErrors, confirmDialog, esc, fieldValue, setBusy, setFieldError } from "../ui/form.js";
import { toast } from "../ui/toast.js";

const TYPE_LABELS = { video: "视频壁纸", scene: "场景壁纸（仅预览）", web: "网页壁纸（可嵌入）" };

function formatStamp(value) {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value);
  return date.toLocaleString("zh-CN", { hour12: false });
}

function wallpaperSummary(settings) {
  const wp = settings.wallpaper;
  if (!wp) return "默认背景（未设置）";
  return `${wp.title || "未命名壁纸"} · ${TYPE_LABELS[wp.type] || wp.type || "壁纸"}`;
}

function openWallpaperPicker(ctx) {
  const body = document.createElement("div");
  body.innerHTML = `
    <div class="field" style="margin-bottom:12px">
      <label for="wp-path">壁纸库目录</label>
      <div class="row">
        <input id="wp-path" class="input" type="text" placeholder="留空自动检测 Wallpaper Engine 库" value="${esc(ctx.state.settings.wallpaperLibraryPath || "")}" style="flex:1;min-width:220px">
        <button class="btn btn-secondary" id="wp-load" type="button">加载目录</button>
      </div>
      <div class="field-hint">自动未找到时可在 Wallpaper Engine 设置中查看“壁纸库位置”，手动填入后加载。</div>
    </div>
    <div class="field" style="margin-bottom:10px">
      <label for="wp-search">搜索壁纸</label>
      <input id="wp-search" class="input" type="text" placeholder="输入标题关键词筛选" autocomplete="off">
    </div>
    <div id="wp-status" class="note-box" style="margin-bottom:10px">正在扫描壁纸库…</div>
    <div id="wp-grid" class="wallpaper-grid"></div>`;

  const footer = document.createElement("div");
  footer.style.display = "contents";
  const clearBtn = document.createElement("button");
  clearBtn.type = "button";
  clearBtn.className = "btn btn-secondary";
  clearBtn.textContent = "不使用壁纸";
  const closeBtn = document.createElement("button");
  closeBtn.type = "button";
  closeBtn.className = "btn btn-secondary";
  closeBtn.textContent = "关闭";
  footer.append(clearBtn, closeBtn);

  const modal = ctx.openModal({
    title: "选择壁纸",
    body,
    footer,
    size: "lg",
    dismissible: true,
    onClose: () => ctx.reload(),
  });
  const footerEl = modal.footerEl;
  if (footerEl) footerEl.append(clearBtn, closeBtn);
  footer.remove();

  const grid = body.querySelector("#wp-grid");
  const statusEl = body.querySelector("#wp-status");
  const pathInput = body.querySelector("#wp-path");
  const loadBtn = body.querySelector("#wp-load");
  const searchInput = body.querySelector("#wp-search");
  let allItems = [];

  function setStatus(text, isError = false) {
    statusEl.textContent = text;
    statusEl.style.color = isError ? "var(--danger)" : "";
  }

  async function applyItem(item, btn) {
    if (btn.disabled) return;
    grid.querySelectorAll(".wallpaper-item").forEach((el) => el.classList.remove("selected"));
    btn.classList.add("selected");
    setBusy(btn, true, "应用中…");
    try {
      await ctx.api.post("/api/settings/wallpaper", {
        projectPath: item.projectPath,
        type: item.type,
        title: item.title,
      });
      toast("壁纸已应用", "success", 1800);
      modal.close();
    } catch (err) {
      btn.classList.remove("selected");
      setBusy(btn, false);
      toast((err && err.message) || "壁纸应用失败", "error", 3500);
    }
  }

  function renderItems(items, total) {
    grid.innerHTML = "";
    if (!total) {
      setStatus("这个目录里没有找到可用的壁纸项目（视频/场景/网页）。");
      return;
    }
    if (!items.length) {
      setStatus(`共找到 ${total} 个壁纸，但没有匹配当前搜索词的项目。`);
      return;
    }
    items.forEach((item) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "wallpaper-item";
      btn.style.font = "inherit";
      btn.style.color = "inherit";
      btn.title = item.title || "";
      const thumb = document.createElement("div");
      thumb.className = "wallpaper-thumb";
      if (item.previewPath) {
        const img = document.createElement("img");
        img.alt = "";
        img.loading = "lazy";
        img.src = `/api/wallpaper-file?path=${encodeURIComponent(item.previewPath)}`;
        thumb.append(img);
      } else {
        const span = document.createElement("span");
        span.textContent = TYPE_LABELS[item.type] || "壁纸";
        thumb.append(span);
      }
      const name = document.createElement("div");
      name.className = "row-between";
      name.style.gap = "6px";
      const titleEl = document.createElement("span");
      titleEl.className = "wallpaper-name";
      titleEl.textContent = item.title || "未命名壁纸";
      const typeEl = document.createElement("span");
      typeEl.className = "muted";
      typeEl.style.fontSize = "11px";
      typeEl.style.whiteSpace = "nowrap";
      typeEl.textContent =
        item.type === "video" ? "视频" : item.type === "web" && item.mediaPath ? "网页" : "浏览器中仅预览";
      name.append(titleEl, typeEl);
      btn.append(thumb, name);
      btn.addEventListener("click", () => applyItem(item, btn));
      grid.append(btn);
    });
    const keyword = searchInput.value.trim();
    setStatus(
      keyword
        ? `共找到 ${total} 个壁纸，当前显示 ${items.length} 个，点击即可应用。`
        : `找到 ${total} 个壁纸，点击即可应用。场景壁纸只显示预览图，网页壁纸将在页面中嵌入。`
    );
  }

  function paint() {
    const keyword = searchInput.value.trim().toLowerCase();
    const items = keyword
      ? allItems.filter((item) => String(item.title || "").toLowerCase().includes(keyword))
      : allItems;
    renderItems(items, allItems.length);
  }

  async function refresh(path, savePath) {
    grid.innerHTML = "";
    allItems = [];
    searchInput.value = "";
    setStatus("正在扫描壁纸库…");
    loadBtn.disabled = true;
    try {
      if (savePath) {
        await ctx.api.updateSettings({ wallpaperLibraryPath: path });
      }
      const url = path ? `/api/wallpapers?path=${encodeURIComponent(path)}` : "/api/wallpapers";
      const data = await ctx.api.get(url);
      allItems = data.items || [];
      paint();
    } catch (err) {
      setStatus((err && err.message) || "壁纸库读取失败", true);
      if (err && err.code === "WALLPAPER_LIBRARY") {
        setStatus(
          `${err.message || "未找到壁纸库"}。请在上方填写 Wallpaper Engine 的壁纸库目录，然后点击“加载目录”。`,
          true
        );
      }
    } finally {
      loadBtn.disabled = false;
    }
  }

  loadBtn.addEventListener("click", () => {
    refresh(pathInput.value.trim(), true);
  });
  searchInput.addEventListener("input", paint);
  pathInput.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      event.preventDefault();
      refresh(pathInput.value.trim(), true);
    }
  });
  clearBtn.addEventListener("click", async () => {
    setBusy(clearBtn, true, "处理中…");
    try {
      await ctx.api.request("POST", "/api/settings/wallpaper", null);
      toast("已恢复默认背景", "success", 1800);
      modal.close();
    } catch (err) {
      setBusy(clearBtn, false);
      toast((err && err.message) || "取消壁纸失败", "error", 3500);
    }
  });
  closeBtn.addEventListener("click", () => modal.close());

  refresh("", false);
}

export default {
  render(container, ctx) {
    const settings = ctx.state.settings || {};
    const meta = ctx.state.meta || {};
    const theme = settings.theme === "dark" ? "dark" : "light";
    const parsedRefresh = Number(settings.weatherRefreshMinutes);
    const refreshMinutes = Number.isFinite(parsedRefresh) ? parsedRefresh : 30;
    const refreshOptions = [0, 15, 30, 60];
    if (!refreshOptions.includes(refreshMinutes)) refreshOptions.push(refreshMinutes);

    container.innerHTML = `
      <div class="page-head">
        <div>
          <h1>数据与设置</h1>
          <p class="page-sub">外观、城市、壁纸与刷新间隔在本机设置；数据保存在本机数据文件中，不依赖浏览器缓存。</p>
        </div>
      </div>
      <div class="settings-grid">
        <div class="card">
          <h2>外观与模块设置</h2>
          <div class="settings-row">
            <span class="settings-row-label">城市</span>
            <span class="settings-row-value" id="city-current">天气用，当前：${esc(settings.city || "未设置")}</span>
            <button class="btn btn-ghost btn-sm" id="edit-city" type="button">修改</button>
          </div>
          <form id="settings-city-form" novalidate hidden style="padding:8px 0 12px">
            <div class="field">
              <label for="settings-city">城市（用于天气）</label>
              <input id="settings-city" name="city" type="text" maxlength="40" value="${esc(settings.city || "")}" placeholder="例如：武汉">
              <div class="field-error" data-error-for="city"></div>
            </div>
            <div class="note-box" style="margin-top:8px">修改城市后，旧的天气缓存会被清空，需要回到天气页重新刷新。</div>
            <div class="row" style="margin-top:10px">
              <button class="btn btn-primary" type="submit">保存城市</button>
              <button class="btn btn-secondary" type="button" id="cancel-city">取消</button>
            </div>
          </form>
          <div class="settings-row">
            <span class="settings-row-label">主题</span>
            <span class="settings-row-value">浅色 / 深色</span>
            <select id="theme-select" class="input" style="width:auto" aria-label="主题">
              <option value="light" ${theme === "light" ? "selected" : ""}>浅色</option>
              <option value="dark" ${theme === "dark" ? "selected" : ""}>深色</option>
            </select>
          </div>
          <div class="settings-row">
            <span class="settings-row-label">壁纸</span>
            <span class="settings-row-value" id="wallpaper-current">${esc(wallpaperSummary(settings))}</span>
            <button class="btn btn-secondary btn-sm" id="choose-wallpaper" type="button">从 Wallpaper Engine 选择</button>
          </div>
          <div class="settings-row">
            <span class="settings-row-label">天气刷新</span>
            <span class="settings-row-value">每隔一段时间自动刷新（打开本页时生效）</span>
            <select id="refresh-select" class="input" style="width:auto" aria-label="天气刷新间隔">
              ${refreshOptions
                .map(
                  (m) =>
                    `<option value="${m}" ${m === refreshMinutes ? "selected" : ""}>${m === 0 ? "仅手动刷新" : `${m} 分钟`}</option>`
                )
                .join("")}
            </select>
          </div>
          <div class="settings-row">
            <span class="settings-row-label">打开 WE</span>
            <span class="settings-row-value">调起 Wallpaper Engine 本体</span>
            <button class="btn btn-secondary btn-sm" id="open-we" type="button">打开 Wallpaper Engine</button>
          </div>
          <div class="note-box" style="margin-top:10px">壁纸行点击后打开壁纸选择器；视频壁纸会循环播放，网页壁纸会在页面中嵌入；场景壁纸在浏览器中只显示预览图。壁纸文件仅在已配置的壁纸库目录内读取。</div>
        </div>

        <div class="card">
          <h2>数据（存在本机文件中）</h2>
          <div class="note-box">刷新页面、关闭浏览器、重启电脑后数据仍在；不依赖浏览器缓存。</div>
          <div class="kv-list" style="margin-top:12px">
            <div class="kv-row"><span class="kv-key">存储位置</span><span class="kv-val">本机数据文件</span></div>
            <div class="kv-row"><span class="kv-key">上次导入</span><span class="kv-val">${esc(formatStamp(meta.lastImportAt))}</span></div>
            <div class="kv-row"><span class="kv-key">上次备份</span><span class="kv-val">${esc(formatStamp(meta.lastBackupAt))}</span></div>
          </div>
          <div class="row" style="margin-top:12px">
            <button class="btn btn-secondary" id="export-backup" type="button">导出备份</button>
            <button class="btn btn-secondary" id="restore-backup" type="button">从备份恢复</button>
            <input id="restore-file" type="file" accept=".json,application/json" hidden>
          </div>
          <div class="danger-zone">
            <div class="note-box" style="margin-bottom:10px">清空会删除课程、任务、重要日子、天气缓存、壁纸与设置，并恢复为初始状态，且无法撤销。</div>
            <button class="btn btn-danger" id="clear-all" type="button">清空所有数据</button>
          </div>
          <div class="note-box" style="margin-top:12px">备份为 JSON 文件；导出 / 恢复覆盖全部数据。恢复会先校验备份格式，校验失败时不会改动现有数据。</div>
        </div>
      </div>`;

    const cityForm = container.querySelector("#settings-city-form");
    const editCity = container.querySelector("#edit-city");
    editCity.addEventListener("click", () => {
      cityForm.hidden = false;
      editCity.hidden = true;
      const input = cityForm.querySelector("#settings-city");
      input.focus();
      input.select();
    });
    container.querySelector("#cancel-city").addEventListener("click", () => {
      cityForm.hidden = true;
      editCity.hidden = false;
      clearErrors(cityForm);
    });
    cityForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      clearErrors(cityForm);
      const city = fieldValue(cityForm, "city").trim();
      const submit = cityForm.querySelector('button[type="submit"]');
      setBusy(submit, true, "保存中…");
      try {
        await ctx.api.updateSettings({ city });
        toast("城市已保存", "success", 2000);
        await ctx.reload();
      } catch (err) {
        setBusy(submit, false);
        if (err && err.field) setFieldError(cityForm, err.field, err.message);
        else setFieldError(cityForm, null, (err && err.message) || "保存失败");
      }
    });

    const themeSelect = container.querySelector("#theme-select");
    themeSelect.addEventListener("change", async () => {
      const next = themeSelect.value === "dark" ? "dark" : "light";
      themeSelect.disabled = true;
      try {
        await ctx.api.updateSettings({ theme: next });
        toast("主题已切换", "success", 1500);
        await ctx.reload();
      } catch (err) {
        themeSelect.value = theme;
        themeSelect.disabled = false;
        toast((err && err.message) || "主题切换失败", "error", 3000);
      }
    });

    const refreshSelect = container.querySelector("#refresh-select");
    refreshSelect.addEventListener("change", async () => {
      const minutes = Number(refreshSelect.value) || 30;
      refreshSelect.disabled = true;
      try {
        await ctx.api.updateSettings({ weatherRefreshMinutes: minutes });
        toast(`天气刷新间隔已设为 ${minutes} 分钟`, "success", 1500);
        await ctx.reload();
      } catch (err) {
        refreshSelect.value = String(refreshMinutes);
        refreshSelect.disabled = false;
        toast((err && err.message) || "保存刷新间隔失败", "error", 3000);
      }
    });

    container.querySelector("#choose-wallpaper").addEventListener("click", () => openWallpaperPicker(ctx));
    container.querySelector("#wallpaper-current").addEventListener("click", () => openWallpaperPicker(ctx));
    container.querySelector("#wallpaper-current").style.cursor = "pointer";

    const openWe = container.querySelector("#open-we");
    openWe.addEventListener("click", async () => {
      setBusy(openWe, true, "正在打开…");
      try {
        await ctx.api.post("/api/system/open-wallpaper-engine", {});
        toast("正在打开 Wallpaper Engine", "success", 2000);
      } catch (err) {
        toast((err && err.message) || "打开 Wallpaper Engine 失败", "error", 3500);
      } finally {
        setBusy(openWe, false);
      }
    });

    const exportBtn = container.querySelector("#export-backup");
    exportBtn.addEventListener("click", async () => {
      setBusy(exportBtn, true, "导出中…");
      try {
        const resp = await fetch("/api/backup", { method: "GET" });
        if (!resp.ok) {
          let message = `导出失败（HTTP ${resp.status}）`;
          try {
            const payload = await resp.json();
            if (payload && payload.error && payload.error.message) message = payload.error.message;
          } catch (err) {
            /* 非 JSON 错误体 */
          }
          throw new Error(message);
        }
        const disposition = resp.headers.get("Content-Disposition") || "";
        const match = disposition.match(/filename="?([^"]+)"?/);
        const filename = match && match[1] ? match[1] : "personal-home-backup.json";
        const blob = await resp.blob();
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = filename;
        document.body.append(link);
        link.click();
        link.remove();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
        toast("备份已导出", "success", 2000);
        await ctx.reload();
      } catch (err) {
        setBusy(exportBtn, false);
        toast((err && err.message) || "导出备份失败", "error", 3500);
      }
    });

    const restoreBtn = container.querySelector("#restore-backup");
    const restoreFile = container.querySelector("#restore-file");
    restoreBtn.addEventListener("click", () => {
      restoreFile.value = "";
      restoreFile.click();
    });
    restoreFile.addEventListener("change", async () => {
      const file = restoreFile.files && restoreFile.files[0];
      if (!file) return;
      let data;
      try {
        const text = await file.text();
        data = JSON.parse(text);
        if (!data || typeof data !== "object" || Array.isArray(data)) {
          throw new Error("备份文件内容不是有效的 JSON 对象");
        }
      } catch (err) {
        toast(`备份文件无法读取：${(err && err.message) || "JSON 格式错误"}`, "error", 4000);
        restoreFile.value = "";
        return;
      }
      const summary = `课程 ${Array.isArray(data.courses) ? data.courses.length : 0} 门、任务 ${
        Array.isArray(data.tasks) ? data.tasks.length : 0
      } 项、重要日子 ${Array.isArray(data.importantDays) ? data.importantDays.length : 0} 个`;
      const ok = await confirmDialog({
        title: "从备份恢复",
        message: `将从该备份覆盖当前全部数据（${summary}），当前数据会被替换且无法撤销。是否继续？`,
        confirmText: "覆盖并恢复",
        danger: true,
      });
      restoreFile.value = "";
      if (!ok) return;
      setBusy(restoreBtn, true, "恢复中…");
      try {
        await ctx.api.post("/api/backup/restore", data);
        toast("备份已恢复", "success", 2000);
        await ctx.reload();
      } catch (err) {
        setBusy(restoreBtn, false);
        toast((err && err.message) || "恢复备份失败", "error", 4000);
      }
    });

    const clearBtn = container.querySelector("#clear-all");
    clearBtn.addEventListener("click", async () => {
      const ok = await confirmDialog({
        title: "清空所有数据",
        message: "将删除课程、任务、重要日子、天气缓存、壁纸与设置，并恢复为初始状态。此操作无法撤销，是否继续？",
        confirmText: "清空所有数据",
        danger: true,
      });
      if (!ok) return;
      setBusy(clearBtn, true, "清空中…");
      try {
        await ctx.api.post("/api/clear", {});
        toast("所有数据已清空", "success", 2000);
        await ctx.reload();
      } catch (err) {
        setBusy(clearBtn, false);
        toast((err && err.message) || "清空失败", "error", 3500);
      }
    });
  },
};
