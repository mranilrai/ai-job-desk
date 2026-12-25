"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Header } from "@/components/Header";
import { OriginalFile } from "@/components/OriginalFile";
import { api, FIELDS, messageOf, STATUS_LABEL, type FieldName, type Job } from "@/lib/api";

type Edits = Partial<Record<FieldName, string>>;

export default function ReviewPage() {
  const { id } = useParams<{ id: string }>();
  const [job, setJob] = useState<Job>();
  const [edits, setEdits] = useState<Edits>({}); // typed, but not saved yet
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    api<Job>(`/jobs/${id}`).then(setJob, (caught) => setError(messageOf(caught)));
  }, [id]);

  if (!job) {
    return (
      <>
        <Header />
        <main className="review">{error && <p className="error" role="alert">{error}</p>}</main>
      </>
    );
  }

  const open = job.status === "needs_review";
  const valueOf = (name: FieldName) => edits[name] ?? job[name] ?? "";
  const changed = (Object.keys(edits) as FieldName[]).filter(
    (name) => edits[name] !== (job[name] ?? ""),
  );
  // An edited field counts as checked once it is saved, which approving also does.
  const left = job.unclear_fields.filter((name) => !changed.includes(name));

  /** Saves the named fields. A saved field no longer needs checking. */
  async function save(names: FieldName[]) {
    const body = Object.fromEntries(names.map((name) => [name, valueOf(name).trim() || null]));
    setJob(await api<Job>(`/jobs/${id}`, "PATCH", body));
    setEdits((old) =>
      Object.fromEntries(Object.entries(old).filter(([name]) => !names.includes(name as FieldName))),
    );
  }

  async function run(action: () => Promise<void>) {
    setBusy(true);
    setError("");
    try {
      await action();
    } catch (caught) {
      setError(messageOf(caught));
    }
    setBusy(false);
  }

  const decide = (decision: "approve" | "reject") =>
    run(async () => {
      if (changed.length > 0) await save(changed);
      setJob(await api<Job>(`/jobs/${id}/${decision}`, "POST"));
    });

  return (
    <>
      <Header />
      <main className="review">
        <OriginalFile jobId={job.id} />
        <section className="panel">
          <Link href="/jobs">Back to all jobs</Link>
          <h1>{job.appliance ?? "New job"}</h1>
          {!open && <p className={`stamp ${job.status}`}>{STATUS_LABEL[job.status]}</p>}
          {open && left.length > 0 && (
            <p>Compare each field with an amber lamp to the customer&apos;s file.</p>
          )}

          {FIELDS.map(({ name, label }) => {
            const unclear = left.includes(name);
            const props = {
              id: name,
              value: valueOf(name),
              disabled: !open || busy,
              "aria-describedby": unclear ? `${name}-check` : undefined,
              onChange: (event: { target: { value: string } }) =>
                setEdits({ ...edits, [name]: event.target.value }),
            };
            return (
              <div key={name} className={unclear ? "field unclear" : "field"}>
                <i className={unclear ? "lamp check" : "lamp ok"} />
                <label htmlFor={name}>{label}</label>
                {name === "urgency" ? (
                  <select {...props}>
                    <option value="">Not set</option>
                    <option value="low">Low</option>
                    <option value="normal">Normal</option>
                    <option value="urgent">Urgent</option>
                  </select>
                ) : name === "problem" ? (
                  <textarea rows={3} maxLength={5000} {...props} />
                ) : (
                  <input {...props} />
                )}
                {unclear && open && (
                  <button id={`${name}-check`} disabled={busy} onClick={() => run(() => save([name]))}>
                    {valueOf(name) ? "This is right" : "Leave it empty"}
                  </button>
                )}
              </div>
            );
          })}

          {error && <p className="error" role="alert">{error}</p>}
          {open && (
            <div className="decide">
              <button className="primary" disabled={busy || left.length > 0} onClick={() => decide("approve")}>
                Approve job
              </button>
              <button disabled={busy} onClick={() => decide("reject")}>Reject job</button>
              {changed.length > 0 && (
                <button className="link" disabled={busy} onClick={() => run(() => save(changed))}>
                  Save without approving
                </button>
              )}
              {left.length > 0 && <p className="hint">{left.length} left to check before you can approve.</p>}
            </div>
          )}
        </section>
      </main>
    </>
  );
}
