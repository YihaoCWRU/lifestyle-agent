import { Activity, Brain, Calendar, Check, CloudSun, Compass, ExternalLink, Loader2, MapPin, RefreshCw, Star, ThumbsDown, ThumbsUp } from 'lucide-react';
import { FormEvent, useEffect, useMemo, useState } from 'react';
import { api } from './lib/api';
import type { Metrics, PlanResponse, Profile } from './types/api';

type FeedbackMode = 'accept' | 'modify' | 'reject';
type Language = 'en' | 'zh';

const copy = {
  en: { title: 'Adaptive Daily Planner', subtitle: 'Calendar, weather, places, feedback, and Hermes optimization in one loop.', signIn: 'Sign in', identity: 'Username or email', memory: 'User Memory', planning: 'Planning Context', energy: 'Energy', transport: 'Transport', from: 'Available from', until: 'Available until', request: 'Manual request', busy: 'Add busy block', daily: 'Daily plan', intent: 'Intent plan', generated: 'Generated Plan', feedback: 'Feedback Loop', rating: 'Rating', comment: 'Comment', accept: 'Accept', modify: 'Modify', reject: 'Reject', currentLocation: 'Using your current location', fallback: 'Address fallback', route: 'Route', weather: 'Weather', openMap: 'Open map', average: 'Average rating', match: 'Preference match', adoption: 'Feedback adoption', acceptance: 'Acceptance rate', time: 'Time', maxWalk: 'Max walk', tags: 'Tags' },
  zh: { title: '自适应日程规划', subtitle: '在一个闭环中整合日程、天气、地点、反馈与 Hermes 优化。', signIn: '登录', identity: '用户名或邮箱', memory: '用户记忆', planning: '规划偏好', energy: '精力状态', transport: '出行方式', from: '空闲开始', until: '空闲结束', request: '个性化需求', busy: '添加忙碌时段', daily: '生成日程', intent: '按意图规划', generated: '推荐计划', feedback: '反馈闭环', rating: '评分', comment: '反馈内容', accept: '接受', modify: '修改', reject: '拒绝', currentLocation: '正在使用你的当前位置', fallback: '备用地址', route: '路线', weather: '天气', openMap: '打开地图', average: '平均评分', match: '偏好匹配', adoption: '反馈采纳', acceptance: '接受率', time: '偏好时间', maxWalk: '最大步行', tags: '标签' },
} as const;

const initialMetrics: Metrics = {
  average_rating: 0,
  preference_match_rate: 0,
  feedback_adoption_rate: 0,
  plan_acceptance_rate: 0,
};

