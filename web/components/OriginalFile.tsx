"use client";

import { useEffect, useState } from "react";

/** Shows the customer's own file, so the fields can be checked against it. */
export function OriginalFile({ jobId }: { jobId: number }) {
  const [file, setFile] = useState<{ url: string; type: string } | "none" | "failed">();

  useEffect(() => {
    let url = "";
    let left = false;
    fetch(`/api/jobs/${jobId}/file`)
      .then(async (reply) => {
        if (reply.status === 404) return setFile("none");
        if (!reply.ok) return setFile("failed");
        const blob = await reply.blob();
        if (left) return;
        url = URL.createObjectURL(blob);
        setFile({ url, type: blob.type });
      })
      .catch(() => setFile("failed"));
    return () => {
      left = true;
      URL.revokeObjectURL(url);
    };
  }, [jobId]);

  if (!file) return <div className="original" aria-busy />;
  if (file === "none") return <div className="original"><p>This job was typed in. It has no file.</p></div>;
  if (file === "failed") return <div className="original"><p>The file did not load. Reload the page to try again.</p></div>;
  return (
    <div className="original">
      {file.type === "application/pdf" ? (
        <iframe src={`${file.url}#toolbar=0&view=FitH`} title="The customer's PDF" />
      ) : (
        <a href={file.url} target="_blank">
          <img src={file.url} alt="The customer's photo. Opens in full size." />
        </a>
      )}
    </div>
  );
}
