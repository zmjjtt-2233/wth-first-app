import {
  clearErrors,
  checkboxValue,
  confirmDialog,
  esc,
  fieldValue,
  setBusy,
  setFieldError,
} from "../ui/form.js";
import { openModal } from "../ui/modal.js";
import { toast } from "../ui/toast.js";
import {
  LUNAR_MONTHS,
  formatDateShort,
  formatLunarDate,
  formatRemainingDays,
  isLunarSupported,
  lunarDayLabel,
  nextOccurrence,
  parseYMD,
  toYMD,
} from "../date-utils.js";

const CATEGORY_LABELS = {
  birthday: "生日",
  anniversary: "纪念日",
  exam: "考试",
  festival: "节日",
  other: "其他",
};
const GROUP_ORDER = ["最近 7 天", "本月", "今年内", "更远"];
let lastDay = toYMD(new Date());

function dayMeta(day, occ) {
  const parts = [CATEGORY_LABELS[day.category] || day.category || "其他"];
  if (day.calendar === "lunar") {
    parts.push(formatLunarDate(day));
    parts.push("每年重复");
  } else if (day.repeatYearly) {
    parts.push(`每年重复${occ && occ.anniversaryNumber ? ` · 第 ${occ.anniversaryNumber} 周年` : ""}`);
  } else {
    parts.push("一次性");
  }
  if (day.note) parts.push(`备注：${day.note}`);
  return parts.join(" · ");
}

function computeEntries(days, now) {
  const todayY = now.getFullYear();
  const todayM = now.getMonth();
  const entries = days.map((day) => ({ day, occ: nextOccurrence(day, now) }));
  const upcoming = entries
    .filter((e) => !e.occ.isPast)
    .sort((a, b) => {
      if (!!b.day.pinned !== !!a.day.pinned) return b.day.pinned ? 1 : -1;
      if (a.occ.daysLeft !== b.occ.daysLeft) return a.occ.daysLeft - b.occ.daysLeft;
      return a.day.title.localeCompare(b.day.title);
    });
  const past = entries
    .filter((e) => e.occ.isPast)
    .sort((a, b) => {
      if (a.occ.daysLeft !== b.occ.daysLeft) return b.occ.daysLeft - a.occ.daysLeft;
      return a.day.title.localeCompare(b.day.title);
    });
  const groups = new Map(GROUP_ORDER.map((title) => [title, []]));
  for (const entry of upcoming) {
    const occDate = parseYMD(entry.occ.ymd);
    let key;
    if (entry.occ.daysLeft <= 7) key = "最近 7 天";
    else if (occDate.getFullYear() === todayY && occDate.getMonth() === todayM) key = "本月";
    else if (occDate.getFullYear() === todayY) key = "今年内";
    else key = "更远";
    groups.get(key).push(entry);
  }
  return { upcoming, past, groups };
}

function renderDayRow(entry, now, { past = false } = {}) {
  const { day, occ } = entry;
  const isToday = !past && occ.isToday;
  const remindDays = typeof day.remindDays === "number" ? day.remindDays : 3;
  const highlight = !past && !isToday && occ.daysLeft >= 0 && occ.daysLeft <= remindDays;
  const countdownText = past
    ? `已过 ${Math.abs(occ.daysLeft)} 天`
    : formatRemainingDays(occ.daysLeft);
  const badges = [];
  if (day.pinned) badges.push(`<span class="badge badge-outline">★ 置顶</span>`);
  if (isToday) badges.push(`<span class="badge badge-warning">就是今天</span>`);
  else if (highlight) badges.push(`<span class="badge badge-warning">${remindDays} 天内</span>`);
  const countCls = past ? "badge" : isToday ? "badge badge-warning" : highlight ? "badge badge-warning" : "badge badge-accent";
  return `
    <div class="day-row${isToday || highlight ? " day-important" : ""}${past ? " day-past" : ""}">
      <div class="day-date">${formatDateShort(occ.ymd, now)}</div>
      <div class="row-main">
        <div class="row-title">${esc(day.title)} ${badges.join("")}</div>
        <div class="row-meta">${esc(dayMeta(day, occ))}</div>
      </div>
      <div class="row-actions">
        <span class="${countCls}">${esc(countdownText)}</span>
        <button class="btn btn-ghost btn-sm js-day-edit" type="button" data-id="${esc(day.id)}">编辑</button>
        <button class="btn btn-ghost btn-sm js-day-delete" type="button" data-id="${esc(day.id)}">删除</button>
      </div>
    </div>`;
}

