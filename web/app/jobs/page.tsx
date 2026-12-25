"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { AddJob } from "@/components/AddJob";
import { Header } from "@/components/Header";
import { JobMap } from "@/components/JobMap";
import { api, messageOf, STATUS_LABEL, type Job, type Status } from "@/lib/api";

const STATUSES = Object.keys(STATUS_LABEL) as Status[];

export default function JobsPage() {
  const [jobs, setJobs] = useState<Job[]>();
  const [status, setStatus] = useState<Status>("needs_review");
  const [error, setError] = useState("");

  useEffect(() => {
    api<Job[]>("/jobs?limit=100").then(setJobs, (caught) => setError(messageOf(caught)));
  }, []);

  const shown = jobs?.filter((job) => job.status === status) ?? [];

  return (
    <>
      <Header />
      <main className="desk">
        <div>
          <AddJob />
          <nav className="tabs" aria-label="Jobs by status">
            {STATUSES.map((name) => (
              <button key={name} aria-pressed={name === status} onClick={() => setStatus(name)}>
                {STATUS_LABEL[name]} {jobs?.filter((job) => job.status === name).length}
              </button>
            ))}
          </nav>
          {error && <p className="error" role="alert">{error}</p>}
          {jobs && shown.length === 0 && (
            <p className="empty">
              {status === "needs_review"
                ? "Nothing to review. Add a photo or PDF to make a job."
                : `No ${STATUS_LABEL[status].toLowerCase()} jobs yet.`}
            </p>
          )}
          <ul className="jobs">
            {shown.map((job) => (
              <li key={job.id}>
                <Link href={`/jobs/${job.id}`}>
                  <strong>{job.appliance ?? "Unknown appliance"}</strong>
                  {job.urgency === "urgent" && <em>Urgent</em>}
                  <span className="problem">{job.problem ?? "No problem written"}</span>
                  <span className="who">
                    {job.customer_name ?? "No name"}, {job.address ?? "no address"}
                  </span>
                  {job.unclear_fields.length > 0 && (
                    <span className="lamps">
                      {job.unclear_fields.map((name) => (
                        <i key={name} className="lamp check" />
                      ))}
                      {job.unclear_fields.length} to check
                    </span>
                  )}
                </Link>
              </li>
            ))}
          </ul>
        </div>
        {jobs && <JobMap key={status} jobs={shown} />}
      </main>
    </>
  );
}
