"use client";

import { AdvancedMarker, APIProvider, Map, Pin } from "@vis.gl/react-google-maps";
import { useRouter } from "next/navigation";
import type { Job, Status } from "@/lib/api";

const KEY = process.env.NEXT_PUBLIC_GOOGLE_MAPS_API_KEY;
const PIN_COLOR: Record<Status, string> = {
  needs_review: "#f0a400",
  approved: "#1d7a4f",
  rejected: "#7b8a87",
};

export function JobMap({ jobs }: { jobs: Job[] }) {
  const router = useRouter();
  const placed = jobs.filter((job) => job.lat !== null && job.lng !== null);

  if (!KEY) {
    return (
      <div className="map map-off">
        <p>The map needs a Google Maps key. Add it to web/.env.local.</p>
      </div>
    );
  }
  if (placed.length === 0) {
    return (
      <div className="map map-off">
        <p>None of these jobs has a place on the map yet.</p>
      </div>
    );
  }

  const lats = placed.map((job) => job.lat!);
  const lngs = placed.map((job) => job.lng!);
  const bounds = {
    south: Math.min(...lats) - 0.01,
    north: Math.max(...lats) + 0.01,
    west: Math.min(...lngs) - 0.01,
    east: Math.max(...lngs) + 0.01,
  };

  return (
    <div className="map">
      <APIProvider apiKey={KEY}>
        <Map mapId="DEMO_MAP_ID" defaultBounds={bounds} disableDefaultUI zoomControl>
          {placed.map((job) => (
            <AdvancedMarker
              key={job.id}
              position={{ lat: job.lat!, lng: job.lng! }}
              title={`${job.customer_name ?? "No name"}: ${job.problem ?? ""}`}
              onClick={() => router.push(`/jobs/${job.id}`)}
            >
              <Pin background={PIN_COLOR[job.status]} borderColor="#fff" glyphColor="#fff" />
            </AdvancedMarker>
          ))}
        </Map>
      </APIProvider>
    </div>
  );
}
