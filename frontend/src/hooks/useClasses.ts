import { useCallback, useEffect, useRef, useState } from "react";

import { api } from "../api/client";
import { errorText } from "../format";
import type { FitnessClass } from "../types";

/** Server data is the single source of truth: no optimistic updates. */
export function useClasses(memberId: number | null) {
  const [data, setData] = useState<{ memberId: number; classes: FitnessClass[] } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const latest = useRef(0);

  const refresh = useCallback(async () => {
    if (memberId === null) return;
    const requestId = ++latest.current;
    try {
      const classes = await api.classes(memberId);
      // Ignore a slow response that arrives after a newer one (e.g. member switched).
      if (requestId !== latest.current) return;
      setData({ memberId, classes });
      setError(null);
    } catch (e) {
      if (requestId === latest.current) setError(errorText(e));
    }
  }, [memberId]);

  useEffect(() => {
    setError(null);
    void refresh();
    const onFocus = () => void refresh();
    window.addEventListener("focus", onFocus);
    const timer = window.setInterval(onFocus, 30_000);
    return () => {
      window.removeEventListener("focus", onFocus);
      window.clearInterval(timer);
    };
  }, [refresh]);

  // Never show one member's statuses under another member's name.
  const classes = data && data.memberId === memberId ? data.classes : null;
  return { classes, error, refresh };
}
