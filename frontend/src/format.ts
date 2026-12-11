// Always render in IST, whatever the viewer's own timezone is.
const dateTime = new Intl.DateTimeFormat("en-IN", {
  timeZone: "Asia/Kolkata",
  weekday: "short",
  day: "numeric",
  month: "short",
  hour: "numeric",
  minute: "2-digit",
});

export const formatIst = (iso: string) => `${dateTime.format(new Date(iso))} IST`;

export const errorText = (error: unknown) => (error instanceof Error ? error.message : "Something went wrong.");