function openDayForm(ctx, day = null) {
  const isEdit = !!day;
  const initialCalendar = day && day.calendar === "lunar" ? "lunar" : "solar";
  const initialLunarMonth = Number(day && day.lunarMonth) || 1;
  const initialLunarDay = Number(day && day.lunarDay) || 1;
  const lunarMonthOptions = LUNAR_MONTHS.map(
    (name, index) => `<option value="${index + 1}" ${initialLunarMonth === index + 1 ? "selected" : ""}>${name}</option>`
  ).join("");
  const lunarDayOptions = Array.from({ length: 30 }, (_, index) => {
    const n = index + 1;
    return `<option value="${n}" ${initialLunarDay === n ? "selected" : ""}>${lunarDayLabel(n)}</option>`;
  }).join("");
  const form = document.createElement("form");
  form.innerHTML = `
    <div class="form-grid">
      <div class="field full">
        <label for="day-title">名称 *</label>
        <input id="day-title" name="title" type="text" maxlength="60" value="${esc(day ? day.title : "")}" placeholder="例如：妈妈生日">
        <div class="field-error" data-error-for="title"></div>
      </div>
      <div class="field">
        <label for="day-calendar">日期类型</label>
        <select id="day-calendar" name="calendar">
          <option value="solar" ${initialCalendar === "solar" ? "selected" : ""}>公历（阳历）</option>
          <option value="lunar" ${initialCalendar === "lunar" ? "selected" : ""}>农历（阴历）</option>
        </select>
        <div class="field-error" data-error-for="calendar"></div>
      </div>
      <div class="field">
        <label for="day-category">类别</label>
        <select id="day-category" name="category">
          <option value="birthday" ${day && day.category === "birthday" ? "selected" : ""}>生日</option>
          <option value="anniversary" ${day && day.category === "anniversary" ? "selected" : ""}>纪念日</option>
          <option value="exam" ${day && day.category === "exam" ? "selected" : ""}>考试</option>
          <option value="festival" ${day && day.category === "festival" ? "selected" : ""}>节日</option>
          <option value="other" ${!day || day.category === "other" ? "selected" : ""}>其他</option>
        </select>
        <div class="field-error" data-error-for="category"></div>
      </div>
      <div class="field full" id="day-solar-field">
        <label for="day-date">公历日期 *</label>
        <input id="day-date" name="date" type="date" value="${esc(day ? day.date : "")}">
        <div class="field-error" data-error-for="date"></div>
      </div>
      <div class="field full" id="day-lunar-fields">
        <label for="day-lunar-month">农历日期 *</label>
        <div class="lunar-row">
          <select id="day-lunar-month" name="lunarMonth" aria-label="农历月份">${lunarMonthOptions}</select>
          <select id="day-lunar-day" name="lunarDay" aria-label="农历日期">${lunarDayOptions}</select>
          <label class="check-row"><input type="checkbox" name="lunarLeapMonth" ${day && day.lunarLeapMonth ? "checked" : ""}> 闰月</label>
        </div>
        <div class="field-hint" id="lunar-preview"></div>
        <div class="field-error" data-error-for="lunarMonth"></div>
        <div class="field-error" data-error-for="lunarDay"></div>
      </div>
      <div class="field full">
        <label class="check-row"><input type="checkbox" name="repeatYearly" id="day-repeat" ${day && (day.repeatYearly || day.calendar === "lunar") ? "checked" : ""}> 每年重复（自动算下一次日期，并标第 N 周年）</label>
        <div class="field-hint" id="repeat-hint" hidden>农历生日按每年重复计算（闰月与月小规则见下方说明）。</div>
        <div class="field-error" data-error-for="repeatYearly"></div>
      </div>
      <div class="field full">
        <label class="check-row"><input type="checkbox" name="pinned" ${day && day.pinned ? "checked" : ""}> ★ 置顶</label>
        <div class="field-error" data-error-for="pinned"></div>
      </div>
      <div class="field">
        <label for="day-remind">提前几天提醒</label>
        <input id="day-remind" name="remindDays" type="number" min="0" max="30" step="1" value="${day ? day.remindDays : 3}">
        <div class="field-hint">打开应用时高亮，不做系统通知</div>
        <div class="field-error" data-error-for="remindDays"></div>
      </div>
      <div class="field full">
        <label for="day-note">备注</label>
        <textarea id="day-note" name="note" maxlength="500" placeholder="可选，例如：提前订蛋糕">${esc(day ? day.note : "")}</textarea>
        <div class="field-error" data-error-for="note"></div>
      </div>
    </div>
    <div class="note-box" style="margin-top:12px">农历生日只记录月、日并按每年重复；当年没有所选闰月时按同月同日（非闰月）处理，农历月只有 29 天时“三十”按“廿九”处理；公历 2 月 29 日在非闰年按 2 月 28 日处理。法定节假日自动同步、外部日历通知仍不做。</div>
    <div class="form-actions">
      <button type="button" class="btn btn-secondary" data-action="cancel">取消</button>
      <button type="submit" class="btn btn-primary" data-action="save">${isEdit ? "保存修改" : "创建重要日子"}</button>
    </div>`;

  const modal = openModal({ title: isEdit ? "编辑重要日子" : "新建重要日子", body: form, size: "md" });
  form.querySelector('[data-action="cancel"]').addEventListener("click", () => modal.close());

  const calendarSelect = form.querySelector("#day-calendar");
  const solarField = form.querySelector("#day-solar-field");
  const lunarFields = form.querySelector("#day-lunar-fields");
  const repeatInput = form.querySelector("#day-repeat");
  const repeatHint = form.querySelector("#repeat-hint");
  const lunarPreview = form.querySelector("#lunar-preview");
  const lunarMonthInput = form.querySelector("#day-lunar-month");
  const lunarDayInput = form.querySelector("#day-lunar-day");
  const lunarLeapInput = form.querySelector('input[name="lunarLeapMonth"]');

  function updateLunarPreview() {
    if (calendarSelect.value !== "lunar") {
      lunarPreview.textContent = "";
      return;
    }
    if (!isLunarSupported()) {
      lunarPreview.textContent = "当前浏览器不支持农历转换，无法计算农历生日。";
      return;
    }
    const lunarMonth = Number(lunarMonthInput.value);
    const lunarDay = Number(lunarDayInput.value);
    if (!lunarMonth || !lunarDay) {
      lunarPreview.textContent = "";
      return;
    }
    const occ = nextOccurrence(
      {
        calendar: "lunar",
        lunarMonth,
        lunarDay,
        lunarLeapMonth: lunarLeapInput.checked,
        repeatYearly: true,
        date: "",
      },
      new Date()
    );
    if (!occ) {
      lunarPreview.textContent = "无法计算下一次农历日期，请更换月份或日期。";
      return;
    }
    lunarPreview.textContent = `下次公历：${formatDateShort(occ.ymd, new Date())}（${occ.isToday ? "就是今天" : `还有 ${occ.daysLeft} 天`}）`;
  }

  function syncCalendar() {
    const isLunar = calendarSelect.value === "lunar";
    solarField.hidden = isLunar;
    lunarFields.hidden = !isLunar;
    repeatInput.disabled = isLunar;
    if (isLunar) repeatInput.checked = true;
    repeatHint.hidden = !isLunar;
    updateLunarPreview();
  }

  calendarSelect.addEventListener("change", syncCalendar);
  [lunarMonthInput, lunarDayInput, lunarLeapInput].forEach((el) =>
    el.addEventListener("change", updateLunarPreview)
  );
  syncCalendar();

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    clearErrors(form);
    const title = fieldValue(form, "title").trim();
    const calendar = fieldValue(form, "calendar") || "solar";
    const date = fieldValue(form, "date");
    const category = fieldValue(form, "category");
    const pinned = checkboxValue(form, "pinned");
    const note = fieldValue(form, "note").trim();
    const remindRaw = fieldValue(form, "remindDays");
    const remindDays = Number(remindRaw);

    if (!title) {
      setFieldError(form, "title", "请填写名称");
      return;
    }
    let payload;
    if (calendar === "lunar") {
      if (!isLunarSupported()) {
        setFieldError(form, "calendar", "当前浏览器不支持农历转换，请改用公历");
        return;
      }
      const lunarMonth = Number(lunarMonthInput.value);
      const lunarDay = Number(lunarDayInput.value);
      const lunarLeapMonth = lunarLeapInput.checked;
      if (!Number.isInteger(lunarMonth) || lunarMonth < 1 || lunarMonth > 12) {
        setFieldError(form, "lunarMonth", "请选择农历月份");
        return;
      }
      if (!Number.isInteger(lunarDay) || lunarDay < 1 || lunarDay > 30) {
        setFieldError(form, "lunarDay", "请选择农历日期");
        return;
      }
      const occ = nextOccurrence(
        { calendar: "lunar", lunarMonth, lunarDay, lunarLeapMonth, repeatYearly: true, date: "" },
        new Date()
      );
      if (!occ) {
        setFieldError(form, "lunarDay", "无法计算下一次农历日期，请更换月份或日期");
        return;
      }
      payload = {
        title,
        date: occ.ymd,
        calendar: "lunar",
        lunarMonth,
        lunarDay,
        lunarLeapMonth,
        category,
        repeatYearly: true,
        pinned,
        remindDays,
        note,
      };
    } else {
      if (!date) {
        setFieldError(form, "date", "请选择日期");
        return;
      }
      payload = {
        title,
        date,
        calendar: "solar",
        lunarMonth: null,
        lunarDay: null,
        lunarLeapMonth: false,
        category,
        repeatYearly: checkboxValue(form, "repeatYearly"),
        pinned,
        remindDays,
        note,
      };
    }
    if (!Number.isInteger(remindDays) || remindDays < 0 || remindDays > 30) {
      setFieldError(form, "remindDays", "提前提醒天数必须是 0–30 的整数");
      return;
    }

    const saveBtn = form.querySelector('[data-action="save"]');
    setBusy(saveBtn, true, "保存中…");
    try {
      if (isEdit) {
        await ctx.api.put(`/api/important-days/${day.id}`, payload);
        toast("重要日子已更新", "success");
      } else {
        await ctx.api.post("/api/important-days", payload);
        toast("重要日子已创建", "success");
      }
      modal.close();
      await ctx.reload();
    } catch (err) {
      setBusy(saveBtn, false);
      if (err.field) setFieldError(form, err.field, err.message);
      else setFieldError(form, null, err.message || "保存失败");
    }
  });
}

