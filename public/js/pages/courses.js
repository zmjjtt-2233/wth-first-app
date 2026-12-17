import {
  clearErrors,
  confirmDialog,
  esc,
  fieldValue,
  setBusy,
  setFieldError,
} from "../ui/form.js";
import { openModal } from "../ui/modal.js";
import { toast } from "../ui/toast.js";
import {
  addDays,
  courseStatus,
  coursesOnDate,
  formatDateShort,
  formatTimeHM,
  mondayOfWeek,
  parseYMD,
  toYMD,
  weekdayLabel,
  weekdayName,
  weekdayNumber,
} from "../date-utils.js";

const DAY_NAMES = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"];
let viewYMD = null;
let viewMode = "day";

function normalizeText(value) {
  return String(value ?? "")
    .normalize("NFKC")
    .trim()
    .toLowerCase()
    .replace(/\s+/g, " ");
}

function courseKey(course) {
  return [
    normalizeText(course.name),
    Number(course.weekday),
    normalizeText(course.start),
    normalizeText(course.end),
  ].join("|");
}

function openCourseForm(ctx, course = null, defaultWeekday = null) {
  const isEdit = !!course;
  const initialWeekday = course
    ? Number(course.weekday)
    : defaultWeekday || weekdayNumber(new Date());
  const weekdayOptions = DAY_NAMES.map(
    (label, index) =>
      `<option value="${index + 1}" ${Number(initialWeekday) === index + 1 ? "selected" : ""}>${label}</option>`
  ).join("");

  const form = document.createElement("form");
  form.innerHTML = `
    <div class="form-grid">
      <div class="field full">
        <label for="course-name">课程名 *</label>
        <input id="course-name" name="name" type="text" maxlength="60" value="${esc(course ? course.name : "")}" placeholder="例如：高等数学">
        <div class="field-error" data-error-for="name"></div>
      </div>
      <div class="field">
        <label for="course-weekday">星期 *</label>
        <select id="course-weekday" name="weekday">${weekdayOptions}</select>
        <div class="field-error" data-error-for="weekday"></div>
      </div>
      <div class="field">
        <label>起止时间 *</label>
        <div style="display:flex;align-items:center;gap:6px">
          <input name="start" type="time" aria-label="开始时间" value="${esc(course ? course.start : "")}" style="flex:1;min-width:0">
          <span>—</span>
          <input name="end" type="time" aria-label="结束时间" value="${esc(course ? course.end : "")}" style="flex:1;min-width:0">
        </div>
        <div class="field-error" data-error-for="start"></div>
        <div class="field-error" data-error-for="end"></div>
      </div>
      <div class="field">
        <label for="course-location">地点</label>
        <input id="course-location" name="location" type="text" maxlength="120" value="${esc(course ? course.location : "")}" placeholder="例如：教三 201">
        <div class="field-error" data-error-for="location"></div>
      </div>
      <div class="field">
        <label for="course-teacher">教师</label>
        <input id="course-teacher" name="teacher" type="text" maxlength="120" value="${esc(course ? course.teacher : "")}" placeholder="例如：王老师">
        <div class="field-error" data-error-for="teacher"></div>
      </div>
      <div class="field full">
        <label for="course-note">备注</label>
        <textarea id="course-note" name="note" maxlength="500" placeholder="可选，例如：带教材">${esc(course ? course.note : "")}</textarea>
        <div class="field-error" data-error-for="note"></div>
      </div>
    </div>
    <div class="note-box" style="margin-top:12px">课程按每周重复显示；同一门课在不同星期或不同时间请分别添加。</div>
    <div class="form-actions">
      <button type="button" class="btn btn-secondary" data-action="cancel">取消</button>
      <button type="submit" class="btn btn-primary" data-action="save">${isEdit ? "保存修改" : "添加课程"}</button>
    </div>`;

  const modal = openModal({
    title: isEdit ? "编辑课程" : "手动添加课程",
    body: form,
    size: "md",
  });
  form.querySelector('[data-action="cancel"]').addEventListener("click", () => modal.close());

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    clearErrors(form);
    const name = fieldValue(form, "name").trim();
    const weekday = Number(fieldValue(form, "weekday"));
    const start = fieldValue(form, "start");
    const end = fieldValue(form, "end");
    const location = fieldValue(form, "location").trim();
    const teacher = fieldValue(form, "teacher").trim();
    const note = fieldValue(form, "note").trim();

    if (!name) {
      setFieldError(form, "name", "请填写课程名");
      return;
    }
    if (!Number.isInteger(weekday) || weekday < 1 || weekday > 7) {
      setFieldError(form, "weekday", "请选择星期");
      return;
    }
    if (!start) {
      setFieldError(form, "start", "请填写开始时间");
      return;
    }
    if (!end) {
      setFieldError(form, "end", "请填写结束时间");
      return;
    }
    if (start >= end) {
      setFieldError(form, "end", "结束时间必须晚于开始时间");
      return;
    }

    const payload = { name, weekday, start, end, location, teacher, note };
    const duplicate = (ctx.state.courses || []).find(
      (item) => item.id !== (course && course.id) && courseKey(item) === courseKey(payload)
    );
    if (duplicate) {
      const ok = await confirmDialog({
        title: "课程可能重复",
        message: `已存在同名同时间段的课程“${duplicate.name}”（${weekdayLabel(duplicate.weekday)} ${duplicate.start}–${duplicate.end}），仍要保存吗？`,
        confirmText: "仍然保存",
      });
      if (!ok) return;
    }

    const saveBtn = form.querySelector('[data-action="save"]');
    setBusy(saveBtn, true, "保存中…");
    try {
      if (isEdit) {
        await ctx.api.put(`/api/courses/${course.id}`, payload);
        toast("课程已更新", "success");
      } else {
        await ctx.api.post("/api/courses", payload);
        toast("课程已添加", "success");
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

async function deleteCourse(ctx, course) {
  const ok = await confirmDialog({
    title: "删除课程",
    message: `确定删除“${course.name}”（${weekdayLabel(course.weekday)} ${course.start}–${course.end}）吗？删除后无法恢复。`,
    confirmText: "删除",
    danger: true,
  });
  if (!ok) return;
  try {
    await ctx.api.del(`/api/courses/${course.id}`);
    toast("课程已删除", "success");
    await ctx.reload();
  } catch (err) {
    toast(err.message || "删除失败", "error");
  }
}

function renderCourseRow(course, date, now, { nextStartMs = null } = {}) {
  const isToday = toYMD(date) === toYMD(now);
  const status = isToday ? courseStatus(course, date, now) : null;
  let statusBadge = "";
  if (status) {
    if (status.state === "ongoing") {
      statusBadge = `<span class="badge badge-accent">进行中 · 剩余 ${status.remainingMinutes} 分</span>`;
    } else if (status.state === "upcoming") {
      statusBadge =
        nextStartMs !== null && status.start.getTime() === nextStartMs
          ? `<span class="badge badge-accent">下一节 ${formatTimeHM(status.start)}</span>`
          : `<span class="badge">待上课</span>`;
    } else {
      statusBadge = `<span class="badge">已结束</span>`;
    }
  }
  const sub = [course.location, course.teacher].filter(Boolean).map(esc).join(" · ");
  const note = course.note ? `备注：${esc(course.note)}` : "";
  const meta = [sub, note].filter(Boolean).join(" · ");
  const sourceBadge =
    course.source === "import"
      ? `<span class="badge badge-outline">导入</span>`
      : `<span class="badge badge-outline">手动</span>`;
  return `
    <div class="course-row js-course-row" role="button" tabindex="0" data-id="${esc(course.id)}" style="cursor:pointer">
      <div class="course-time">${esc(course.start)}–${esc(course.end)}</div>
      <div class="course-main">
        <div class="course-name">${esc(course.name)} ${statusBadge}</div>
        <div class="course-meta">${meta || "地点、教师未填写"}</div>
      </div>
      <div class="row-actions">
        ${sourceBadge}
        <button class="btn btn-ghost btn-sm js-course-edit" type="button" data-id="${esc(course.id)}">编辑</button>
        <button class="btn btn-ghost btn-sm js-course-delete" type="button" data-id="${esc(course.id)}">删除</button>
      </div>
    </div>`;
}

function openImportModal(ctx) {
  const state = {
    sessionId: null,
    preview: null,
    finished: false,
    loadingCaptcha: false,
  };
  const body = document.createElement("div");
  const modal = openModal({
    title: "从 smartcourse 导入课程",
    body,
    size: "lg",
    onClose: () => {
      if (state.sessionId && !state.finished) {
        const sid = state.sessionId;
        state.sessionId = null;
        ctx.api.post("/api/smartcourse/cancel", { sessionId: sid }).catch(() => {});
      }
    },
  });

  async function refreshCaptcha(showLoading = true) {
    const img = body.querySelector("#sc-captcha-img");
    const status = body.querySelector("[data-captcha-status]");
    const formError = body.querySelector("[data-form-error]");
    if (formError) formError.textContent = "";
    if (showLoading && status) status.textContent = "验证码加载中…";
    try {
      const data = await ctx.api.post("/api/smartcourse/captcha", {});
      state.sessionId = data.sessionId;
      if (img) {
        img.src = data.imageDataUrl;
        img.style.display = "block";
      }
      if (status) status.textContent = "点击图片或“换一张”可刷新验证码";
    } catch (err) {
      if (img) img.style.display = "none";
      if (status) status.textContent = "";
      if (formError) formError.textContent = err.message || "验证码加载失败，请重试";
    }
  }

  function renderLoginStep() {
    body.innerHTML = `
      <div class="note-box" style="margin-bottom:12px">
        使用 smartcourse 的学号、密码和验证码登录。密码只用于本次登录，不会保存到数据文件或备份中。
      </div>
      <form id="sc-login-form" class="form-grid" autocomplete="off">
        <div class="field">
          <label for="sc-student-id">学号 *</label>
          <input id="sc-student-id" name="studentId" type="text" maxlength="40" placeholder="请输入学号">
          <div class="field-error" data-error-for="studentId"></div>
        </div>
        <div class="field">
          <label for="sc-password">密码 *</label>
          <input id="sc-password" name="password" type="password" maxlength="80" placeholder="请输入密码">
          <div class="field-error" data-error-for="password"></div>
        </div>
        <div class="field full">
          <label for="sc-captcha">验证码 *</label>
          <div style="display:flex;gap:8px;align-items:center">
            <input id="sc-captcha" name="captcha" type="text" maxlength="10" placeholder="请输入验证码" style="flex:1;min-width:0">
            <button type="button" class="btn btn-secondary btn-sm" data-action="refresh-captcha">换一张</button>
          </div>
          <div style="margin-top:6px;min-height:42px">
            <img id="sc-captcha-img" alt="验证码" title="点击刷新验证码" style="height:40px;border:1px solid var(--border);border-radius:6px;background:#fff;cursor:pointer;display:none">
          </div>
          <div class="field-hint" data-captcha-status></div>
          <div class="field-error" data-error-for="captcha"></div>
        </div>
        <div class="field-error full" data-form-error></div>
        <div class="form-actions">
          <button type="button" class="btn btn-secondary" data-action="cancel">取消</button>
          <button type="submit" class="btn btn-primary" data-action="login">登录并识别课表</button>
        </div>
      </form>`;

    const form = body.querySelector("#sc-login-form");
    const img = body.querySelector("#sc-captcha-img");
    const loginBtn = form.querySelector('[data-action="login"]');
    img.addEventListener("click", () => refreshCaptcha());
    form.querySelector('[data-action="refresh-captcha"]').addEventListener("click", () => refreshCaptcha());
    form.querySelector('[data-action="cancel"]').addEventListener("click", closeWithCancel);

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      clearErrors(form);
      const formError = form.querySelector("[data-form-error]");
      if (formError) formError.textContent = "";
      const studentId = fieldValue(form, "studentId").trim();
      const password = fieldValue(form, "password");
      const captcha = fieldValue(form, "captcha").trim();
      if (!studentId) {
        setFieldError(form, "studentId", "请填写学号");
        return;
      }
      if (!password) {
        setFieldError(form, "password", "请填写密码");
        return;
      }
      if (!captcha) {
        setFieldError(form, "captcha", "请填写验证码");
        return;
      }
      if (!state.sessionId) {
        if (formError) formError.textContent = "验证码尚未加载完成，请点击“换一张”重试";
        return;
      }
      setBusy(loginBtn, true, "正在登录并识别课表…");
      try {
        const result = await ctx.api.post("/api/smartcourse/login", {
          sessionId: state.sessionId,
          studentId,
          password,
          captcha,
        });
        state.sessionId = result.sessionId;
        state.preview = result.preview;
        setBusy(loginBtn, false);
        renderPreviewStep();
      } catch (err) {
        setBusy(loginBtn, false);
        if (err.field) {
          setFieldError(form, err.field, err.message);
        } else if (formError) {
          formError.textContent = err.message || "登录失败，请检查后重试";
        }
        if (err.code === "CAPTCHA_INVALID") {
          form.querySelector("#sc-captcha").value = "";
          await refreshCaptcha(false);
        }
      }
    });

    refreshCaptcha();
  }

  function renderPreviewStep() {
    const preview = state.preview || { count: 0, lessonsCount: 0, courses: [] };
    const rows = (preview.courses || [])
      .map(
        (course) => `
          <tr>
            <td>${esc(weekdayLabel(course.weekday))}</td>
            <td>${esc(course.start)}–${esc(course.end)}</td>
            <td>${esc(course.name)}</td>
            <td>${esc([course.location, course.teacher].filter(Boolean).join(" · ") || "—")}</td>
          </tr>`
      )
      .join("");
    body.innerHTML = `
      <div class="note-box" style="margin-bottom:12px">
        识别到 <strong>${preview.count}</strong> 门课程，<strong>${preview.lessonsCount}</strong> 条上课时间。请确认课表后选择导入方式。
      </div>
      <div style="max-height:260px;overflow:auto;border:1px solid var(--border);border-radius:8px;margin-bottom:12px">
        <table class="forecast-table" style="margin-top:0">
          <thead><tr><th>星期</th><th>时间</th><th>课程</th><th>地点 / 教师</th></tr></thead>
          <tbody>${rows}</tbody>
        </table>
      </div>
      <form id="sc-import-form">
        <div class="field">
          <label>导入方式</label>
          <div class="radio-row">
            <label class="check-row"><input type="radio" name="mode" value="merge" checked> 合并：保留现有课程，跳过同名同时间段的重复课程</label>
            <label class="check-row"><input type="radio" name="mode" value="overwrite"> 覆盖：用本次识别结果替换全部现有课程</label>
          </div>
          <div class="field-hint">合并不会修改已有的手动课程；覆盖会先清空当前课程再导入。</div>
          <div class="field-error" data-error-for="mode"></div>
        </div>
        <div class="field-error" data-form-error></div>
        <div class="form-actions">
          <button type="button" class="btn btn-secondary" data-action="cancel">取消</button>
          <button type="submit" class="btn btn-primary" data-action="import">确认导入</button>
        </div>
      </form>`;

    const form = body.querySelector("#sc-import-form");
    const importBtn = form.querySelector('[data-action="import"]');
    form.querySelector('[data-action="cancel"]').addEventListener("click", closeWithCancel);
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      clearErrors(form);
      const mode = form.querySelector('input[name="mode"]:checked')?.value || "merge";
      setBusy(importBtn, true, "正在导入…");
      try {
        const result = await ctx.api.post("/api/smartcourse/import", {
          sessionId: state.sessionId,
          mode,
        });
        state.finished = true;
        state.sessionId = null;
        setBusy(importBtn, false);
        modal.close();
        toast(
          `导入完成：本次新增 ${result.imported} 条，跳过 ${result.skipped} 条，当前共 ${result.total} 条。`,
          "success",
          4200
        );
        await ctx.reload();
      } catch (err) {
        setBusy(importBtn, false);
        if (err.code === "SESSION_EXPIRED" || err.code === "NO_PREVIEW") {
          state.finished = true;
          state.sessionId = null;
          modal.close();
          toast(err.message || "登录会话已过期，请重新登录", "error");
          return;
        }
        if (err.field) setFieldError(form, err.field, err.message);
        else {
          const formError = form.querySelector("[data-form-error]");
          if (formError) formError.textContent = err.message || "导入失败，请重试";
        }
      }
    });
  }

  async function closeWithCancel() {
    const sid = state.sessionId;
    state.finished = true;
    state.sessionId = null;
    if (sid) {
      try {
        await ctx.api.post("/api/smartcourse/cancel", { sessionId: sid });
      } catch {
        /* 会话清理失败不影响关闭弹窗 */
      }
    }
    modal.close();
  }

  renderLoginStep();
}

