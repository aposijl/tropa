import axios from 'axios';

// ─── Types ───────────────────────────────────────────────────────────────────

export interface UserRegister {
  email: string;
  password: string;
}

export interface UserLogin {
  email: string;
  password: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
}

export interface RegisterResponse {
  message: string;
  user_id: string;
}

export interface UserProfileUpdate {
  fitness_level: number;       // 1–5
  experience_hikes: number;
  max_distance_km: number;
  max_elevation_gain: number;
  age: number;
  equipment: string[];
}

export interface UserProfileResponse extends UserProfileUpdate {
  user_id: string;
}

export interface RouteResponse {
  id: string;
  name: string;
  distance_km: number | null;
  elevation_gain: number | null;
  max_elevation: number | null;
  difficulty: number | null;
  duration_days: number | null;
  required_equipment: string[] | null;
  winter_equipment: string[] | null;
  elevation_profile: { km: number; elevation: number }[] | null;
  created_at: string;
  region_id: string | null;
  region_name: string | null;
  coordinates: [number, number][] | null;
}

export interface CommentResponse {
  id: string;
  route_id: string;
  user_id: string;
  email: string;
  text: string;
  created_at: string;
}

export interface Risk {
  type: string;
  level: string;
  message: string;
}

export interface ScoreComponent {
  label: string;
  score: number;
  weight: number;
  explanation: string;
}

export interface RouteRecommendation extends RouteResponse {
  score: number;
  safety_level: 'SAFE' | 'CAUTION' | 'DANGEROUS';
  safety_score: number;
  risks: Risk[];
  score_breakdown: ScoreComponent[];
  weather?: WeatherData | null;
}

export interface RecommendRequest {
  planned_date: string; // ISO date string, e.g. "2026-07-25"
}

export interface WeatherData {
  temp: number;
  wind_speed: number;
  precipitation: number;
}

export interface CarpathianWeather {
  Chornohora: WeatherData;
  Svydovets: WeatherData;
}

export interface PlanCreate {
  route_id: string;
  planned_date: string;
  notes?: string;
}

export interface SafetyReport {
  level: 'SAFE' | 'CAUTION' | 'DANGEROUS';
  score: number;
  risks: Risk[];
  weather: Record<string, unknown>;
}

export interface PlanResponse {
  id: string;
  route_id: string;
  planned_date: string;
  status: string;
  safety_report: SafetyReport | null;
  notes: string | null;
}

// ─── Axios instance ───────────────────────────────────────────────────────────

const api = axios.create({
  baseURL: 'http://localhost:8001',
  headers: { 'Content-Type': 'application/json' },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token');
      localStorage.removeItem('email');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  },
);

// ─── Auth ─────────────────────────────────────────────────────────────────────

export const register = (data: UserRegister) =>
  api.post<RegisterResponse>('/api/auth/register', data).then((r) => r.data);

export const login = (data: UserLogin) =>
  api.post<TokenResponse>('/api/auth/login', data).then((r) => r.data);

// ─── User profile ─────────────────────────────────────────────────────────────

export const getProfile = () =>
  api.get<UserProfileResponse>('/api/users/profile').then((r) => r.data);

export const updateProfile = (data: UserProfileUpdate) =>
  api.put<UserProfileResponse>('/api/users/profile', data).then((r) => r.data);

// ─── Routes ───────────────────────────────────────────────────────────────────

export const getRoutes = () =>
  api.get<RouteResponse[]>('/api/routes/').then((r) => r.data);

export const getRoute = (id: string) =>
  api.get<RouteResponse>(`/api/routes/${id}`).then((r) => r.data);

export const recommend = (data: RecommendRequest) =>
  api.post<RouteRecommendation[]>('/api/routes/recommend', data).then((r) => r.data);

export const getRouteSafety = (routeId: string, date: string) =>
  api.get<RouteRecommendation>(`/api/routes/${routeId}/safety`, { params: { date } }).then((r) => r.data);

// ─── Weather ──────────────────────────────────────────────────────────────────

export const getCarpathianWeather = (date?: string) =>
  api.get<CarpathianWeather>('/api/weather/', { params: date ? { date } : {} }).then((r) => r.data);

// ─── Plans ────────────────────────────────────────────────────────────────────

export const getPlans = () =>
  api.get<PlanResponse[]>('/api/plans/').then((r) => r.data);

export const createPlan = (data: PlanCreate) =>
  api.post<PlanResponse>('/api/plans/', data).then((r) => r.data);

export const deletePlan = (id: string) =>
  api.delete(`/api/plans/${id}`);

export const updatePlanStatus = (id: string, status: string) =>
  api.patch<PlanResponse>(`/api/plans/${id}/status`, { status }).then((r) => r.data);

export const updatePlanNotes = (id: string, notes: string | null) =>
  api.patch<PlanResponse>(`/api/plans/${id}/notes`, { notes }).then((r) => r.data);

export const recalculatePlan = (id: string) =>
  api.post<PlanResponse>(`/api/plans/${id}/recalculate`).then((r) => r.data);

// ─── Comments ─────────────────────────────────────────────────────────────────

export const getComments = (routeId: string) =>
  api.get<CommentResponse[]>(`/api/comments/${routeId}`).then((r) => r.data);

export const addComment = (routeId: string, text: string) =>
  api.post<CommentResponse>(`/api/comments/${routeId}`, { text }).then((r) => r.data);
