export type Plan = {
  title: string;
  schedule: string;
  activity: string;
  location: string;
  address?: string | null;
  latitude?: number | null;
  longitude?: number | null;
  maps_url?: string | null;
  place_source?: string;
  transportation: string;
  estimated_duration_minutes: number;
  distance_km: number;
  walking_minutes: number;
  place_rating?: number;
  route_mode?: string;
  route_duration_minutes?: number;
  route_source?: string;
  weather_adjustment: string;
  weather_condition?: string;
  temperature_c?: number;
  weather_source?: string;
  reason: string;
  alternatives: string[];
  score: number;
  planner_mode?: string;
};

export type PlanResponse = {
  plan_id: string;
  plan: Plan;
  preference_match_rate: number;
};

export type Metrics = {
  average_rating: number;
  preference_match_rate: number;
  feedback_adoption_rate: number;
  plan_acceptance_rate: number;
};

export type Profile = {
  transportation_preference: string;
  preferred_time_of_day: string;
  energy_preference: string;
  food_preferences: string[];
  activity_preferences: string[];
  avoid_preferences: string[];
  max_distance_km: number;
  max_walking_minutes: number;
};
