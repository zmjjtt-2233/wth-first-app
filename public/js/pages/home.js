import { esc } from "../ui/form.js";
import { toast } from "../ui/toast.js";
import {
  courseStatus,
  coursesOnDate,
  formatCountdown,
  formatDateShort,
  formatDueFriendly,
  formatRemainingDays,
  formatTimeHM,
  isWithin24h,
  nextOccurrence,
  taskGroupOf,
  upcomingCoursesThisWeek,
  weekdayName,
} from "../date-utils.js";

function taskBadge(task, now) {
  const cd = formatCountdown(task.dueAt, now.getTime());
  const cls = cd.overdue ? "badge badge-danger" : isWithin24h(task.dueAt, now) ? "badge badge-warning" : "badge";
  return { text: cd.text, cls };
}

function sortActiveTasks(tasks, now) {
  const overdue = tasks
    .filter((t) => taskGroupOf(t, now) === "overdue")
    .sort((a, b) => a.dueAt.localeCompare(b.dueAt));
  const rest = tasks
    .filter((t) => taskGroupOf(t, now) !== "overdue")
    .sort((a, b) => a.dueAt.localeCompare(b.dueAt));
  return [...overdue, ...rest];
}

function renderTodayCourses(courses, now) {
  const withTimes = courses.map((course) => {
    const status = courseStatus(course, now, now);
    return { course, ...status };
  });
  const upcoming = withTimes.filter((x) => x.state === "upcoming");
  const nextStart = upcoming.length
    ? Math.min(...upcoming.map((x) => x.start.getTime()))
    : null;
  const shown = withTimes.slice(0, 3);
  const rows = shown.map(({ course, state, remainingMinutes, start, end }) => {
    let badgeCls = "badge";
    let badgeText = "待上课";
    if (state === "ongoing") {
      badgeCls = "badge badge-accent";
      badgeText = `进行中 · 剩余 ${remainingMinutes} 分`;
    } else if (state === "upcoming") {
      if (nextStart !== null && start.getTime() === nextStart) {
        badgeText = `下一节 ${formatTimeHM(start)}`;
      }
    } else {
      badgeText = "已结束";
    }
    const sub = [course.location, course.teacher].filter(Boolean).map(esc).join(" · ");
    return `
      <div class="home-list-row">
        <div class="home-list-time">${formatTimeHM(start)}–${formatTimeHM(end)}</div>
        <div class="home-list-main">
          <div class="home-list-title">${esc(course.name)}</div>
          <div class="home-list-sub">${sub || "&nbsp;"}</div>
        </div>
        <span class="${badgeCls}">${esc(badgeText)}</span>
      </div>`;
  });
  const footer = courses.length > 3 ? `查看全部 ${courses.length} 条课程 →` : "查看全部课程 →";
  return `
    <div class="main-card">
      <div class="main-card-head">
        <h2>主卡 · 今日课程</h2>
        <span class="badge">状态 A：今天有课</span>
      </div>
      <div class="main-card-list">${rows.join("")}</div>
      <div class="main-card-foot"><a href="#/courses">${footer}</a></div>
    </div>`;
}

