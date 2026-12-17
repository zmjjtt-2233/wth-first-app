/* 日期、倒计时与课程时间相关工具（全部按本机本地时间计算） */
export const WEEKDAYS = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"];
const DAY_MS = 86400000;

export function pad2(n) {
  return String(n).padStart(2, "0");
}

export function weekdayNumber(date) {
  // 1 = 周一 ... 7 = 周日
  const d = date.getDay();
  return d === 0 ? 7 : d;
}

export function weekdayName(date) {
  return WEEKDAYS[weekdayNumber(date) - 1];
}

export function weekdayLabel(n) {
  return WEEKDAYS[Math.max(1, Math.min(7, Number(n))) - 1] || "";
}

export function startOfDay(date = new Date()) {
  return new Date(date.getFullYear(), date.getMonth(), date.getDate(), 0, 0, 0, 0);
}

export function toYMD(date = new Date()) {
  return `${date.getFullYear()}-${pad2(date.getMonth() + 1)}-${pad2(date.getDate())}`;
}

export function todayYMD(now = new Date()) {
  return toYMD(now);
}

export function parseYMD(ymd) {
  const [y, m, d] = String(ymd).split("-").map(Number);
  return new Date(y, (m || 1) - 1, d || 1, 0, 0, 0, 0);
}

export function parseLocalDateTime(value) {
  // "YYYY-MM-DDTHH:mm" (also tolerates seconds)
  const m = String(value || "").match(/^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})/);
  if (!m) return new Date(NaN);
  return new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]), Number(m[4]), Number(m[5]), 0, 0);
}

export function isLeapYear(year) {
  return (year % 4 === 0 && year % 100 !== 0) || year % 400 === 0;
}

export function formatMonthDay(ymd) {
  const date = parseYMD(ymd);
  return `${date.getMonth() + 1}月${date.getDate()}日`;
}

export function formatDateShort(ymd, todayDate = new Date()) {
  const date = parseYMD(ymd);
  if (date.getFullYear() !== todayDate.getFullYear()) {
    return `${date.getFullYear()}年${date.getMonth() + 1}月${date.getDate()}日`;
  }
  return formatMonthDay(ymd);
}

export function formatTopbarDate(now = new Date()) {
  return `${now.getFullYear()}年${now.getMonth() + 1}月${now.getDate()}日 · ${weekdayName(now)}`;
}

export function formatClock(now = new Date()) {
  return `${pad2(now.getHours())}:${pad2(now.getMinutes())}:${pad2(now.getSeconds())}`;
}

export function formatTimeHM(value) {
  const date = typeof value === "string" ? parseLocalDateTime(value) : value;
  return `${pad2(date.getHours())}:${pad2(date.getMinutes())}`;
}

export function formatDateTime(value) {
  const date = typeof value === "string" ? parseLocalDateTime(value) : value;
  return `${date.getFullYear()}-${pad2(date.getMonth() + 1)}-${pad2(date.getDate())} ${pad2(date.getHours())}:${pad2(date.getMinutes())}`;
}

export function daysBetweenYMD(fromYmd, toYmd) {
  const a = parseYMD(fromYmd);
  const b = parseYMD(toYmd);
  const ua = Date.UTC(a.getFullYear(), a.getMonth(), a.getDate());
  const ub = Date.UTC(b.getFullYear(), b.getMonth(), b.getDate());
  return Math.round((ub - ua) / DAY_MS);
}

export function daysUntil(ymd, todayDate = new Date()) {
  const today = startOfDay(todayDate);
  // 用 UTC 日期差避免夏令时干扰
  const a = Date.UTC(today.getFullYear(), today.getMonth(), today.getDate());
  const bDate = parseYMD(ymd);
  const b = Date.UTC(bDate.getFullYear(), bDate.getMonth(), bDate.getDate());
  return Math.round((b - a) / DAY_MS);
}

function occurrenceDate(year, monthIndex, day) {
  // 每年重复遇到 2 月 29 日：非闰年按 2 月 28 日处理
  if (monthIndex === 1 && day === 29 && !isLeapYear(year)) {
    return new Date(year, 1, 28, 0, 0, 0, 0);
  }
  return new Date(year, monthIndex, day, 0, 0, 0, 0);
}