async function deleteDay(ctx, day) {
  const ok = await confirmDialog({
    title: "删除重要日子",
    message: `确定删除“${day.title}”吗？删除后无法恢复。`,
    confirmText: "删除",
    danger: true,
  });
  if (!ok) return;
  try {
    await ctx.api.del(`/api/important-days/${day.id}`);
    toast("重要日子已删除", "success");
    await ctx.reload();
  } catch (err) {
    toast(err.message || "删除失败", "error");
  }
}

export default {
  render(container, ctx) {
    const days = ctx.state.importantDays || [];
    const now = new Date();
    lastDay = toYMD(now);

    const { upcoming, past, groups } = computeEntries(days, now);
    const heroEntry = upcoming[0] || null;
    const heroLabel = "最近一件重要日子（置顶优先）";

    let heroHtml;
    if (!days.length) {
      heroHtml = "";
    } else if (heroEntry) {
      const { day, occ } = heroEntry;
      const bigText = occ.isToday ? "就是今天" : `还有 ${occ.daysLeft} 天`;
      const sub = day.calendar === "lunar"
        ? "每年重复 · 农历"
        : day.repeatYearly
          ? `每年重复${occ.anniversaryNumber ? ` · 第 ${occ.anniversaryNumber} 周年` : ""}`
          : "一次性";
      heroHtml = `
        <div class="hero-card">
          <div>
            <div class="hero-label">${heroLabel}</div>
            <div class="hero-title">${esc(day.title)}<span class="hero-date">${formatDateShort(occ.ymd, now)}</span></div>
            <div class="row-meta">${esc(dayMeta(day, occ))}</div>
          </div>
          <div class="hero-countdown">
            <div class="countdown-big${occ.isToday ? " today" : ""}">${esc(bigText)}</div>
            <div class="countdown-sub">${esc(sub)}</div>
          </div>
        </div>`;
    } else {
      heroHtml = `
        <div class="hero-card">
          <div>
            <div class="hero-label">${heroLabel}</div>
            <div class="hero-title muted">暂无临近的重要日子</div>
          </div>
        </div>`;
    }

    const groupsHtml = GROUP_ORDER.map((title) => {
      const entries = groups.get(title) || [];
      if (!entries.length) return "";
      return `
        <div class="day-group-title">${title}</div>
        <div class="day-list">${entries.map((entry) => renderDayRow(entry, now)).join("")}</div>`;
    }).join("");

    const pastHtml = past.length
      ? `<details class="completed-wrap">
          <summary>已过的重要日子（${past.length}）</summary>
          <div style="margin-top:8px"><div class="day-list">${past.map((entry) => renderDayRow(entry, now, { past: true })).join("")}</div></div>
        </details>`
      : "";

    container.innerHTML = `
      <div class="page-head">
        <div>
          <h1>重要日子</h1>
          <p class="page-sub">重要日子是日历性日期，不勾选完成；支持公历和农历生日，每年重复会自动算下一次，遇到 2 月 29 日或农历无闰月时按就近规则处理。</p>
        </div>
        <div class="page-actions">
          <button class="btn btn-primary" id="new-day-btn" type="button">＋ 新建重要日子</button>
        </div>
      </div>
      ${!days.length ? `
        <div class="empty-state">
          <div class="empty-title">还没有重要日子</div>
          <div>记录生日、纪念日、考试等日期，打开首页就能看到倒计时。</div>
          <div class="empty-actions"><button class="btn btn-primary" id="empty-new-day-btn" type="button">＋ 新建重要日子</button></div>
        </div>` : `
        ${heroHtml}
        <div style="margin-top:12px">
          ${groupsHtml || `<div class="empty-state"><div class="empty-title">暂无即将到来的重要日子</div><div>可以新建一条，或查看下方已过的记录。</div></div>`}
        </div>
        ${pastHtml}
      `}`;

    container.querySelectorAll("#new-day-btn, #empty-new-day-btn").forEach((btn) =>
      btn.addEventListener("click", () => openDayForm(ctx))
    );
    container.querySelectorAll(".js-day-edit").forEach((btn) =>
      btn.addEventListener("click", () => {
        const day = days.find((d) => d.id === btn.dataset.id);
        if (day) openDayForm(ctx, day);
      })
    );
    container.querySelectorAll(".js-day-delete").forEach((btn) =>
      btn.addEventListener("click", () => {
        const day = days.find((d) => d.id === btn.dataset.id);
        if (day) deleteDay(ctx, day);
      })
    );

    // 跨天时刷新一次，保证倒计时与提醒高亮正确
    ctx.onTick(() => {
      if (toYMD(new Date()) !== lastDay) ctx.refresh();
    });
  },
};
