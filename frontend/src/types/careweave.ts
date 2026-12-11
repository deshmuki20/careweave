export type UserRole = "patient" | "admin" | "guest";
export interface User {
  user_id: string;
  full_name: string;
  email: string;
  role: UserRole;
  phone?: string | null;
  created_at: string;
}

export interface HealthProfile {
  user_id: string;
  age: number | null;
  blood_type: string | null;
  allergies: string[];
  chronic_conditions: string[];
  current_medications: string[];
  medical_history_notes: string;
  emergency_trigger_keyword: string;
  updated_at: string;
}

export interface MedicalTermExplanation {
  term: string;
  plain_explanation: string;
}

export interface MedicalRecord {
  record_id: string;
  user_id: string;
  title: string;
  record_type: string;
  file_name: string;
  file_size_bytes: number;
  content_type: string;
  storage_key: string;
  extracted_text: string;
  ai_summary: string;
  terminology_explanations: MedicalTermExplanation[];
  disclaimer: string;
  created_at: string;
}

export interface WellnessReminder {
  reminder_id: string;
  user_id: string;
  title: string;
  category: string;
  schedule_time: string;
  notes: string;
  completed: boolean;
  created_at: string;
}

export interface Doctor {
  doctor_id: string;
  full_name: string;
  specialty: string;
  hospital_name: string;
  city: string;
  latitude: number;
  longitude: number;
  years_experience: number;
  bio: string;
  languages: string[];
  available_slots: string[];
  rating: number;
  consultation_mode: "in_person" | "telehealth" | "hybrid";
  is_sample_data: boolean;
}

export interface Appointment {
  appointment_id: string;
  user_id: string;
  doctor_id: string;
  doctor_name: string;
  specialty: string;
  hospital_name: string;
  preferred_slot: string;
  reason: string;
  consultation_type: "in_person" | "telehealth";
  share_health_summary_consent: boolean;
  status: "pending" | "confirmed" | "completed" | "cancelled";
  notes?: string | null;
  is_sample_data: boolean;
  created_at: string;
  updated_at: string;
}

export interface EmergencyContact {
  contact_id: string;
  user_id: string;
  name: string;
  relationship: string;
  phone: string;
  notify_on_sos: boolean;
  created_at: string;
}

export interface EmergencyRequest {
  request_id: string;
  user_id: string;
  trigger_type: string;
  severity: string;
  description: string;
  user_confirmed: boolean;
  location_consent: boolean;
  latitude?: number | null;
  longitude?: number | null;
  location_label?: string | null;
  status: "awaiting_confirmation" | "active" | "acknowledged" | "resolved" | "cancelled";
  contacts_notified_count: number;
  prototype_notice: string;
  created_at: string;
  updated_at: string;
}

export interface EmergencyFacility {
  facility_id: string;
  name: string;
  facility_type: string;
  address: string;
  phone: string;
  latitude: number;
  longitude: number;
  open_24_7: boolean;
  distance_km?: number | null;
  is_sample_data: boolean;
}

export interface HealthcareReport {
  report_id: string;
  tracking_id: string;
  user_id: string;
  category: string;
  facility_or_subject: string;
  description: string;
  location_consent: boolean;
  location_text?: string | null;
  latitude?: number | null;
  longitude?: number | null;
  evidence_file_name?: string | null;
  status: "submitted" | "under_review" | "investigation_scheduled" | "resolved" | "dismissed";
  reviewer_notes?: string | null;
  reviewed_by?: string | null;
  human_review_notice: string;
  created_at: string;
  updated_at: string;
}

export interface PendingConfirmationAction {
  action_id: string;
  action_type: "trigger_sos" | "book_appointment" | "submit_report" | "create_reminder";
  domain: string;
  title: string;
  summary: string;
  payload: Record<string, unknown>;
}

export interface OrchestratorChatResponse {
  session_id: string;
  message_id: string;
  routed_domain: "personal_healthcare" | "doctor_coordination" | "emergency" | "public_reporting" | "general";
  confidence: number;
  response: string;
  requires_confirmation: boolean;
  pending_action?: PendingConfirmationAction | null;
  actions_taken: string[];
  context_used: string[];
  safety_notices: string[];
  suggested_route?: string | null;
  created_at: string;
}

export interface ConversationMessage {
  message_id: string;
  user_id: string;
  session_id: string;
  role: "user" | "assistant";
  content: string;
  routed_domain?: string | null;
  created_at: string;
}

export interface NotificationItem {
  notification_id: string;
  user_id: string;
  channel: string;
  title: string;
  message: string;
  domain: string;
  is_read: boolean;
  created_at: string;
}

export interface AuditLogItem {
  audit_id: string;
  user_id: string;
  actor_role: string;
  action: string;
  resource_type: string;
  resource_id?: string | null;
  details: Record<string, unknown>;
  created_at: string;
}
