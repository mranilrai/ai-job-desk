"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { api, messageOf, type Job } from "@/lib/api";

const SAMPLES = [
  { file: "handwritten-note.jpg", label: "Handwritten note" },
  { file: "chat-screenshot.png", label: "Chat screenshot" },
  { file: "scanned-form.pdf", label: "Smudged form" },
];

export function AddJob() {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  /** Runs one way of making a job, then opens it. */
  async function add(make: () => Promise<Job>) {
    setBusy(true);
    setError("");
    try {
      const job = await make();
      router.push(`/jobs/${job.id}`);
    } catch (caught) {
      setError(messageOf(caught));
      setBusy(false);
    }
  }

  function readFile(file: Blob, name: string) {
    const body = new FormData();
    body.append("file", file, name);
    return api<Job>("/jobs/from-file", "POST", body);
  }

  async function readSample(name: string) {
    const reply = await fetch(`/samples/${name}`);
    return readFile(await reply.blob(), name);
  }

  const addByHand = () =>
    api<Job>("/jobs", "POST", { unclear_fields: ["customer_name", "address", "problem"] });

  return (
    <section
      className="add"
      aria-busy={busy}
      onDragOver={(event) => event.preventDefault()}
      onDrop={(event) => {
        event.preventDefault();
        const file = event.dataTransfer.files[0];
        if (file && !busy) add(() => readFile(file, file.name));
      }}
    >
      <label className={busy ? "button primary off" : "button primary"}>
        {busy ? "Reading the file…" : "Add a photo or PDF"}
        <input
          type="file"
          accept="image/jpeg,image/png,image/webp,application/pdf"
          disabled={busy}
          onChange={(event) => {
            const file = event.target.files?.[0];
            event.target.value = ""; // so the same file can be picked again
            if (file) add(() => readFile(file, file.name));
          }}
        />
      </label>
      <button disabled={busy} onClick={() => add(addByHand)}>
        Type it in
      </button>
      <p>
        No file ready? Read a sample:{" "}
        {SAMPLES.map((sample) => (
          <button
            key={sample.file}
            className="link"
            disabled={busy}
            onClick={() => add(() => readSample(sample.file))}
          >
            {sample.label}
          </button>
        ))}
      </p>
      {error && <p className="error" role="alert">{error}</p>}
    </section>
  );
}