function openPhotoImportModal(ctx) {
  const MAX_IMAGE_BYTES = 8 * 1024 * 1024;
  const TIME_RE = /^([01]\d|2[0-3]):[0-5]\d$/;
  let closed = false;
  const state = {
    imageDataUrl: "",
    imageName: "",
    processing: false,
    error: "",
    text: "",
    courses: [],
    warnings: [],
    count: 0,
    lessonsCount: 0,
  };
  const body = document.createElement("div");
  const modal = openModal({
    title: "通过照片识别导入课表",
    body,
    size: "lg",
    onClose: () => {
      closed = true;
    },
  });

  function showError(field, message) {
    if (field) {
      const el = body.querySelector(`[data-error-for="${field}"]`);
      if (el) {
        el.textContent = message;
        return;
      }
    }
    const formError = body.querySelector("[data-form-error]");
    if (formError) formError.textContent = message;
    else setFieldError(body, null, message);
  }

  function renderUploadStep() {
    const preview = state.imageDataUrl
      ? `<div class="photo-preview-wrap"><img class="photo-preview" alt="课表照片预览" src="${esc(state.imageDataUrl)}"></div>`
      : "";
    const status = state.processing
      ? `<div class="loading-state">正在识别照片中的文字，请稍候…</div>`
      : state.error
        ? `<div class="error-box">${esc(state.error)}</div>`
        : "";
    const buttons = state.imageDataUrl
      ? `<button type="button" class="btn btn-primary" data-action="retry-ocr" ${state.processing ? "disabled" : ""}>重新识别</button>
         <button type="button" class="btn btn-secondary" data-action="choose-photo" ${state.processing ? "disabled" : ""}>重新选择照片</button>`
      : `<button type="button" class="btn btn-primary" data-action="choose-photo">选择课表照片</button>`;
    body.innerHTML = `
      <div class="note-box" style="margin-bottom:12px">
        选择一张课表照片，识别后会先进入预览，可修改课程再确认导入。照片只在本机识别，不会保存到数据文件或备份中。
      </div>
      <div class="photo-drop">
        <input id="photo-file" type="file" accept="image/png,image/jpeg,image/bmp,image/gif,image/webp" hidden>
        ${preview}
        ${status}
        <div class="photo-upload-actions">${buttons}</div>
        <div class="field-hint">支持 JPG / PNG / BMP / WebP，单张不超过 8MB；请尽量使用清晰的课表截图或照片。</div>
      </div>
      <div class="form-actions">
        <button type="button" class="btn btn-secondary" data-action="cancel">取消</button>
      </div>`;
    const fileInput = body.querySelector("#photo-file");
    const chooseButtons = body.querySelectorAll('[data-action="choose-photo"]');
    chooseButtons.forEach((btn) =>
      btn.addEventListener("click", () => {
        if (state.processing) return;
        fileInput.click();
      })
    );
    const retry = body.querySelector('[data-action="retry-ocr"]');
    if (retry) retry.addEventListener("click", () => startOcr());
    const cancel = body.querySelector('[data-action="cancel"]');
    if (cancel) cancel.addEventListener("click", () => modal.close());

    fileInput.addEventListener("change", () => {
      const file = fileInput.files && fileInput.files[0];
      if (!file) return;
      if (!String(file.type || "").startsWith("image/")) {
        state.error = "请选择 JPG、PNG、BMP 或 WebP 图片";
        renderUploadStep();
        return;
      }
      if (file.size > MAX_IMAGE_BYTES) {
        state.error = "图片过大，请选择 8MB 以内的课表照片";
        renderUploadStep();
        return;
      }
      const reader = new FileReader();
      reader.onload = () => {
        if (closed) return;
        state.imageDataUrl = String(reader.result || "");
        state.imageName = file.name || "";
        state.error = "";
        startOcr();
      };
      reader.onerror = () => {
        if (closed) return;
        state.error = "读取照片失败，请重新选择";
        renderUploadStep();
      };
      reader.readAsDataURL(file);
    });
  }

  async function startOcr() {
    if (closed || state.processing || !state.imageDataUrl) return;
    state.processing = true;
    state.error = "";
    renderUploadStep();
    try {
      const result = await ctx.api.post("/api/course-photo/ocr", {
        imageDataUrl: state.imageDataUrl,
      });
      if (closed || !body.isConnected) return;
      state.processing = false;
      state.text = typeof result.text === "string" ? result.text : "";
      state.courses = Array.isArray(result.courses) ? result.courses : [];
      state.warnings = Array.isArray(result.warnings) ? result.warnings : [];
      state.count = Number(result.count) || 0;
      state.lessonsCount = Number(result.lessonsCount) || state.courses.length;
      renderPreviewStep();
    } catch (err) {
      if (closed || !body.isConnected) return;
      state.processing = false;
      state.error = err.message || "照片识别失败，请换一张更清晰的照片重试";
      renderUploadStep();
    }
  }

  function photoCourseRowHtml(course, index) {
    const weekday = Number(course.weekday) || 1;
    const weekdayOptions = DAY_NAMES.map(
      (label, i) => `<option value="${i + 1}" ${weekday === i + 1 ? "selected" : ""}>${label}</option>`
    ).join("");
    return `
      <div class="photo-course-row" data-index="${index}">
        <div class="photo-course-line">
          <select data-field="weekday" aria-label="星期">${weekdayOptions}</select>
          <input type="time" data-field="start" aria-label="开始时间" value="${esc(course.start || "")}">
          <span>—</span>
          <input type="time" data-field="end" aria-label="结束时间" value="${esc(course.end || "")}">
          <button type="button" class="btn btn-secondary btn-sm" data-action="remove-row">移除</button>
        </div>
        <div class="photo-course-line">
          <input data-field="name" class="photo-name" type="text" maxlength="60" value="${esc(course.name || "")}" placeholder="课程名">
          <input data-field="location" type="text" maxlength="120" value="${esc(course.location || "")}" placeholder="地点">
          <input data-field="teacher" type="text" maxlength="120" value="${esc(course.teacher || "")}" placeholder="教师">
        </div>
      </div>`;
  }

  function renderPreviewStep() {
    const count = state.courses.length;
    const rows = count
      ? state.courses.map((course, index) => photoCourseRowHtml(course, index)).join("")
      : `<div class="week-empty">没有识别到课程。可以修改下面的识别文本后重新解析，或手动添加一行。</div>`;
    const warnings = state.warnings.length
      ? `<div class="note-box" style="margin-top:10px">${state.warnings.map((item) => esc(item)).join("<br>")}</div>`
      : "";
    body.innerHTML = `
      <div class="note-box" style="margin-bottom:12px">
        ${count ? `识别到 <strong>${count}</strong> 条上课时间，${state.count || count} 门课程。` : "没有从照片中解析出课程。"}
        请在确认前检查课程名、星期、时间和地点；可以直接修改下方内容。
      </div>
      <div class="field">
        <label for="photo-text">识别出的文字（可修改后重新解析）</label>
        <textarea id="photo-text" class="photo-text">${esc(state.text)}</textarea>
        <div class="field-error" data-error-for="text"></div>
      </div>
      <div class="photo-upload-actions">
        <button type="button" class="btn btn-secondary btn-sm" data-action="reparse">重新解析文本</button>
        <button type="button" class="btn btn-secondary btn-sm" data-action="choose-another">重新选择照片</button>
      </div>
      <div class="field" style="margin-top:12px">
        <label>识别结果（可逐项修改）</label>
        <div id="photo-course-list" class="photo-course-list">${rows}</div>
        <div class="field-error" data-error-for="courses"></div>
        <button type="button" class="btn btn-secondary btn-sm" data-action="add-row">＋ 添加一行</button>
      </div>
      ${warnings}
      <form id="photo-import-form">
        <div class="field">
          <label>导入方式</label>
          <div class="radio-row">
            <label class="check-row"><input type="radio" name="mode" value="merge" checked> 合并：保留现有课程，跳过同名同时间段的重复课程</label>
            <label class="check-row"><input type="radio" name="mode" value="overwrite"> 覆盖：用本次识别结果替换全部现有课程</label>
          </div>
          <div class="field-hint">合并不会修改已有的手动课程；覆盖会先清空当前课程再导入。</div>
          <div class="field-error" data-error-for="mode"></div>
        </div>
        <div class="field-error" data-form-error></div>
        <div class="form-actions">
          <button type="button" class="btn btn-secondary" data-action="cancel">取消</button>
          <button type="submit" class="btn btn-primary" data-action="import" ${count ? "" : "disabled"}>确认导入</button>
        </div>
      </form>`;

    const textarea = body.querySelector("#photo-text");
    textarea.addEventListener("input", () => {
      state.text = textarea.value;
    });
    body.querySelector('[data-action="choose-another"]').addEventListener("click", () => {
      state.imageDataUrl = "";
      state.imageName = "";
      state.text = "";
      state.courses = [];
      state.warnings = [];
      state.count = 0;
      state.lessonsCount = 0;
      state.error = "";
      renderUploadStep();
    });
    body.querySelector('[data-action="add-row"]').addEventListener("click", () => {
      state.courses.push({
        name: "",
        weekday: 1,
        start: "08:00",
        end: "09:40",
        location: "",
        teacher: "",
        note: "",
      });
      renderPreviewStep();
    });
    body.querySelector('[data-action="cancel"]').addEventListener("click", () => modal.close());
    body.querySelector('[data-action="reparse"]').addEventListener("click", async (event) => {
      const btn = event.currentTarget;
      clearErrors(body);
      const text = textarea.value;
      state.text = text;
      if (!text.trim()) {
        showError("text", "请先粘贴或编辑识别文本");
        return;
      }
      setBusy(btn, true, "正在解析…");
      try {
        const result = await ctx.api.post("/api/course-photo/parse", { text });
        if (closed || !body.isConnected) return;
        state.courses = Array.isArray(result.courses) ? result.courses : [];
        state.warnings = Array.isArray(result.warnings) ? result.warnings : [];
        state.count = Number(result.count) || 0;
        state.lessonsCount = Number(result.lessonsCount) || state.courses.length;
        renderPreviewStep();
      } catch (err) {
        if (closed || !body.isConnected) return;
        setBusy(btn, false);
        if (err.field) showError(err.field, err.message);
        else showError(null, err.message || "解析失败，请检查识别文本");
      }
    });

    const list = body.querySelector("#photo-course-list");
    const syncCourse = (event) => {
      const target = event.target.closest("[data-field]");
      if (!target) return;
      const row = target.closest(".photo-course-row");
      const index = Number(row && row.dataset.index);
      const course = state.courses[index];
      if (!course) return;
      const field = target.dataset.field;
      course[field] = field === "weekday" ? Number(target.value) : target.value;
    };
    list.addEventListener("input", syncCourse);
    list.addEventListener("change", syncCourse);
    list.addEventListener("click", (event) => {
      const btn = event.target.closest('[data-action="remove-row"]');
      if (!btn) return;
      const row = btn.closest(".photo-course-row");
      const index = Number(row && row.dataset.index);
      if (!Number.isInteger(index) || index < 0) return;
      state.courses.splice(index, 1);
      renderPreviewStep();
    });

    const form = body.querySelector("#photo-import-form");
    const importBtn = form.querySelector('[data-action="import"]');
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      clearErrors(body);
      const courses = state.courses.map((course) => ({
        name: String(course.name || "").trim(),
        weekday: Number(course.weekday),
        start: String(course.start || "").trim(),
        end: String(course.end || "").trim(),
        location: String(course.location || "").trim(),
        teacher: String(course.teacher || "").trim(),
      }));
      if (!courses.length) {
        showError("courses", "没有可导入的课程，请重新解析文本或手动添加一行");
        return;
      }
      for (let i = 0; i < courses.length; i += 1) {
        const course = courses[i];
        if (!course.name) {
          showError("courses", `第 ${i + 1} 行：请填写课程名`);
          return;
        }
        if (!Number.isInteger(course.weekday) || course.weekday < 1 || course.weekday > 7) {
          showError("courses", `第 ${i + 1} 行：星期无效`);
          return;
        }
        if (!TIME_RE.test(course.start) || !TIME_RE.test(course.end)) {
          showError("courses", `第 ${i + 1} 行：请填写有效的起止时间`);
          return;
        }
        if (course.start >= course.end) {
          showError("courses", `第 ${i + 1} 行：结束时间必须晚于开始时间`);
          return;
        }
      }
      const mode = form.querySelector('input[name="mode"]:checked')?.value || "merge";
      setBusy(importBtn, true, "正在导入…");
      try {
        const result = await ctx.api.post("/api/course-photo/import", { courses, mode });
        if (closed) return;
        setBusy(importBtn, false);
        modal.close();
        toast(
          `导入完成：本次新增 ${result.imported} 条，跳过 ${result.skipped} 条，当前共 ${result.total} 条。`,
          "success",
          4200
        );
        await ctx.reload();
      } catch (err) {
        if (closed || !body.isConnected) return;
        setBusy(importBtn, false);
        if (err.field) showError(err.field, err.message);
        else showError(null, err.message || "导入失败，请重试");
      }
    });
  }

  renderUploadStep();
}