export function App() {
  const [language, setLanguage] = useState<Language>('zh');
  const [identity, setIdentity] = useState('yihao@example.com');
  const [userId, setUserId] = useState<string | null>(null);
  const [location, setLocation] = useState('Current location');
  const [originCoordinates, setOriginCoordinates] = useState<string | null>(null);
  const [locationStatus, setLocationStatus] = useState('Requesting device location');
  const [energy, setEnergy] = useState('low');
  const [transportation, setTransportation] = useState('walking');
  const [intent, setIntent] = useState('我想放松一下，品尝本地美食。');
  const [availableStart, setAvailableStart] = useState('15:00');
  const [availableEnd, setAvailableEnd] = useState('17:30');
  const [busyBlocks, setBusyBlocks] = useState<Array<{ start: string; end: string; title: string }>>([]);
  const [plan, setPlan] = useState<PlanResponse | null>(null);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [metrics, setMetrics] = useState<Metrics>(initialMetrics);
  const [rating, setRating] = useState(4);
  const [comment, setComment] = useState('计划不错，但我希望步行更短一些。');
  const [loading, setLoading] = useState(false);
  const [notice, setNotice] = useState('');
  const t = copy[language];

  const loggedIn = Boolean(userId);
  const metricCards = useMemo(() => [
    [t.average, metrics.average_rating.toFixed(1), Star],
    [t.match, `${Math.round(metrics.preference_match_rate * 100)}%`, Check],
    [t.adoption, `${Math.round(metrics.feedback_adoption_rate * 100)}%`, Brain],
    [t.acceptance, `${Math.round(metrics.plan_acceptance_rate * 100)}%`, ThumbsUp],
  ], [metrics, t]);

  useEffect(() => {
    if (!userId) return;
    refreshUserState(userId).catch((error) => setNotice(error.message));
  }, [userId]);

  useEffect(() => {
    requestCurrentLocation();
  }, []);

  async function refreshUserState(id = userId) {
    if (!id) return;
    const [profileData, metricData] = await Promise.all([api.profile(id), api.metrics(id)]);
    setProfile(profileData);
    setMetrics(metricData);
  }

  function requestCurrentLocation() {
    if (!navigator.geolocation) {
      setLocationStatus('Location is unavailable in this browser. Enter an address instead.');
      return;
    }
    setLocationStatus('Requesting device location');
    navigator.geolocation.getCurrentPosition(
      (position) => {
        setOriginCoordinates(`${position.coords.longitude.toFixed(6)},${position.coords.latitude.toFixed(6)}`);
        setLocationStatus('Using your current location');
      },
      () => setLocationStatus('Location permission was not granted. Enter an address instead.'),
      { enableHighAccuracy: false, timeout: 8000, maximumAge: 300000 },
    );
  }

  async function handleLogin(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setNotice('');
    try {
      const response = await api.login(identity);
      setUserId(response.user_id);
      setNotice(response.profile_loaded ? 'Profile loaded.' : 'New profile created.');
    } catch (error) {
      setNotice(error instanceof Error ? error.message : 'Login failed.');
    } finally {
      setLoading(false);
    }
  }

  async function generateDailyPlan() {
    if (!userId) return;
    setLoading(true);
    setNotice('');
    try {
      const response = await api.dailyPlan({
        user_id: userId,
        location,
        origin_coordinates: originCoordinates,
        locale: language,
        energy_level: energy,
        manual_intent: intent || null,
        transportation,
        available_start: availableStart,
        available_end: availableEnd,
        busy_blocks: busyBlocks,
      });
      setPlan(response);
      await refreshUserState(userId);
    } catch (error) {
      setNotice(error instanceof Error ? error.message : 'Plan generation failed.');
    } finally {
      setLoading(false);
    }
  }

  async function generateCustomPlan() {
    if (!userId) return;
    setLoading(true);
    setNotice('');
    try {
      const response = await api.customPlan({ user_id: userId, location, origin_coordinates: originCoordinates, locale: language, intent, energy_level: energy, transportation, available_start: availableStart, available_end: availableEnd, busy_blocks: busyBlocks });
      setPlan(response);
      await refreshUserState(userId);
    } catch (error) {
      setNotice(error instanceof Error ? error.message : 'Custom planning failed.');
    } finally {
      setLoading(false);
    }
  }

  async function sendFeedback(mode: FeedbackMode) {
    if (!userId || !plan) return;
    setLoading(true);
    setNotice('');
    try {
      const response = await api.feedback({
        user_id: userId,
        feedback_id: `${plan.plan_id}-${mode}-${rating}-${comment.trim().toLowerCase()}`.slice(0, 100),
        plan_id: plan.plan_id,
        rating,
        accepted: mode === 'accept',
        modified: mode === 'modify',
        comment,
        locale: language,
      });
      setNotice(`${response.updated_learning_summary} ${t.tags}: ${response.tags.join(', ') || 'none'}`);
      await refreshUserState(userId);
    } catch (error) {
      setNotice(error instanceof Error ? error.message : 'Feedback failed.');
    } finally {
      setLoading(false);
    }
  }

  async function recordBehavior(eventType: string, extra: Record<string, string | null> = {}) {
    if (!userId || !plan) return;
    try {
      await api.behaviorEvent({ user_id: userId, event_id: crypto.randomUUID(), plan_id: plan.plan_id, event_type: eventType, place_category: plan.plan.activity?.toLowerCase().includes('cafe') ? 'cafe' : null, ...extra });
    } catch {
      // Behavioral learning must not interrupt a user action.
    }
  }

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <div className="brand"><Compass size={26} /><span>Lifestyle-Agent</span></div>
        <form onSubmit={handleLogin} className="login-form">
          <label>{t.identity}</label>
          <input value={identity} onChange={(event) => setIdentity(event.target.value)} />
          <button disabled={loading} type="submit">{loading ? <Loader2 className="spin" size={18} /> : <Check size={18} />} {t.signIn}</button>
        </form>
        <div className="profile-panel">
          <h2>{t.memory}</h2>
          {profile ? (
            <>
              <p><strong>{t.transport}</strong>{profile.transportation_preference}</p>
              <p><strong>{t.time}</strong>{profile.preferred_time_of_day}</p>
              <p><strong>{t.energy}</strong>{profile.energy_preference}</p>
              <p><strong>{t.maxWalk}</strong>{profile.max_walking_minutes} min</p>
              <div className="chips">{[...profile.food_preferences, ...profile.activity_preferences].map((item) => <span key={item}>{item}</span>)}</div>
            </>
          ) : <p className="muted">Sign in to load persistent preferences.</p>}
        </div>
      </aside>

      <section className="workspace">
        <header className="topbar">
          <div>
            <h1>{t.title}</h1>
            <p>{t.subtitle}</p>
          </div>
          <div className="button-row"><button type="button" aria-pressed={language === 'zh'} onClick={() => setLanguage('zh')}>中文</button><button type="button" aria-pressed={language === 'en'} onClick={() => setLanguage('en')}>EN</button></div>
          <button className="icon-button" onClick={() => refreshUserState()} disabled={!loggedIn || loading} title="Refresh metrics"><RefreshCw size={18} /></button>
        </header>

        <section className="metrics-grid">
          {metricCards.map(([label, value, Icon]) => (
            <div className="metric" key={label as string}><Icon size={20} /><span>{label as string}</span><strong>{value as string}</strong></div>
          ))}
        </section>

        <section className="planner-layout">
          <div className="control-panel">
            <h2>{t.planning}</h2>
            <div className="field-grid">
              <label>{t.currentLocation}<span>{locationStatus}</span><button type="button" onClick={requestCurrentLocation} title={t.currentLocation}><MapPin size={16} /></button></label>
              {!originCoordinates && <label>{t.fallback}<input value={location} onChange={(event) => setLocation(event.target.value)} placeholder={t.fallback} /></label>}
              <label>{t.energy}<select value={energy} onChange={(event) => setEnergy(event.target.value)}><option>low</option><option>medium</option><option>high</option></select></label>
              <label>{t.transport}<select value={transportation} onChange={(event) => setTransportation(event.target.value)}><option>walking</option><option>public transit</option><option>driving</option></select></label>
              <label>{t.from}<input type="time" value={availableStart} onChange={(event) => setAvailableStart(event.target.value)} /></label>
              <label>{t.until}<input type="time" value={availableEnd} onChange={(event) => setAvailableEnd(event.target.value)} /></label>
            </div>
            <label>{t.request}<textarea value={intent} onChange={(event) => setIntent(event.target.value)} /></label>
            <div className="button-row"><button type="button" onClick={() => setBusyBlocks((blocks) => [...blocks, { start: '16:00', end: '16:30', title: 'Busy' }])}>{t.busy}</button>{busyBlocks.map((block, index) => <button type="button" key={`${block.start}-${index}`} onClick={() => setBusyBlocks((blocks) => blocks.filter((_, itemIndex) => itemIndex !== index))}>{block.start}-{block.end}</button>)}</div>
            <div className="button-row"><button disabled={!loggedIn || loading} onClick={generateDailyPlan}><Calendar size={18} /> {t.daily}</button><button disabled={!loggedIn || loading} onClick={generateCustomPlan}><Activity size={18} /> {t.intent}</button></div>
          </div>

          <div className="plan-panel">
            <h2>{t.generated}</h2>
            {plan ? (
              <article className="plan-card">
                <div className="plan-title"><MapPin size={22} /><div><h3>{plan.plan.title}</h3><span>{plan.plan.schedule}</span></div></div>
                <p>{plan.plan.activity}</p>
                <div className="plan-facts"><span>{plan.plan.transportation}</span><span>{plan.plan.walking_minutes} min walk</span><span>{plan.plan.distance_km} km</span><span>{Math.round(plan.preference_match_rate * 100)}% match</span><span>{plan.plan.place_source ?? 'mock'}</span><span>{plan.plan.planner_mode ?? 'rules'}</span></div>
                {plan.plan.address && <p className="place-address"><MapPin size={16} /> {plan.plan.address}</p>}
                {plan.plan.maps_url && <a className="map-link" href={plan.plan.maps_url} target="_blank" rel="noreferrer" onClick={() => recordBehavior('place_clicked')}><ExternalLink size={16} /> {t.openMap}</a>}
                {plan.plan.place_rating && <p className="place-address"><Star size={16} /> Place rating {plan.plan.place_rating.toFixed(1)}</p>}
                <p className="place-address">{t.route}: {plan.plan.route_mode ?? plan.plan.transportation}, {plan.plan.route_duration_minutes ?? plan.plan.walking_minutes} min, {plan.plan.route_source ?? 'estimate'}</p>
                <p className="place-address">{t.weather}: {plan.plan.weather_condition ?? 'current'}, {plan.plan.weather_condition === 'unknown' ? '--' : plan.plan.temperature_c ?? '--'} C ({plan.plan.weather_source ?? 'unknown'})</p>
                <p className="reason"><CloudSun size={18} /> {plan.plan.weather_adjustment}</p>
                <p>{plan.plan.reason}</p>
                <div className="alternatives">{plan.plan.alternatives.map((item) => <span key={item}>{item}</span>)}</div>
              </article>
            ) : <div className="empty-state">Generate a daily or intent-based plan to start the feedback loop.</div>}
          </div>
        </section>

        <section className="feedback-panel">
          <h2>{t.feedback}</h2>
          <label>{t.rating}<input type="range" min="1" max="5" value={rating} onChange={(event) => setRating(Number(event.target.value))} /><strong>{rating}/5</strong></label>
          <label>{t.comment}<textarea value={comment} onChange={(event) => setComment(event.target.value)} /></label>
          <div className="button-row"><button disabled={!plan || loading} onClick={() => sendFeedback('accept')}><ThumbsUp size={18} /> {t.accept}</button><button disabled={!plan || loading} onClick={() => { recordBehavior('route_modified', { from_transport: transportation, to_transport: 'taxi' }); sendFeedback('modify'); }}><Brain size={18} /> {t.modify}</button><button disabled={!plan || loading} onClick={() => { recordBehavior('plan_ended_early'); sendFeedback('reject'); }}><ThumbsDown size={18} /> {t.reject}</button></div>
          {notice && <p className="notice">{notice}</p>}
        </section>
      </section>
    </main>
  );
}