export function isDateToday(ymd, now = new Date()) {
  return ymd === toYMD(now);
}

/* 任务倒计时文本 */
export function formatCountdown(dueAt, nowMs = Date.now()) {
  const dueDate = parseLocalDateTime(dueAt);
  const diff = dueDate.getTime() - nowMs;
  const overdue = diff < 0;
  const abs = Math.abs(diff);
  const totalMinutes = Math.floor(abs / 60000);
  const days = Math.floor(totalMinutes / 1440);
  const hours = Math.floor((totalMinutes % 1440) / 60);
  const mins = totalMinutes % 60;
  let amount;
  if (days > 0) {
    amount = `${days} 天${hours > 0 ? ` ${hours} 小时` : ""}`;
  } else if (hours > 0) {
    amount = `${hours} 小时${mins > 0 ? ` ${mins} 分` : ""}`;
  } else {
    amount = `${Math.max(mins, 0)} 分钟`;
  }
  let text;
  if (overdue) {
    text = abs < 60000 ? "刚刚到期" : `已逾期 ${amount}`;
  } else if (diff < 60000) {
    text = "即将到期";
  } else {
    text = `还剩 ${amount}`;
  }
  return { text, overdue, diff, dueMs: dueDate.getTime() };
}

export function formatDueFriendly(dueAt, now = new Date()) {
  const due = parseLocalDateTime(dueAt);
  const time = formatTimeHM(due);
  const diffDays = daysBetweenYMD(toYMD(now), toYMD(due));
  if (diffDays === 0) return `今天 ${time}`;
  if (diffDays === 1) return `明天 ${time}`;
  if (diffDays === -1) return `昨天 ${time}`;
  if (diffDays > 1 && diffDays <= 6) return `${weekdayName(due)} ${time}`;
  if (diffDays < 0) return `已过期 · ${formatDateShort(toYMD(due), now)} ${time}`;
  return `${formatDateShort(toYMD(due), now)} ${time}`;
}

export function taskGroupOf(task, now = new Date()) {
  // 返回 overdue / today / future
  const due = parseLocalDateTime(task.dueAt);
  if (due.getTime() < now.getTime()) return "overdue";
  if (toYMD(due) === toYMD(now)) return "today";
  return "future";
}

export function isWithin24h(dueAt, now = new Date()) {
  const due = parseLocalDateTime(dueAt).getTime();
  const diff = due - now.getTime();
  return diff > 0 && diff <= DAY_MS;
}

/* 农历（浏览器 Intl 中国农历）：用于只有月/日的农历生日并自动计算下一次公历日期 */
export const LUNAR_MONTHS = ["正月", "二月", "三月", "四月", "五月", "六月", "七月", "八月", "九月", "十月", "十一月", "十二月"];
const LUNAR_MONTH_NUMBERS = {
  "正月": 1, "一月": 1, "1月": 1,
  "二月": 2, "2月": 2, "三月": 3, "3月": 3, "四月": 4, "4月": 4,
  "五月": 5, "5月": 5, "六月": 6, "6月": 6, "七月": 7, "7月": 7,
  "八月": 8, "8月": 8, "九月": 9, "9月": 9, "十月": 10, "10月": 10,
  "十一月": 11, "冬月": 11, "11月": 11, "十二月": 12, "腊月": 12, "12月": 12,
};
const LUNAR_DAY_NAMES = [
  "", "初一", "初二", "初三", "初四", "初五", "初六", "初七", "初八", "初九", "初十",
  "十一", "十二", "十三", "十四", "十五", "十六", "十七", "十八", "十九", "二十",
  "廿一", "廿二", "廿三", "廿四", "廿五", "廿六", "廿七", "廿八", "廿九", "三十",
];
const lunarPartsCache = new Map();
let lunarFormatter = null;
let lunarFormatterTried = false;

