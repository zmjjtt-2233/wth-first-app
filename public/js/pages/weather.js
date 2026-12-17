/* 天气与出行：Open-Meteo 数据、缓存展示、手动/自动刷新与失败回退 */
import { esc } from "../ui/form.js";
import { toast } from "../ui/toast.js";
import { pad2 } from "../date-utils.js";

let busy = false;
let lastError = null;
let lastAttemptAt = 0;

function formatUpdated(iso) {
  if (!iso) return "—";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "—";
  const now = new Date();
  const hm = `${pad2(date.getHours())}:${pad2(date.getMinutes())}`;
  const sameDay =
    date.getFullYear() === now.getFullYear() &&
    date.getMonth() === now.getMonth() &&
    date.getDate() === now.getDate();
  if (sameDay) return hm;
  return `${date.getMonth() + 1}月${date.getDate()}日 ${hm}`;
}

function formatMonthDay(ymd) {
  const parts = String(ymd || "").split("-");
  if (parts.length < 3) return String(ymd || "");
  return `${Number(parts[1])}月${Number(parts[2])}日`;
}

async function doRefresh(ctx, { auto = false } = {}) {
  if (busy) return;
  const city = String(((ctx.state.settings || {}).city) || "").trim();
  if (!city) {
    if (!auto) toast("请先在“数据与设置”中填写城市", "info", 2600);
    return;
  }
  busy = true;
  lastAttemptAt = Date.now();
  if (ctx.route === "weather") ctx.refresh();
  try {
    await ctx.api.post("/api/weather/refresh", {});
    busy = false;
    lastError = null;
    lastAttemptAt = Date.now();
    if (!auto) toast("天气已更新", "success", 2000);
    if (ctx.route === "weather") await ctx.reload();
  } catch (err) {
    busy = false;
    lastError = (err && err.message) || "刷新失败";
    lastAttemptAt = Date.now();
    if (ctx.route === "weather") ctx.refresh();
  }
}

function autoRefreshTick(ctx) {
  const settings = ctx.state.settings || {};
  const minutes = Number(settings.weatherRefreshMinutes || 0);
  if (!(minutes > 0)) return;
  const city = String(settings.city || "").trim();
  if (!city || busy) return;
  if (Date.now() - lastAttemptAt < 30000) return;
  const cache = ctx.state.weatherCache;
  const fetchedMs = cache && cache.fetchedAt ? Date.parse(cache.fetchedAt) : NaN;
  const fresh = Number.isFinite(fetchedMs) && Date.now() - fetchedMs < minutes * 60 * 1000;
  if (!cache || !fresh) doRefresh(ctx, { auto: true });
}

function renderWeatherCard(cache) {
  const current = (cache && cache.current) || {};
  const advice = Array.isArray(cache && cache.advice) ? cache.advice : [];
  const daily = Array.isArray(cache && cache.daily) ? cache.daily.slice(0, 3) : [];
  const dayNames = ["今天", "明天", "后天"];
  return `
    <div class="weather-top">
      <div class="card">
        <div class="card-head">
          <h2>当前天气</h2>
          <span class="badge">${esc(current.condition || "未知")}</span>
        </div>
        <div class="weather-now">
          <div class="weather-temp">${Number.isFinite(Number(current.temperature)) ? `${Math.round(Number(current.temperature))}°` : "—"}</div>
          <div>
            <div class="weather-cond">${esc(current.condition || "未知")} · 体感 ${Number.isFinite(Number(current.apparentTemperature)) ? `${Math.round(Number(current.apparentTemperature))}°` : "—"}</div>
            <div class="weather-detail">湿度 ${Number.isFinite(Number(current.humidity)) ? `${Math.round(Number(current.humidity))}%` : "—"} · 风 ${esc(String(current.windSpeed ?? "—"))} km/h（${esc(current.windLevel || "—")}）· 降水概率 ${Math.round(Number(current.precipitationProbability || 0))}%</div>
          </div>
        </div>
      </div>
      <div class="card">
        <div class="card-head">
          <h2>出行建议</h2>
          <span class="badge badge-outline">自动生成</span>
        </div>
        <ul class="advice-list" style="margin:0;padding-left:18px;line-height:2;font-size:14px">
          ${advice.length ? advice.map((item) => `<li>${esc(item)}</li>`).join("") : "<li>暂无建议</li>"}
        </ul>
      </div>
    </div>
    <div class="card" style="margin-top:14px">
      <div class="card-head">
        <h2>未来 3 天</h2>
        <span class="page-sub">今天 / 明天 / 后天</span>
      </div>
      <table class="forecast-table">
        <thead>
          <tr><th>日期</th><th>天气</th><th>最高 / 最低</th><th>降水概率</th></tr>
        </thead>
        <tbody>
          ${daily
            .map(
              (day, index) => `
            <tr>
              <td>${dayNames[index] || ""}（${esc(formatMonthDay(day.date))}）</td>
              <td>${esc(day.condition || "未知")}</td>
              <td>${Math.round(Number(day.max))}° / ${Math.round(Number(day.min))}°</td>
              <td>${Math.round(Number(day.precipitationProbability || 0))}%</td>
            </tr>`
            )
            .join("")}
        </tbody>
      </table>
    </div>`;
}

