import { CalendarClock, Loader2, Users } from "lucide-react";

import { formatIst } from "../format";
import type { FitnessClass } from "../types";

export interface Feedback {
  kind: "success" | "error";
  text: string;
}

interface Props {
  item: FitnessClass;
  pending: boolean;
  feedback?: Feedback;
  onBook: () => void;
  onCancel: () => void;
}

function badge(item: FitnessClass) {
  if (item.my_status === "BOOKED") return { text: "Booked", style: "bg-emerald-100 text-emerald-800" };
  if (item.my_status === "WAITLISTED")
    return { text: `Waitlisted #${item.waitlist_position}`, style: "bg-amber-100 text-amber-800" };
  if (item.available_spots === 0) return { text: "Full", style: "bg-rose-100 text-rose-800" };
  return { text: "Available", style: "bg-blue-100 text-blue-800" };
}

export default function ClassCard({ item, pending, feedback, onBook, onCancel }: Props) {
  const status = badge(item);
  const msLeft = new Date(item.start_time).getTime() - Date.now();
  const started = msLeft <= 0;
  const late = !started && msLeft < 2 * 60 * 60 * 1000;
  const mine = item.my_status !== "NOT_BOOKED";
  const label = started
    ? "Class started"
    : item.my_status === "BOOKED"
      ? "Cancel Booking"
      : item.my_status === "WAITLISTED"
        ? "Leave Waitlist"
        : item.available_spots > 0
          ? "Book Class"
          : "Join Waitlist";

  return (
    <article className="flex flex-col rounded-2xl border border-navy/5 bg-white p-5 shadow-sm transition-shadow hover:shadow-md">
      <div className="flex items-start justify-between gap-3">
        <h2 className="text-lg font-semibold">{item.name}</h2>
        <span className={`shrink-0 rounded-full px-3 py-1 text-xs font-semibold ${status.style}`}>{status.text}</span>
      </div>
      <p className="mt-1 text-sm text-navy/60">{item.description}</p>
      <p className="mt-4 flex items-center gap-2 text-sm font-medium">
        <CalendarClock className="size-4 text-electric" aria-hidden />
        {formatIst(item.start_time)}
      </p>

      <div className="mt-4 h-1.5 overflow-hidden rounded-full bg-navy/5" aria-hidden>
        <div
          className="h-full rounded-full bg-electric transition-all"
          style={{ width: `${Math.min((item.booked_count / item.capacity) * 100, 100)}%` }}
        />
      </div>
      <dl className="mt-3 grid grid-cols-4 gap-2 text-center">
        {[
          ["Capacity", item.capacity],
          ["Booked", item.booked_count],
          ["Available", item.available_spots],
          ["Waiting", item.waitlist_count],
        ].map(([name, value]) => (
          <div key={name}>
            <dt className="text-xs text-navy/50">{name}</dt>
            <dd className="font-semibold">{value}</dd>
          </div>
        ))}
      </dl>

      {late && (
        <p className="mt-3 text-xs text-amber-700">
          Starts in under 2 hours: a cancelled spot is not passed to the waitlist.
        </p>
      )}

      <div className="mt-auto pt-4">
        <button
          type="button"
          onClick={mine ? onCancel : onBook}
          disabled={pending || started}
          className={`flex w-full items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold transition disabled:cursor-not-allowed disabled:opacity-50 ${
            mine
              ? "border border-navy/15 hover:bg-navy/5"
              : "bg-electric text-white hover:brightness-110"
          }`}
        >
          {pending ? (
            <Loader2 className="size-4 animate-spin" aria-hidden />
          ) : (
            !mine && <Users className="size-4" aria-hidden />
          )}
          {pending ? "Please wait…" : label}
        </button>
        <p
          role="status"
          className={`mt-2 min-h-5 text-sm ${feedback?.kind === "error" ? "text-rose-700" : "text-emerald-700"}`}
        >
          {feedback?.text}
        </p>
      </div>
    </article>
  );
}