function renderNoClassMain(activeTasks, now) {
  if (!activeTasks.length) {
    return `
      <div class="main-card">
        <div class="main-card-head">
          <h2>主卡 · 未完成任务</h2>
          <span class="badge">状态 B：今天没有课</span>
        </div>
        <div class="main-card-list">
          <div class="empty-state">
            <div class="empty-title">今天没有课，也没有未完成任务</div>
            <div>可以休息一下，或者去新建一个任务。</div>
            <div class="empty-actions">
              <a class="btn btn-secondary" href="#/courses">去今日课程</a>
              <a class="btn btn-primary" href="#/tasks">新建任务</a>
            </div>
          </div>
        </div>
        <div class="main-card-foot"><a href="#/tasks">查看全部任务 →</a></div>
      </div>`;
  }
  const shown = activeTasks.slice(0, 3);
  const rows = shown.map((task) => {
    const badge = taskBadge(task, now);
    const subParts = [`截止 ${formatDueFriendly(task.dueAt, now)}`];
    if (task.priority === "urgent") subParts.push("紧急");
    return `
      <div class="home-list-row">
        <input class="home-check js-home-task-toggle" type="checkbox" data-id="${esc(task.id)}" aria-label="标记完成：${esc(task.title)}">
        <div class="home-list-main">
          <div class="home-list-title">${esc(task.title)}</div>
          <div class="home-list-sub">${esc(subParts.join(" · "))}</div>
        </div>
        <span class="${badge.cls}">${esc(badge.text)}</span>
      </div>`;
  });
  return `
    <div class="main-card">
      <div class="main-card-head">
        <h2>主卡 · 未完成任务</h2>
        <span class="badge">状态 B：今天没有课</span>
      </div>
      <div class="main-card-list">${rows.join("")}</div>
      <div class="main-card-foot"><a href="#/tasks">查看全部任务 →</a></div>
    </div>`;
}

function renderSummaryCard(title, main, sub, route, extraBadge = "") {
  return `
    <div class="summary-card" data-go="${route}" role="button" tabindex="0">
      <div class="summary-card-head">
        <span class="summary-card-title">${title}</span>
        ${extraBadge || `<span class="badge">${title.slice(0, 2)}</span>`}
      </div>
      <div class="summary-card-main">${main}</div>
      ${sub ? `<div class="summary-card-sub">${sub}</div>` : ""}
    </div>`;
}

const WALLPAPER_TYPE_LABELS = { video: "视频", scene: "场景·仅预览", web: "网页" };
const WALLPAPER_CACHE_TTL = 120000;
let wallpaperCache = null;
let wallpaperRequest = null;
let wallpaperScrollLeft = 0;

function wallpaperLibraryKey(ctx) {
  return String((ctx.state.settings && ctx.state.settings.wallpaperLibraryPath) || "");
}

