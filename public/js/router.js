/* Hash 路由：六个页面，未知路由回退首页 */
export const ROUTES = ["home", "courses", "weather", "tasks", "days", "settings"];

export function normalizeRoute(hashOrRoute) {
  let value = String(hashOrRoute || "");
  if (value.startsWith("#/")) value = value.slice(2);
  else if (value.startsWith("#")) value = value.slice(1);
  value = value.split("?")[0].replace(/^\/+|\/+$/g, "");
  return ROUTES.includes(value) ? value : "home";
}

export function getRoute() {
  return normalizeRoute(window.location.hash);
}

export function navigate(route) {
  const next = normalizeRoute(route);
  const target = `#/${next}`;
  if (window.location.hash === target) {
    window.dispatchEvent(new HashChangeEvent("hashchange"));
  } else {
    window.location.hash = target;
  }
}

export function onRouteChange(handler) {
  const listener = () => handler(getRoute());
  window.addEventListener("hashchange", listener);
  return () => window.removeEventListener("hashchange", listener);
}
