"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { api, messageOf } from "@/lib/api";

export default function StartPage() {
  const router = useRouter();
  const [isNew, setIsNew] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function enter(path: string, body?: object) {
    setBusy(true);
    setError("");
    try {
      await api(path, "POST", body);
      router.push("/jobs");
    } catch (caught) {
      setError(messageOf(caught));
      setBusy(false);
    }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const body = Object.fromEntries(new FormData(event.currentTarget));
    enter(isNew ? "/auth/sign-up" : "/auth/sign-in", body);
  }

  return (
    <main className="start">
      <section>
        <h1>A photo of a note becomes a repair job</h1>
        <p className="lead">
          Customers send notes, forms and chat screenshots. AI fills in the job and lights a lamp
          beside anything it could not read clearly. You check those, then approve.
        </p>
        <button className="primary big" disabled={busy} onClick={() => enter("/auth/demo")}>
          Try the demo
        </button>
        <p className="hint">No account needed. Your demo is private and is deleted after a day.</p>
        <figure className="start-sample">
          <img src="/samples/handwritten-note.jpg" alt="A handwritten note about a broken oven" />
          <ul>
            <li><i className="lamp ok" />Customer: Mila Fakeman</li>
            <li><i className="lamp ok" />Appliance: Oven, Bakewell 60</li>
            <li><i className="lamp ok" />Problem: Does not heat up</li>
          </ul>
        </figure>
      </section>

      <form className="panel" onSubmit={submit}>
        <h2>{isNew ? "Create an account" : "Sign in"}</h2>
        {isNew && (
          <label>
            Company name
            <input name="company_name" required maxLength={200} autoComplete="organization" />
          </label>
        )}
        <label>
          Email
          <input name="email" type="email" required autoComplete="email" />
        </label>
        <label>
          Password
          <input
            name="password"
            type="password"
            required
            minLength={isNew ? 10 : undefined}
            autoComplete={isNew ? "new-password" : "current-password"}
          />
        </label>
        {isNew && <p className="hint">Use at least 10 characters.</p>}
        {error && <p className="error" role="alert">{error}</p>}
        <button disabled={busy}>{isNew ? "Create account" : "Sign in"}</button>
        <button type="button" className="link" onClick={() => setIsNew(!isNew)}>
          {isNew ? "I already have an account" : "Create an account instead"}
        </button>
      </form>
    </main>
  );
}