function getLunarFormatter() {
  if (lunarFormatterTried) return lunarFormatter;
  lunarFormatterTried = true;
  try {
    lunarFormatter = new Intl.DateTimeFormat("zh-CN-u-ca-chinese", {
      month: "numeric",
      day: "numeric",
    });
  } catch {
    lunarFormatter = null;
  }
  return lunarFormatter;
}

export function isLunarSupported() {
  return !!getLunarFormatter();
}

export function lunarDayLabel(n) {
  return LUNAR_DAY_NAMES[Number(n)] || String(n);
}

/* 记录中的农历字段 → “农历十一月廿三” */
export function formatLunarDate(day) {
  if (!day || day.calendar !== "lunar") return "";
  const month = Number(day.lunarMonth);
  const dayOfMonth = Number(day.lunarDay);
  if (!Number.isInteger(month) || month < 1 || month > 12) return "";
  if (!Number.isInteger(dayOfMonth) || dayOfMonth < 1 || dayOfMonth > 30) return "";
  return `农历${day.lunarLeapMonth ? "闰" : ""}${LUNAR_MONTHS[month - 1]}${lunarDayLabel(dayOfMonth)}`;
}

/* 返回某公历日期的农历月、日与是否闰月；无法转换时返回 null */
export function lunarParts(date) {
  const formatter = getLunarFormatter();
  if (!formatter) return null;
  const key = toYMD(date);
  if (lunarPartsCache.has(key)) return lunarPartsCache.get(key);
  let monthPart = "";
  let dayPart = "";
  try {
    for (const part of formatter.formatToParts(date)) {
      if (part.type === "month") monthPart = part.value;
      else if (part.type === "day") dayPart = part.value;
    }
  } catch {
    lunarPartsCache.set(key, null);
    return null;
  }
  const rawMonth = String(monthPart).replace(/\s/g, "");
  const leap = rawMonth.startsWith("闰");
  const monthName = rawMonth.replace(/^闰/, "");
  const month = LUNAR_MONTH_NUMBERS[monthName] || Number(monthName.replace(/[^\d]/g, "")) || 0;
  const dayOfMonth = Number(String(dayPart).replace(/[^\d]/g, ""));
  const result = month >= 1 && month <= 12 && dayOfMonth >= 1 && dayOfMonth <= 30
    ? { month, day: dayOfMonth, leap }
    : null;
  lunarPartsCache.set(key, result);
  return result;
}

/*
 * 计算农历生日的下一次公历日期。
 * 规则：优先匹配闰月；若未来约 400 天内没有该闰月，则按同月同日（非闰月）处理；
 * 农历某月只有 29 天而记录为三十时，按当月最后一天（廿九）处理。
 */
export function nextLunarOccurrence(day, now = new Date()) {
  if (!getLunarFormatter()) return null;
  const month = Number(day.lunarMonth);
  const dayOfMonth = Number(day.lunarDay);
  if (!Number.isInteger(month) || month < 1 || month > 12) return null;
  if (!Number.isInteger(dayOfMonth) || dayOfMonth < 1 || dayOfMonth > 30) return null;
  const today = startOfDay(now);
  const leapPasses = day.lunarLeapMonth ? [true, false] : [false];
  const dayCandidates = dayOfMonth === 30 ? [30, 29] : [dayOfMonth];
  for (const leap of leapPasses) {
    for (const targetDay of dayCandidates) {
      for (let i = 0; i <= 400; i += 1) {
        const candidate = addDays(today, i);
        const parts = lunarParts(candidate);
        if (parts && parts.month === month && parts.day === targetDay && parts.leap === leap) {
          return {
            date: candidate,
            ymd: toYMD(candidate),
            daysLeft: i,
            isToday: i === 0,
            isPast: false,
            occurrenceYear: candidate.getFullYear(),
            anniversaryNumber: null,
            repeatYearly: true,
            lunar: true,
          };
        }
      }
    }
  }
  return null;
}

