"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, type User } from "@/lib/api";

export function Header() {
  const router = useRouter();
  const [user, setUser] = useState<User>();

  useEffect(() => {
    api<User>("/auth/me").then(setUser, () => router.replace("/"));
  }, [router]);

  async function signOut() {
    await api("/auth/sign-out", "POST").catch(() => {});
    router.push("/");
  }

  return (
    <header className="top">
      <Link href="/jobs">{user?.company_name ?? "Job desk"}</Link>
      {user?.is_demo && <span>Demo with invented customers. Deleted after a day.</span>}
      <button className="link" onClick={signOut}>
        {user?.is_demo ? "Leave demo" : "Sign out"}
      </button>
    </header>
  );
}
