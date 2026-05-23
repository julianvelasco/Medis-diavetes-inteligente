import Cookies from "js-cookie";

export function getToken(): string | undefined {
  return Cookies.get("access_token");
}

export function getRefreshToken(): string | undefined {
  return Cookies.get("refresh_token");
}

export function setTokens(access_token: string, refresh_token: string) {
  Cookies.set("access_token", access_token, { expires: 1 / 24 });
  Cookies.set("refresh_token", refresh_token, { expires: 7 });
}

export function clearTokens() {
  Cookies.remove("access_token");
  Cookies.remove("refresh_token");
}