// Mirrors the Pydantic schemas in backend/app/schemas.
export interface Member {
  id: number;
  name: string;
}

export type MemberStatus = "NOT_BOOKED" | "BOOKED" | "WAITLISTED";

export interface FitnessClass {
  id: number;
  name: string;
  description: string;
  start_time: string;
  capacity: number;
  booked_count: number;
  available_spots: number;
  waitlist_count: number;
  my_status: MemberStatus;
  waitlist_position: number | null;
}

export interface BookingResult {
  message: string;
  status: "BOOKED" | "WAITLISTED";
  class_id: number;
  position: number | null;
}

export interface CancelResult {
  message: string;
  status: "CANCELLED";
  class_id: number;
  previous_status: "BOOKED" | "WAITLISTED";
  promoted_member_id: number | null;
}
