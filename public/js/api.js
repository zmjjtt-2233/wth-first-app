/* 本地后端 API 封装：统一错误结构与 JSON 解析 */
export class ApiError extends Error {
  constructor(message, { field = null, status = 0, code = "ERROR" } = {}) {
    super(message);
    this.name = "ApiError";
    this.field = field;
    this.status = status;
    this.code = code;
  }
}

async function request(method, path, body, options = {}) {
  const opts = { method, headers: {} };
  if (body !== undefined) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body);
  }
  if (options.signal) opts.signal = options.signal;
  let resp;
  try {
    resp = await fetch(path, opts);
  } catch (err) {
    throw new ApiError("无法连接本地服务，请确认应用仍在运行。", { code: "NETWORK" });
  }
  let payload = null;
  try {
    payload = await resp.json();
  } catch (err) {
    payload = null;
  }
  if (!resp.ok || !payload || payload.ok === false) {
    const err = (payload && payload.error) || {};
    throw new ApiError(err.message || `请求失败（HTTP ${resp.status}）`, {
      field: err.field || null,
      status: resp.status,
      code: err.code || `HTTP_${resp.status}`,
    });
  }
  return payload.data;
}

export const api = {
  request,
  get(path) {
    return request("GET", path);
  },
  post(path, body) {
    return request("POST", path, body ?? {});
  },
  put(path, body) {
    return request("PUT", path, body ?? {});
  },
  del(path) {
    return request("DELETE", path);
  },
  getState() {
    return request("GET", "/api/state");
  },
  updateSettings(payload) {
    return request("PUT", "/api/settings", payload);
  },
};
