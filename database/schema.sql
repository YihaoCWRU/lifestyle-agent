CREATE TABLE IF NOT EXISTS users (
  id UUID PRIMARY KEY,
  email_or_username TEXT UNIQUE NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS user_profiles (
  id UUID PRIMARY KEY,
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  transportation_preference TEXT NOT NULL DEFAULT 'walking',
  preferred_time_of_day TEXT NOT NULL DEFAULT 'afternoon',
  energy_preference TEXT NOT NULL DEFAULT 'medium',
  food_preferences JSONB NOT NULL DEFAULT '[]'::jsonb,
  activity_preferences JSONB NOT NULL DEFAULT '[]'::jsonb,
  avoid_preferences JSONB NOT NULL DEFAULT '[]'::jsonb,
  max_distance_km NUMERIC NOT NULL DEFAULT 3.0,
  max_walking_minutes INTEGER NOT NULL DEFAULT 25,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE(user_id)
);

CREATE TABLE IF NOT EXISTS plans (
  id UUID PRIMARY KEY,
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  plan_date DATE NOT NULL,
  input_context JSONB NOT NULL,
  generated_plan JSONB NOT NULL,
  planner_reasoning_summary TEXT NOT NULL,
  preference_match_rate NUMERIC NOT NULL DEFAULT 0,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS feedback (
  id UUID PRIMARY KEY,
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  plan_id UUID REFERENCES plans(id) ON DELETE SET NULL,
  rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
  accepted BOOLEAN NOT NULL DEFAULT false,
  modified BOOLEAN NOT NULL DEFAULT false,
  rejection_reason TEXT,
  feedback_tags JSONB NOT NULL DEFAULT '[]'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS preference_weights (
  id UUID PRIMARY KEY,
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  distance_weight NUMERIC NOT NULL DEFAULT 0.18,
  calendar_fit_weight NUMERIC NOT NULL DEFAULT 0.18,
  weather_weight NUMERIC NOT NULL DEFAULT 0.18,
  energy_match_weight NUMERIC NOT NULL DEFAULT 0.18,
  transportation_weight NUMERIC NOT NULL DEFAULT 0.14,
  food_preference_weight NUMERIC NOT NULL DEFAULT 0.09,
  novelty_weight NUMERIC NOT NULL DEFAULT 0.05,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE(user_id)
);

CREATE TABLE IF NOT EXISTS evaluation_metrics (
  id UUID PRIMARY KEY,
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  date DATE NOT NULL,
  average_rating NUMERIC NOT NULL DEFAULT 0,
  preference_match_rate NUMERIC NOT NULL DEFAULT 0,
  feedback_adoption_rate NUMERIC NOT NULL DEFAULT 0,
  plan_acceptance_rate NUMERIC NOT NULL DEFAULT 0,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