/* 重要日子：计算下一次发生日期 */
export function nextOccurrence(day, now = new Date()) {
  if (day.calendar === "lunar") {
    const lunar = nextLunarOccurrence(day, now);
    if (lunar) return lunar;
  }
  const today = startOfDay(now);
  const orig = parseYMD(day.date);
  if (!day.repeatYearly) {
    const daysLeft = daysUntil(day.date, now);
    return {
      date: orig,
      ymd: day.date,
      daysLeft,
      isToday: daysLeft === 0,
      isPast: daysLeft < 0,
      occurrenceYear: orig.getFullYear(),
      anniversaryNumber: null,
      repeatYearly: false,
    };
  }
  const origYear = orig.getFullYear();
  const monthIndex = orig.getMonth();
  const dayOfMonth = orig.getDate();
  let year = Math.max(today.getFullYear(), origYear);
  let candidate = occurrenceDate(year, monthIndex, dayOfMonth);
  if (candidate.getTime() < today.getTime()) {
    year += 1;
    candidate = occurrenceDate(year, monthIndex, dayOfMonth);
  }
  const daysLeft = Math.round(
    (Date.UTC(candidate.getFullYear(), candidate.getMonth(), candidate.getDate()) -
      Date.UTC(today.getFullYear(), today.getMonth(), today.getDate())) /
      DAY_MS
  );
  // 与计划一致：周年数 = 下一次发生年份 - 起始年份；0 表示还没到第一个周年，界面不显示“第 N 周年”。
  const anniversaryNumber = year - origYear;
  return {
    date: candidate,
    ymd: toYMD(candidate),
    daysLeft,
    isToday: daysLeft === 0,
    isPast: false,
    occurrenceYear: year,
    anniversaryNumber,
    repeatYearly: true,
  };
}

/* 课程：某天的课程（按开始时间排序） */
export function coursesOnDate(courses, date) {
  const wd = weekdayNumber(date);
  return courses
    .filter((c) => Number(c.weekday) === wd)
    .slice()
    .sort((a, b) => String(a.start).localeCompare(String(b.start)));
}

export function courseDateTimes(course, date) {
  const [sh, sm] = String(course.start).split(":").map(Number);
  const [eh, em] = String(course.end).split(":").map(Number);
  const start = new Date(date.getFullYear(), date.getMonth(), date.getDate(), sh || 0, sm || 0, 0, 0);
  const end = new Date(date.getFullYear(), date.getMonth(), date.getDate(), eh || 0, em || 0, 0, 0);
  return { start, end };
}

/* 课程状态：待上课（upcoming）/ 进行中（ongoing）/ 已结束（ended） */
export function courseStatus(course, date, now = new Date()) {
  const { start, end } = courseDateTimes(course, date);
  if (now.getTime() < start.getTime()) {
    return { state: "upcoming", start, end, remainingMinutes: null };
  }
  if (now.getTime() < end.getTime()) {
    const remainingMinutes = Math.max(1, Math.ceil((end.getTime() - now.getTime()) / 60000));
    return { state: "ongoing", start, end, remainingMinutes };
  }
  return { state: "ended", start, end, remainingMinutes: null };
}

export function mondayOfWeek(now = new Date()) {
  const today = startOfDay(now);
  const wd = weekdayNumber(today);
  return new Date(today.getFullYear(), today.getMonth(), today.getDate() - (wd - 1), 0, 0, 0, 0);
}

export function addDays(date, days) {
  return new Date(date.getFullYear(), date.getMonth(), date.getDate() + days, 0, 0, 0, 0);
}

/* 本周尚未开始的课，按开始时间升序 */
export function upcomingCoursesThisWeek(courses, now = new Date()) {
  const monday = mondayOfWeek(now);
  const list = [];
  for (const course of courses) {
    const date = addDays(monday, Number(course.weekday) - 1);
    const { start, end } = courseDateTimes(course, date);
    if (start.getTime() > now.getTime()) {
      list.push({ course, start, end, date });
    }
  }
  list.sort((a, b) => a.start.getTime() - b.start.getTime());
  return list;
}

export function formatRemainingDays(n) {
  if (n > 0) return `还有 ${n} 天`;
  if (n === 0) return "就是今天";
  return `已过 ${Math.abs(n)} 天`;
}
