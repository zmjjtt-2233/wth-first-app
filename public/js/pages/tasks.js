import {
  clearErrors,
  confirmDialog,
  esc,
  fieldValue,
  checkboxValue,
  setBusy,
  setFieldError,
} from "../ui/form.js";
import { openModal } from "../ui/modal.js";
import { toast } from "../ui/toast.js";
import {
  formatCountdown,
  formatDueFriendly,
  isWithin24h,
  pad2,
  taskGroupOf,
} from "../date-utils.js";

let showCompleted = false;

function defaultDue() {
  const d = new Date(Date.now() + 86400000);
  return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}T23:59`;
}

function priorityLabel(priority) {
  return priority === "urgent" ? "紧急" : "普通";
}

function activeTaskBadge(task, now = new Date()) {
  const cd = formatCountdown(task.dueAt, now.getTime());
  return {
    text: cd.text,
    overdue: cd.overdue,
    within24: isWithin24h(task.dueAt, now),
  };
}

function openTaskForm(ctx, task = null) {
  const isEdit = !!task;
  const form = document.createElement("form");
  form.className = "form";
  form.innerHTML = `
    <div class="form-grid">
      <div class="field full">
        <label for="task-title">任务名 *</label>
        <input id="task-title" name="title" type="text" maxlength="100" value="${esc(task ? task.title : "")}" placeholder="例如：概率论作业">
        <div class="field-error" data-error-for="title"></div>
      </div>
      <div class="field full">
        <label for="task-due">截止日期与时间 *</label>
        <input id="task-due" name="dueAt" type="datetime-local" value="${esc(task ? task.dueAt : defaultDue())}">
        <div class="field-error" data-error-for="dueAt"></div>
      </div>
      <div class="field full">
        <label>优先级</label>
        <div class="radio-row">
          <label class="check-row"><input type="radio" name="priority" value="normal" ${task && task.priority === "urgent" ? "" : "checked"}> 普通</label>
          <label class="check-row"><input type="radio" name="priority" value="urgent" ${task && task.priority === "urgent" ? "checked" : ""}> 紧急</label>
        </div>
        <div class="field-error" data-error-for="priority"></div>
      </div>
      <div class="field full">
        <label for="task-note">备注</label>
        <textarea id="task-note" name="note" maxlength="500" placeholder="可选">${esc(task ? task.note : "")}</textarea>
        <div class="field-error" data-error-for="note"></div>
      </div>
    </div>
    <div class="form-actions">
      <button type="button" class="btn btn-secondary" data-action="cancel">取消</button>
      <button type="submit" class="btn btn-primary" data-action="save">${isEdit ? "保存修改" : "创建任务"}</button>
    </div>`;

  const modal = openModal({
    title: isEdit ? "编辑任务" : "新建任务",
    body: form,
    size: "md",
  });

  form.querySelector('[data-action="cancel"]').addEventListener("click", () => modal.close());
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    clearErrors(form);
    const title = fieldValue(form, "title").trim();
    const dueAt = fieldValue(form, "dueAt");
    const priorityEl = form.querySelector('input[name="priority"]:checked');
    const priority = priorityEl ? priorityEl.value : "normal";
    const note = fieldValue(form, "note").trim();

    if (!title) {
      setFieldError(form, "title", "请填写任务名");
      return;
    }
    if (!dueAt) {
      setFieldError(form, "dueAt", "请选择截止日期与时间");
      return;
    }
    const payload = { title, dueAt, priority, note };
    const saveBtn = form.querySelector('[data-action="save"]');
    setBusy(saveBtn, true, "保存中…");
    try {
      if (isEdit) {
        await ctx.api.put(`/api/tasks/${task.id}`, payload);
        toast("任务已更新", "success");
      } else {
        await ctx.api.post("/api/tasks", payload);
        toast("任务已创建", "success");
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

async function toggleTask(ctx, task) {
  try {
    await ctx.api.post(`/api/tasks/${task.id}/complete`, { done: !task.done });
    await ctx.reload();
  } catch (err) {
    toast(err.message || "操作失败", "error");
  }
}

async function deleteTask(ctx, task) {
  const ok = await confirmDialog({
    title: "删除任务",
    message: `确定删除“${task.title}”吗？删除后无法恢复。`,
    confirmText: "删除",
    danger: true,
  });
  if (!ok) return;
  try {
    await ctx.api.del(`/api/tasks/${task.id}`);
    toast("任务已删除", "success");
    await ctx.reload();
  } catch (err) {
    toast(err.message || "删除失败", "error");
  }
}

function renderTaskItem(task, now, { completed = false } = {}) {
  const badge = activeTaskBadge(task, now);
  const badgeClass = task.done
    ? "badge"
    : badge.overdue
    ? "badge badge-danger"
    : badge.within24
    ? "badge badge-warning"
    : "badge";
  const metaParts = [`截止 ${formatDueFriendly(task.dueAt, now)}`];
  if (task.note) metaParts.push(`备注：${esc(task.note)}`);
  const badges = [];
  if (!task.done) {
    badges.push(`<span class="${badgeClass} js-task-countdown">${esc(badge.text)}</span>`);
    if (badge.within24 && !badge.overdue) badges.push(`<span class="badge badge-warning">24 小时内</span>`);
  }
  if (task.priority === "urgent") badges.push(`<span class="badge badge-danger">紧急</span>`);

  return `
    <div class="task-item ${task.done ? "done" : ""}${badge.overdue && !task.done ? " row-danger" : ""}">
      <input class="task-check js-task-toggle" type="checkbox" data-id="${esc(task.id)}" ${task.done ? "checked" : ""} aria-label="标记完成：${esc(task.title)}">
      <div class="row-main">
        <div class="task-title">${esc(task.title)}</div>
        <div class="task-meta">${metaParts.join(" · ")}</div>
      </div>
      <div class="row-actions">
        ${badges.join("")}
        <button class="btn btn-ghost btn-sm js-task-edit" type="button" data-id="${esc(task.id)}">编辑</button>
        <button class="btn btn-ghost btn-sm js-task-delete" type="button" data-id="${esc(task.id)}">删除</button>
      </div>
    </div>`;
}

function renderGroup(title, tasks, now) {
  if (!tasks.length) return "";
  return `
    <section class="task-group">
      <div class="task-group-head"><span>${title}</span><span class="badge">${tasks.length}</span></div>
      ${tasks.map((t) => renderTaskItem(t, now)).join("")}
    </section>`;
}

export default {
  render(container, ctx) {
    const tasks = ctx.state.tasks || [];
    const now = new Date();
    const active = tasks.filter((t) => !t.done);
    const completed = tasks
      .filter((t) => t.done)
      .slice()
      .sort((a, b) => String(b.completedAt || b.updatedAt || "").localeCompare(String(a.completedAt || a.updatedAt || "")));
    const overdue = active
      .filter((t) => taskGroupOf(t, now) === "overdue")
      .sort((a, b) => a.dueAt.localeCompare(b.dueAt));
    const today = active
      .filter((t) => taskGroupOf(t, now) === "today")
      .sort((a, b) => a.dueAt.localeCompare(b.dueAt));
    const future = active
      .filter((t) => taskGroupOf(t, now) === "future")
      .sort((a, b) => a.dueAt.localeCompare(b.dueAt));

    const hasActive = overdue.length + today.length + future.length > 0;
    container.innerHTML = `
      <div class="page-head">
        <div>
          <h1>任务倒计时</h1>
          <p class="page-sub">只做打开应用后可见的提醒：逾期标红并置顶，24 小时内到期高亮；不做系统弹窗和手机推送。</p>
        </div>
        <div class="page-actions">
          <button class="btn btn-primary" id="new-task-btn" type="button">＋ 新建任务</button>
        </div>
      </div>
      ${tasks.length === 0 ? `
        <div class="empty-state">
          <div class="empty-title">还没有任务</div>
          <div>把作业、考试、截止日期记在这里，倒计时会自动更新。</div>
          <div class="empty-actions"><button class="btn btn-primary" id="empty-new-task-btn" type="button">＋ 新建任务</button></div>
        </div>` : `
        ${renderGroup("已逾期", overdue, now)}
        ${renderGroup("今天", today, now)}
        ${renderGroup("未来", future, now)}
        ${!hasActive ? `<div class="empty-state"><div class="empty-title">没有未完成任务</div><div>所有任务都已完成。</div></div>` : ""}
        ${completed.length ? `
          <details class="completed-wrap" id="completed-wrap" ${showCompleted ? "open" : ""}>
            <summary>已完成（${completed.length}）</summary>
            <div style="margin-top:8px">
              ${completed.map((t) => renderTaskItem(t, now, { completed: true })).join("")}
            </div>
          </details>` : ""}
      `}`;

    const bind = () => {
      container.querySelectorAll("#new-task-btn, #empty-new-task-btn").forEach((btn) =>
        btn.addEventListener("click", () => openTaskForm(ctx))
      );
      container.querySelectorAll(".js-task-toggle").forEach((el) =>
        el.addEventListener("change", () => {
          const task = tasks.find((t) => t.id === el.dataset.id);
          if (task) toggleTask(ctx, task);
        })
      );
      container.querySelectorAll(".js-task-edit").forEach((el) =>
        el.addEventListener("click", () => {
          const task = tasks.find((t) => t.id === el.dataset.id);
          if (task) openTaskForm(ctx, task);
        })
      );
      container.querySelectorAll(".js-task-delete").forEach((el) =>
        el.addEventListener("click", () => {
          const task = tasks.find((t) => t.id === el.dataset.id);
          if (task) deleteTask(ctx, task);
        })
      );
      const completedWrap = container.querySelector("#completed-wrap");
      if (completedWrap) {
        completedWrap.addEventListener("toggle", () => {
          showCompleted = completedWrap.open;
        });
      }
    };
    bind();

    // 每 30 秒重绘一次以更新倒计时与分组；弹窗打开时主循环会跳过 tick。
    ctx.onTick(() => ctx.refresh());
  },
};
