import { CalendarDays, CheckCircle2, Clock3 } from "lucide-react";

import type { FitnessClass } from "../types";

export default function SummaryStats({ classes }: { classes: FitnessClass[] }) {
  const stats = [
    { label: "Upcoming classes", value: classes.length, icon: CalendarDays },
    { label: "Your bookings", value: classes.filter((c) => c.my_status === "BOOKED").length, icon: CheckCircle2 },
    { label: "Your waitlists", value: classes.filter((c) => c.my_status === "WAITLISTED").length, icon: Clock3 },
  ];
  return (
    <dl className="grid grid-cols-3 gap-3">
      {stats.map(({ label, value, icon: Icon }) => (
        <div key={label} className="rounded-2xl border border-navy/5 bg-white p-4 shadow-sm">
          <dt className="flex flex-col gap-2 text-xs text-navy/60 sm:flex-row sm:items-center sm:text-sm">
            <Icon className="size-4 text-electric" aria-hidden />
            {label}
          </dt>
          <dd className="mt-1 text-2xl font-semibold">{value}</dd>
        </div>
      ))}
    </dl>
  );
}
