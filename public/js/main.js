/* 应用外壳：状态加载、hash 路由、顶栏时钟、主题与壁纸、定时刷新 */
import { api } from "./api.js";
import { getRoute, normalizeRoute, onRouteChange } from "./router.js";
import { closeModal, isModalOpen, openModal } from "./ui/modal.js";
import { toast } from "./ui/toast.js";
import { esc } from "./ui/form.js";
import { formatClock, formatTopbarDate } from "./date-utils.js";
import homePage from "./pages/home.js";
import coursesPage from "./pages/courses.js";
import weatherPage from "./pages/weather.js";
import tasksPage from "./pages/tasks.js";
import importantDaysPage from "./pages/importantDays.js";
import settingsPage from "./pages/settings.js";

const PAGES = {
  home: homePage,
  courses: coursesPage,
  weather: weatherPage,
  tasks: tasksPage,
  days: importantDaysPage,
  settings: settingsPage,
};
const ROUTE_LABELS = {
  home: "首页总览",
  courses: "今日课程",
  weather: "天气与出行",
  tasks: "任务倒计时",
  days: "重要日子",
  settings: "数据与设置",
};

let state = null;
let currentRoute = "home";
let tickCallbacks = [];
let cleanupCallbacks = [];
let clockTimer = null;
let tickTimer = null;

const view = document.getElementById("view");
const clockEl = document.getElementById("topbar-clock");

function setClock() {
  if (clockEl) clockEl.textContent = `${formatTopbarDate()} · ${formatClock()}`;
}

function applyTheme(theme) {
  document.documentElement.dataset.theme = theme === "dark" ? "dark" : "light";
}