export default {
  render(container, ctx) {
    const settings = ctx.state.settings || {};
    const city = String(settings.city || "").trim();
    const cache = ctx.state.weatherCache || null;
    const minutes = Number(settings.weatherRefreshMinutes || 0);
    const autoText = minutes > 0 ? `每 ${minutes} 分钟自动刷新` : "自动刷新已关闭";
    const refreshedAt = cache ? formatUpdated(cache.fetchedAt) : "—";

    let bodyHtml = "";
    if (!city) {
      bodyHtml = `
        <div class="card">
          <div class="empty-state">
            <div class="empty-title">还没有设置城市</div>
            <div>天气需要城市才能查询。请先到“数据与设置”中填写城市，再回到这里刷新。</div>
            <div class="empty-actions">
              <button class="btn btn-primary js-go-settings" type="button">去数据与设置填写城市</button>
            </div>
          </div>
        </div>`;
    } else if (!cache) {
      bodyHtml = `
        ${lastError ? `<div class="error-box" style="margin-bottom:14px">上次刷新失败：${esc(lastError)}</div>` : ""}
        <div class="card">
          <div class="empty-state">
            <div class="empty-title">${esc(city)}：暂无天气数据</div>
            <div>${lastError ? "刷新失败，请稍后重试。" : `点击“刷新”获取 ${esc(city)} 的当前天气、出行建议与未来 3 天预报。`}</div>
            <div class="empty-actions">
              <button class="btn btn-primary js-refresh-inline" type="button" ${busy ? "disabled" : ""}>${busy ? "刷新中…" : "刷新天气"}</button>
              <button class="btn btn-secondary js-go-settings" type="button">修改城市</button>
            </div>
          </div>
        </div>`;
    } else {
      bodyHtml = `
        ${lastError ? `
          <div class="error-box" style="margin-bottom:14px">
            <div><strong>天气刷新失败，当前显示上次缓存，可能不是最新。</strong></div>
            <div style="margin-top:4px">${esc(lastError)}</div>
            <div style="margin-top:8px"><button class="btn btn-secondary btn-sm js-retry" type="button" ${busy ? "disabled" : ""}>${busy ? "重试中…" : "重试"}</button></div>
          </div>` : ""}
        ${renderWeatherCard(cache)}`;
    }

    container.innerHTML = `
      <div class="page-head">
        <div>
          <h1>天气与出行</h1>
          <p class="page-sub">${autoText}；城市与刷新间隔可在“数据与设置”中修改。</p>
        </div>
        <div class="page-actions">
          <span class="badge badge-outline">城市：${city ? esc(cache && cache.location && cache.location.name ? cache.location.name : city) : "未设置"}</span>
          <span class="page-sub">更新 ${esc(refreshedAt)}</span>
          <button class="btn btn-primary js-refresh" type="button" ${busy || !city ? "disabled" : ""}>${busy ? "刷新中…" : "刷新"}</button>
        </div>
      </div>
      ${bodyHtml}`;

    container.querySelectorAll(".js-go-settings").forEach((btn) =>
      btn.addEventListener("click", () => ctx.navigate("settings"))
    );
    const refresh = () => doRefresh(ctx);
    container.querySelectorAll(".js-refresh, .js-refresh-inline, .js-retry").forEach((btn) =>
      btn.addEventListener("click", refresh)
    );

    // 打开页面且已有城市但没有缓存时，自动发起一次刷新。
    if (city && !cache && !busy) {
      setTimeout(() => {
        if (ctx.route === "weather" && !ctx.state.weatherCache && !busy) doRefresh(ctx, { auto: true });
      }, 60);
    }

    ctx.onTick(() => autoRefreshTick(ctx));
  },
};
