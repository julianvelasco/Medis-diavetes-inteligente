import { redirect } from "next/navigation";
import { cookies } from "next/headers";

export default async function Home() {
  const cookieStore = await cookies();
  const hasToken = cookieStore.get("access_token");
  if (hasToken) {
    redirect("/dashboard");
  }
  redirect("/auth/login");
}