function normalizeWallpaperPath(value) {
  return String(value || "").replace(/\//g, "\\").replace(/\\+$/, "").toLowerCase();
}

async function loadWallpaperItems(ctx) {
  const key = wallpaperLibraryKey(ctx);
  if (
    wallpaperCache &&
    wallpaperCache.key === key &&
    Date.now() - wallpaperCache.loadedAt < WALLPAPER_CACHE_TTL
  ) {
    if (wallpaperCache.error) throw wallpaperCache.error;
    return wallpaperCache.items;
  }
  if (wallpaperRequest && wallpaperRequest.key === key) {
    return wallpaperRequest.promise;
  }
  const request = { key, promise: null };
  request.promise = (async () => {
    try {
      const data = await ctx.api.get("/api/wallpapers");
      const items = Array.isArray(data.items) ? data.items : [];
      wallpaperCache = { key, items, error: null, loadedAt: Date.now() };
      return items;
    } catch (err) {
      wallpaperCache = { key, items: [], error: err, loadedAt: Date.now() };
      throw err;
    } finally {
      if (wallpaperRequest === request) wallpaperRequest = null;
    }
  })();
  wallpaperRequest = request;
  return request.promise;
}

function wallpaperBarHtml() {
  return `
    <section class="home-wallpaper-section" id="home-wallpaper-section" aria-label="本机壁纸">
      <div class="home-wallpaper-head">
        <div>
          <h2>本机壁纸</h2>
          <div class="muted small" id="home-wallpaper-hint">正在扫描 Wallpaper Engine 壁纸库…</div>
        </div>
        <div class="home-wallpaper-actions">
          <button class="btn btn-secondary btn-sm" id="home-wallpaper-default" type="button">默认背景</button>
          <a class="btn btn-secondary btn-sm" href="#/settings">管理壁纸</a>
        </div>
      </div>
      <div class="home-wallpaper-strip-wrap" id="home-wallpaper-wrap">
        <button class="home-wallpaper-arrow" id="home-wallpaper-prev" type="button" aria-label="向左滚动壁纸" hidden>‹</button>
        <div class="home-wallpaper-strip" id="home-wallpaper-strip">
          <div class="home-wallpaper-empty">正在扫描本机壁纸…</div>
        </div>
        <button class="home-wallpaper-arrow" id="home-wallpaper-next" type="button" aria-label="向右滚动壁纸" hidden>›</button>
      </div>
    </section>`;
}

function initWallpaperBar(container, ctx) {
  const section = container.querySelector("#home-wallpaper-section");
  if (!section) return;
  const strip = section.querySelector("#home-wallpaper-strip");
  const hint = section.querySelector("#home-wallpaper-hint");
  const prev = section.querySelector("#home-wallpaper-prev");
  const next = section.querySelector("#home-wallpaper-next");
  const defaultBtn = section.querySelector("#home-wallpaper-default");
  let items = [];
  let applying = false;
  let alive = true;
  ctx.onCleanup(() => {
    alive = false;
  });

  function syncArrows() {
    const max = Math.max(0, strip.scrollWidth - strip.clientWidth);
    const noScroll = max <= 1;
    prev.hidden = noScroll;
    next.hidden = noScroll;
    prev.disabled = strip.scrollLeft <= 1;
    next.disabled = strip.scrollLeft >= max - 1;
  }

  function paintItems() {
    const current = ctx.state.settings && ctx.state.settings.wallpaper;
    const currentKey = current ? normalizeWallpaperPath(current.projectPath) : "";
    strip.innerHTML = items
      .map((item, index) => {
        const selected = !!currentKey && normalizeWallpaperPath(item.projectPath) === currentKey;
        const typeLabel = WALLPAPER_TYPE_LABELS[item.type] || "壁纸";
        const preview = item.previewPath
          ? `<img src="/api/wallpaper-file?path=${encodeURIComponent(item.previewPath)}" alt="" loading="lazy">`
          : `<span class="home-wallpaper-placeholder">${esc(typeLabel)}</span>`;
        return `
          <button type="button" class="home-wallpaper-item${selected ? " active" : ""}" data-index="${index}" aria-pressed="${selected}" title="点击应用：${esc(item.title || "未命名壁纸")}">
            <span class="home-wallpaper-thumb">${preview}</span>
            <span class="home-wallpaper-meta">
              <span class="home-wallpaper-name">${esc(item.title || "未命名壁纸")}</span>
              <span class="home-wallpaper-type">${esc(typeLabel)}${selected ? " · 当前" : ""}</span>
            </span>
          </button>`;
      })
      .join("");
    strip.scrollLeft = wallpaperScrollLeft;
    hint.textContent = `共 ${items.length} 个本机壁纸，点击即可切换背景`;
    syncArrows();
  }

  async function applyItem(item) {
    if (applying) return;
    applying = true;
    strip.querySelectorAll(".home-wallpaper-item").forEach((btn) => {
      btn.disabled = true;
    });
    try {
      const data = await ctx.api.post("/api/settings/wallpaper", {
        projectPath: item.projectPath,
        type: item.type,
        title: item.title,
      });
      if (data && data.settings) ctx.state.settings = data.settings;
      ctx.applyWallpaper(data && data.settings ? data.settings.wallpaper : null);
      toast("壁纸已应用", "success", 1800);
      paintItems();
    } catch (err) {
      toast((err && err.message) || "壁纸应用失败", "error", 3500);
      strip.querySelectorAll(".home-wallpaper-item").forEach((btn) => {
        btn.disabled = false;
      });
    } finally {
      applying = false;
    }
  }

  strip.addEventListener("click", (event) => {
    const btn = event.target.closest(".home-wallpaper-item");
    if (!btn || btn.disabled) return;
    const item = items[Number(btn.dataset.index)];
    if (item) applyItem(item);
  });
  strip.addEventListener(
    "scroll",
    () => {
      wallpaperScrollLeft = strip.scrollLeft;
      syncArrows();
    },
    { passive: true }
  );
  prev.addEventListener("click", () => {
    strip.scrollBy({ left: -Math.max(240, strip.clientWidth * 0.75), behavior: "smooth" });
  });
  next.addEventListener("click", () => {
    strip.scrollBy({ left: Math.max(240, strip.clientWidth * 0.75), behavior: "smooth" });
  });
  defaultBtn.addEventListener("click", async () => {
    if (applying) return;
    applying = true;
    defaultBtn.disabled = true;
    strip.querySelectorAll(".home-wallpaper-item").forEach((btn) => {
      btn.disabled = true;
    });
    try {
      const data = await ctx.api.request("POST", "/api/settings/wallpaper", null);
      if (data && data.settings) ctx.state.settings = data.settings;
      ctx.applyWallpaper(null);
      toast("已恢复默认背景", "success", 1800);
      paintItems();
    } catch (err) {
      toast((err && err.message) || "取消壁纸失败", "error", 3500);
      strip.querySelectorAll(".home-wallpaper-item").forEach((btn) => {
        btn.disabled = false;
      });
    } finally {
      applying = false;
      defaultBtn.disabled = false;
    }
  });

  loadWallpaperItems(ctx)
    .then((loaded) => {
      if (!alive || !section.isConnected) return;
      items = loaded;
      if (!items.length) {
        strip.innerHTML = `<div class="home-wallpaper-empty">壁纸库里没有可用的壁纸项目。</div>`;
        hint.textContent = "未找到可用的本机壁纸，可在「数据与设置」指定壁纸库目录";
        prev.hidden = true;
        next.hidden = true;
        return;
      }
      paintItems();
    })
    .catch((err) => {
      if (!alive || !section.isConnected) return;
      strip.innerHTML = `<div class="home-wallpaper-empty">壁纸库读取失败：${esc((err && err.message) || "未知错误")}</div>`;
      hint.textContent = "无法读取本机壁纸，可在「数据与设置」检查壁纸库目录";
      prev.hidden = true;
      next.hidden = true;
    });
}

export default {
  render(container, ctx) {
    const state = ctx.state;
    const now = new Date();
    const courses = state.courses || [];
    const tasks = state.tasks || [];
    const importantDays = state.importantDays || [];
    const activeTasks = sortActiveTasks(tasks.filter((t) => !t.done), now);
    const todayCourses = coursesOnDate(courses, now);

    // ---- today banner (important day) ----
    const todayDays = importantDays.filter((d) => nextOccurrence(d, now).isToday);
    const bannerHtml = todayDays.length
      ? `<div class="today-banner"><span>★ 今天：${todayDays.map((d) => esc(d.title)).join("、")}</span>
          <span class="badge">条件显示：今天有重要日子时才出现</span></div>`
      : "";

    // ---- main card ----
    const mainHtml = todayCourses.length
      ? renderTodayCourses(todayCourses, now)
      : renderNoClassMain(activeTasks, now);

    // ---- weather summary ----
    const wc = state.weatherCache;
    let weatherMain = "暂无天气数据";
    let weatherSub = "去“天气与出行”设置城市并刷新";
    if (wc && wc.current) {
      weatherMain = `${esc(wc.current.temperature)}°C · ${esc(wc.current.condition)}`;
      weatherSub = (wc.advice && wc.advice[0]) ? esc(wc.advice[0]) : "查看未来 3 天";
    }

    // ---- tasks summary ----
    let taskMain = "暂无未完成任务";
    let taskSub = "点击新建任务";
    let taskBadge = "";
    if (activeTasks.length) {
      const overdueCount = activeTasks.filter((t) => taskGroupOf(t, now) === "overdue").length;
      if (overdueCount > 0) {
        taskMain = `已逾期 ${overdueCount} 项`;
        taskBadge = `<span class="badge badge-danger">已逾期 ${overdueCount} 项</span>`;
        const next = activeTasks.find((t) => taskGroupOf(t, now) !== "overdue");
        if (next) {
          const cd = formatCountdown(next.dueAt, now.getTime());
          taskSub = `接下来：${esc(next.title)} · ${esc(cd.text)}`;
        } else {
          taskSub = "点击查看全部任务";
        }
      } else {
        const next = activeTasks[0];
        const cd = formatCountdown(next.dueAt, now.getTime());
        taskMain = `最近到期：${esc(next.title)}`;
        taskSub = `${esc(formatDueFriendly(next.dueAt, now))} · ${esc(cd.text)}`;
      }
    }

    // ---- courses summary ----
    const upcoming = upcomingCoursesThisWeek(courses, now);
    let courseMain = "本周没有更多课程";
    let courseSub = "暂无后续课程";
    if (upcoming.length) {
      courseMain = `本周还剩 ${upcoming.length} 节`;
      const first = upcoming[0];
      const place = first.course.location ? ` · ${esc(first.course.location)}` : "";
      courseSub = `下一节：${weekdayName(first.start)} ${formatTimeHM(first.start)}${place}`;
    }

    // ---- important days summary ----
    const daysWithOcc = importantDays
      .map((d) => ({ ...d, occ: nextOccurrence(d, now) }))
      .filter((x) => !x.occ.isPast)
      .sort((a, b) => {
        if (!!b.pinned !== !!a.pinned) return b.pinned ? 1 : -1;
        return a.occ.daysLeft - b.occ.daysLeft;
      });
    let dayMain = "暂无临近的重要日子";
    let daySub = "记录生日、纪念日、考试等";
    if (daysWithOcc.length) {
      const first = daysWithOcc[0];
      dayMain = `${esc(first.title)} · ${formatRemainingDays(first.occ.daysLeft)}`;
      daySub = `${formatDateShort(first.occ.ymd, now)} · ${first.repeatYearly ? "每年重复" : "仅一次"}`;
      if (first.occ.isToday) daySub = `今天 · ${formatDateShort(first.occ.ymd, now)}`;
    }

    const summaryHtml = [
      renderSummaryCard("天气摘要", weatherMain, weatherSub, "weather"),
      renderSummaryCard("任务摘要", taskMain, taskSub, "tasks", taskBadge),
      renderSummaryCard("课程摘要", courseMain, courseSub, "courses"),
      renderSummaryCard("重要日子", dayMain, daySub, "days"),
    ].join("");

    const dateLine = `${now.getFullYear()}年${now.getMonth() + 1}月${now.getDate()}日 · ${weekdayName(now)}`;
    container.innerHTML = `
      <div class="page-head">
        <div><h1>首页总览</h1></div>
        <div class="muted small">今天 ${dateLine}</div>
      </div>
      ${bannerHtml}
      ${wallpaperBarHtml()}
      <div class="home-grid">
        <div class="home-main">${mainHtml}</div>
        <div class="summary-col">${summaryHtml}</div>
      </div>`;

    initWallpaperBar(container, ctx);

    // ---- events ----
    container.querySelectorAll(".summary-card").forEach((card) => {
      const go = () => ctx.navigate(card.dataset.go);
      card.addEventListener("click", go);
      card.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          go();
        }
      });
    });

    container.querySelectorAll(".js-home-task-toggle").forEach((checkbox) => {
      checkbox.addEventListener("change", async () => {
        const task = tasks.find((t) => t.id === checkbox.dataset.id);
        if (!task) return;
        checkbox.disabled = true;
        try {
          await ctx.api.post(`/api/tasks/${task.id}/complete`, { done: true });
          toast("任务已完成", "success");
          await ctx.reload();
        } catch (err) {
          checkbox.disabled = false;
          checkbox.checked = false;
          toast(err.message || "操作失败", "error");
        }
      });
    });

    // 定时刷新主卡状态与倒计时（弹窗打开时主循环跳过 tick）
    ctx.onTick(() => ctx.refresh());
  },
};