function emptyStateHtml() {
  return `
    <div class="empty-state">
      <div class="empty-title">这里还没有课程</div>
      <div>可以从 smartcourse 导入课表，可以用课表照片识别，也可以先手动添加一门课。</div>
      <div class="empty-actions">
        <button class="btn btn-secondary js-import-btn" type="button">从 smartcourse 导入</button>
        <button class="btn btn-secondary js-photo-import-btn" type="button">照片识别导入</button>
        <button class="btn btn-primary js-add-course-btn" type="button">＋ 手动添加</button>
      </div>
    </div>`;
}

export default {
  render(container, ctx) {
    const now = new Date();
    const todayYMD = toYMD(now);
    if (!viewYMD) viewYMD = todayYMD;
    const selectedDate = parseYMD(viewYMD);
    const isTodaySelected = viewYMD === todayYMD;
    const courses = ctx.state.courses || [];
    const todayCourses = coursesOnDate(courses, now);
    const upcomingToday = todayCourses.filter((c) => courseStatus(c, now, now).state === "upcoming");
    const nextStartMs = upcomingToday.length
      ? Math.min(...upcomingToday.map((c) => courseStatus(c, now, now).start.getTime()))
      : null;

    const weekStart = mondayOfWeek(selectedDate);
    const weekDates = Array.from({ length: 7 }, (_, i) => addDays(weekStart, i));
    const currentMondayYMD = toYMD(mondayOfWeek(now));
    const isCurrentWeek = toYMD(weekStart) === currentMondayYMD;
    const weekTotal = weekDates.reduce((sum, date) => sum + coursesOnDate(courses, date).length, 0);

    let bodyHtml;
    if (viewMode === "week") {
      const weekRange = `${formatDateShort(toYMD(weekDates[0]), now)}–${formatDateShort(toYMD(weekDates[6]), now)}`;
      if (weekTotal === 0) {
        bodyHtml = `
          <div class="page-head"><div><h2>${isCurrentWeek ? "本周课表" : "该周课表"}（${weekRange}）· 0 节</h2></div></div>
          ${emptyStateHtml()}`;
      } else {
        const groupsHtml = weekDates
          .map((date) => {
            const list = coursesOnDate(courses, date);
            const dateYMD = toYMD(date);
            const label = `${formatDateShort(dateYMD, now)} ${weekdayLabel(weekdayNumber(date))}${dateYMD === todayYMD ? " · 今天" : ""}`;
            const rows = list.length
              ? `<div class="card" style="padding:4px 14px">${list.map((c) => renderCourseRow(c, date, now, { nextStartMs })).join("")}</div>`
              : `<div class="week-empty">无课</div>`;
            return `<div class="week-group"><div class="week-day-title">${label} · ${list.length} 节</div>${rows}</div>`;
          })
          .join("");
        bodyHtml = `
          <div class="page-head">
            <div>
              <h2>${isCurrentWeek ? "本周课表" : "该周课表"}（${weekRange}）· 共 ${weekTotal} 节</h2>
              <p class="page-sub">按周一到周日分组；默认面向当前这一周，也可以用“前一周/后一周”查看其他周。</p>
            </div>
          </div>
          ${groupsHtml}`;
      }
    } else {
      const list = coursesOnDate(courses, selectedDate);
      const dayLabel = isTodaySelected
        ? `今天（${weekdayName(selectedDate)}）`
        : `${formatDateShort(viewYMD, now)}（${weekdayName(selectedDate)}）`;
      if (!list.length) {
        bodyHtml = `
          <div class="page-head"><div><h2>${dayLabel} · 0 节</h2></div></div>
          ${emptyStateHtml()}`;
      } else {
        bodyHtml = `
          <div class="page-head"><div><h2>${dayLabel} · ${list.length} 节</h2></div></div>
          <div class="card" style="padding:4px 18px">
            ${list.map((c) => renderCourseRow(c, selectedDate, now, { nextStartMs })).join("")}
          </div>`;
      }
    }

    const shiftLabel = viewMode === "week" ? { prev: "‹ 前一周", next: "后一周 ›" } : { prev: "‹ 前一天", next: "后一天 ›" };

    container.innerHTML = `
      <div class="page-head">
        <div>
          <h1>今日课程</h1>
          <p class="page-sub">查看今天的课与本周课表；手动添加、从 smartcourse 导入，或通过照片识别导入课表。</p>
        </div>
        <div class="page-actions">
          <button class="btn btn-secondary js-shift" type="button" data-delta="-1">${shiftLabel.prev}</button>
          <button class="btn btn-secondary js-go-today" type="button">今天</button>
          <button class="btn btn-secondary js-shift" type="button" data-delta="1">${shiftLabel.next}</button>
          <div class="segmented" role="group" aria-label="视图切换">
            <button class="btn js-mode ${viewMode === "day" ? "active" : ""}" type="button" data-mode="day">今天</button>
            <button class="btn js-mode ${viewMode === "week" ? "active" : ""}" type="button" data-mode="week">本周</button>
          </div>
          <button class="btn btn-secondary js-import-btn" type="button">从 smartcourse 导入</button>
          <button class="btn btn-secondary js-photo-import-btn" type="button">照片识别导入</button>
          <button class="btn btn-primary js-add-course-btn" type="button">＋ 手动添加</button>
        </div>
      </div>
      ${bodyHtml}`;

    // ---- 顶部操作 ----
    container.querySelectorAll(".js-shift").forEach((btn) =>
      btn.addEventListener("click", () => {
        const delta = Number(btn.dataset.delta) * (viewMode === "week" ? 7 : 1);
        const base = parseYMD(viewYMD);
        viewYMD = toYMD(addDays(base, delta));
        ctx.refresh();
      })
    );
    container.querySelector(".js-go-today").addEventListener("click", () => {
      viewYMD = todayYMD;
      viewMode = "day";
      ctx.refresh();
    });
    container.querySelectorAll(".js-mode").forEach((btn) =>
      btn.addEventListener("click", () => {
        viewMode = btn.dataset.mode === "week" ? "week" : "day";
        ctx.refresh();
      })
    );
    container.querySelectorAll(".js-import-btn").forEach((btn) =>
      btn.addEventListener("click", () => openImportModal(ctx))
    );
    container.querySelectorAll(".js-photo-import-btn").forEach((btn) =>
      btn.addEventListener("click", () => openPhotoImportModal(ctx))
    );
    container.querySelectorAll(".js-add-course-btn").forEach((btn) =>
      btn.addEventListener("click", () =>
        openCourseForm(ctx, null, weekdayNumber(parseYMD(viewYMD)))
      )
    );

    // ---- 行操作 ----
    container.querySelectorAll(".js-course-row").forEach((row) => {
      const open = () => {
        const course = courses.find((c) => c.id === row.dataset.id);
        if (course) openCourseForm(ctx, course);
      };
      row.addEventListener("click", open);
      row.addEventListener("keydown", (event) => {
        if (event.target !== row) return;
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          open();
        }
      });
    });
    container.querySelectorAll(".js-course-edit").forEach((btn) =>
      btn.addEventListener("click", (event) => {
        event.stopPropagation();
        const course = courses.find((c) => c.id === btn.dataset.id);
        if (course) openCourseForm(ctx, course);
      })
    );
    container.querySelectorAll(".js-course-delete").forEach((btn) =>
      btn.addEventListener("click", (event) => {
        event.stopPropagation();
        const course = courses.find((c) => c.id === btn.dataset.id);
        if (course) deleteCourse(ctx, course);
      })
    );

    // 每 30 秒重算状态与跨天
    ctx.onTick(() => ctx.refresh());
  },
};
