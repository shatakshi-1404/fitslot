import { AlertCircle, Dumbbell, Loader2 } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { api } from "./api/client";
import ClassCard, { type Feedback } from "./components/ClassCard";
import SummaryStats from "./components/SummaryStats";
import { errorText } from "./format";
import { useClasses } from "./hooks/useClasses";
import type { Member } from "./types";

export default function App() {
  const [members, setMembers] = useState<Member[] | null>(null);
  const [membersError, setMembersError] = useState<string | null>(null);
  const [memberId, setMemberId] = useState<number | null>(null);
  // Keyed by "memberId:classId" so one member never sees another's messages or spinners.
  const [feedback, setFeedback] = useState<Record<string, Feedback>>({});
  const [pending, setPending] = useState<Record<string, boolean>>({});
  const { classes, error, refresh } = useClasses(memberId);

  const loadMembers = useCallback(async () => {
    setMembersError(null);
    try {
      const list = await api.members();
      setMembers(list);
      setMemberId((current) => current ?? list[0]?.id ?? null);
    } catch (e) {
      setMembersError(errorText(e));
    }
  }, []);

  useEffect(() => {
    void loadMembers();
  }, [loadMembers]);

  async function act(classId: number, action: "book" | "cancel") {
    if (memberId === null) return;
    const key = `${memberId}:${classId}`;
    setPending((p) => ({ ...p, [key]: true }));
    setFeedback(({ [key]: _old, ...rest }) => rest);
    let result: Feedback;
    try {
      if (action === "book") {
        const r = await api.book(classId, memberId);
        result = { kind: "success", text: r.position ? `${r.message} (#${r.position})` : r.message };
      } else {
        const r = await api.cancel(classId, memberId);
        const promoted = r.promoted_member_id ? " Your spot went to the next person in line." : "";
        result = { kind: "success", text: `${r.message}.${promoted}` };
      }
    } catch (e) {
      result = { kind: "error", text: errorText(e) };
    }
    // Refresh after success AND failure: a failure often means our data was stale.
    await refresh();
    setFeedback((f) => ({ ...f, [key]: result }));
    setPending((p) => ({ ...p, [key]: false }));
  }

  const loadError = membersError ?? error;
  const loading = !loadError && (members === null || (memberId !== null && classes === null));

  return (
    <div className="mx-auto max-w-6xl px-4 py-6 sm:px-6">
      <header className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-3">
          <span className="rounded-xl bg-electric p-2.5 text-white">
            <Dumbbell className="size-6" aria-hidden />
          </span>
          <div>
            <h1 className="text-2xl font-bold tracking-tight">FitSlot</h1>
            <p className="text-sm text-navy/60">Book your neighbourhood gym classes</p>
          </div>
        </div>
        <label className="flex items-center gap-2 text-sm font-medium">
          Member
          <select
            value={memberId ?? ""}
            onChange={(e) => {
              setMemberId(Number(e.target.value));
              setFeedback({}); // old messages ("waitlisted #2") may no longer be true
            }}
            disabled={!members?.length}
            className="flex-1 rounded-xl border border-navy/15 bg-white px-3 py-2 disabled:opacity-50 sm:w-52"
          >
            {members?.map((m) => (
              <option key={m.id} value={m.id}>
                {m.name}
              </option>
            ))}
          </select>
        </label>
      </header>

      <main className="mt-6 space-y-6">
        {loadError && (
          <div role="alert" className="flex flex-wrap items-center gap-3 rounded-2xl bg-rose-50 p-4 text-rose-800">
            <AlertCircle className="size-5" aria-hidden />
            <span className="flex-1">{loadError}</span>
            <button
              type="button"
              onClick={() => void (membersError ? loadMembers() : refresh())}
              className="rounded-lg border border-rose-300 px-3 py-1.5 text-sm font-semibold"
            >
              Try again
            </button>
          </div>
        )}

        {loading && (
          <p className="flex items-center justify-center gap-2 py-16 text-navy/60">
            <Loader2 className="size-5 animate-spin" aria-hidden /> Loading classes…
          </p>
        )}

        {members?.length === 0 && <Empty text="No members yet. Run the seed script." />}

        {classes && (
          <>
            <SummaryStats classes={classes} />
            {classes.length === 0 ? (
              <Empty text="No upcoming classes. Check back soon." />
            ) : (
              <section className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                {classes.map((item) => {
                  const key = `${memberId}:${item.id}`;
                  return (
                    <ClassCard
                      key={key}
                      item={item}
                      pending={pending[key] ?? false}
                      feedback={feedback[key]}
                      onBook={() => void act(item.id, "book")}
                      onCancel={() => void act(item.id, "cancel")}
                    />
                  );
                })}
              </section>
            )}
          </>
        )}
      </main>
    </div>
  );
}

function Empty({ text }: { text: string }) {
  return <p className="rounded-2xl border border-dashed border-navy/20 p-10 text-center text-navy/60">{text}</p>;
}