function base64Url(text) {
  const bytes = new TextEncoder().encode(String(text || ""));
  let binary = "";
  for (const byte of bytes) binary += String.fromCharCode(byte);
  return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

function webWallpaperUrl(wallpaper) {
  const project = String(wallpaper.projectPath || "").replace(/\\/g, "/").replace(/\/+$/, "");
  const media = String(wallpaper.mediaPath || "").replace(/\\/g, "/");
  if (!project || !media) return "";
  if (!media.toLowerCase().startsWith(`${project.toLowerCase()}/`)) return "";
  const relative = media
    .slice(project.length + 1)
    .split("/")
    .map((part) => encodeURIComponent(part))
    .join("/");
  if (!relative) return "";
  return `/api/wallpaper-web/${base64Url(project)}/${relative}`;
}

function applyWallpaper(wallpaper) {
  const layer = document.getElementById("wallpaper-layer");
  if (!layer) return;
  layer.innerHTML = "";
  layer.style.backgroundImage = "";
  layer.classList.remove("has-wallpaper");
  if (!wallpaper) return;
  try {
    if (wallpaper.type === "video" && wallpaper.mediaPath) {
      const video = document.createElement("video");
      video.autoplay = true;
      video.muted = true;
      video.loop = true;
      video.playsInline = true;
      video.setAttribute("muted", "");
      video.src = `/api/wallpaper-file?path=${encodeURIComponent(wallpaper.mediaPath)}`;
      layer.append(video);
      layer.classList.add("has-wallpaper");
    } else if (wallpaper.type === "web") {
      const src = webWallpaperUrl(wallpaper);
      if (src) {
        if (wallpaper.previewPath) {
          const preview = `/api/wallpaper-file?path=${encodeURIComponent(wallpaper.previewPath)}`;
          layer.style.backgroundImage = `url("${preview}")`;
        }
        const frame = document.createElement("iframe");
        frame.className = "wallpaper-web-frame";
        frame.title = wallpaper.title || "网页壁纸";
        frame.tabIndex = -1;
        frame.setAttribute("aria-hidden", "true");
        frame.setAttribute(
          "sandbox",
          "allow-scripts allow-same-origin allow-forms allow-popups allow-pointer-lock allow-presentation"
        );
        frame.setAttribute("allow", "autoplay; fullscreen");
        frame.src = src;
        layer.append(frame);
        layer.classList.add("has-wallpaper");
      } else if (wallpaper.previewPath) {
        const img = document.createElement("img");
        img.alt = "";
        img.src = `/api/wallpaper-file?path=${encodeURIComponent(wallpaper.previewPath)}`;
        layer.append(img);
        layer.classList.add("has-wallpaper");
      }
    } else if (wallpaper.previewPath) {
      const img = document.createElement("img");
      img.alt = "";
      img.src = `/api/wallpaper-file?path=${encodeURIComponent(wallpaper.previewPath)}`;
      layer.append(img);
      layer.classList.add("has-wallpaper");
    }
  } catch (err) {
    console.error("壁纸应用失败", err);
  }
}

function updateNav() {
  document.querySelectorAll(".nav-item").forEach((el) => {
    el.classList.toggle("active", el.dataset.route === currentRoute);
  });
}

function runCleanups() {
  for (const fn of cleanupCallbacks) {
    try {
      fn();
    } catch (err) {
      console.error(err);
    }
  }
  cleanupCallbacks = [];
  tickCallbacks = [];
}

function showLoadError(message) {
  view.innerHTML = `
    <div class="page-head"><div><h1>无法读取本机数据</h1>
      <p class="page-sub">请确认本地服务仍在运行；数据文件损坏时请查看提示信息。</p></div></div>
    <div class="error-box">${esc(message)}</div>
    <button class="btn btn-primary" id="retry-state" type="button">重试</button>`;
  const retry = document.getElementById("retry-state");
  if (retry) {
    retry.addEventListener("click", async () => {
      retry.disabled = true;
      await loadState();
      renderCurrent();
    });
  }
}

function renderCurrent() {
  runCleanups();
  if (!view) return;
  view.innerHTML = "";
  updateNav();
  if (!state) {
    showLoadError("无法读取本机数据。");
    return;
  }
  const page = PAGES[currentRoute] || PAGES.home;
  document.title = `${ROUTE_LABELS[currentRoute] || "首页总览"} · 我的首页`;
  try {
    page.render(view, ctx);
  } catch (err) {
    console.error(err);
    view.innerHTML = `<div class="error-box">页面渲染失败：${esc(err && err.message ? err.message : err)}</div>`;
  }
}

const ctx = {
  get state() {
    return state;
  },
  get route() {
    return currentRoute;
  },
  api,
  navigate(route) {
    const next = normalizeRoute(route);
    if (next === currentRoute) {
      renderCurrent();
    } else {
      window.location.hash = `#/${next}`;
    }
  },
  refresh() {
    renderCurrent();
  },
  async reload() {
    await loadState();
    renderCurrent();
  },
  applyTheme,
  applyWallpaper,
  toast,
  openModal,
  closeModal,
  isModalOpen,
  onTick(fn) {
    if (typeof fn === "function") tickCallbacks.push(fn);
  },
  onCleanup(fn) {
    if (typeof fn === "function") cleanupCallbacks.push(fn);
  },
};

async function loadState() {
  try {
    state = await api.getState();
    applyTheme(state.settings && state.settings.theme);
    applyWallpaper(state.settings && state.settings.wallpaper);
    return true;
  } catch (err) {
    state = null;
    showLoadError(err && err.message ? err.message : "无法读取本机数据");
    return false;
  }
}

function runTick() {
  if (!state || isModalOpen()) return;
  for (const fn of tickCallbacks) {
    try {
      fn();
    } catch (err) {
      console.error(err);
    }
  }
}

async function init() {
  setClock();
  clockTimer = setInterval(setClock, 1000);
  currentRoute = getRoute();
  updateNav();
  onRouteChange((route) => {
    currentRoute = route;
    updateNav();
    renderCurrent();
  });
  await loadState();
  renderCurrent();
  tickTimer = setInterval(runTick, 30000);
}

init();
