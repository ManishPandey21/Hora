// Mirrors the JSON emitted by the FastAPI engine (/api/kundali).

export interface Dignity {
  status: string;
  lord: string;
  relation_to_lord: string;
  is_exalted: boolean;
  is_debilitated: boolean;
}

export interface PlanetEntry {
  name: string;
  longitude: number;
  sign: string;
  sign_index: number;
  degree: number;
  dms: string;
  nakshatra: string;
  nakshatra_index: number;
  pada: number;
  house: number;
  retrograde: boolean;
  combust: boolean;
  speed: number;
  dignity?: Dignity;
  d9_sign?: string;
  d9_dignity?: string;
  vargottama?: boolean;
  pushkara_navamsha?: boolean;
}

export interface ShadbalaPlanet {
  sthana: number;
  sthana_detail: { uchcha: number; saptavargaja: number; ojayugma: number; kendradi: number; drekkana: number };
  dig: number;
  kala: number;
  kala_detail: {
    nathonnata: number; paksha: number; tribhaga: number; abda: number; masa: number;
    vara: number; hora: number; ayana: number; yuddha: number;
  };
  chesta: number;
  naisargika: number;
  drik: number;
  total_virupas: number;
  rupas: number;
  required_rupas: number;
  strength_pct: number;
  ishta_phala: number;
  kashta_phala: number;
  rank: number;
}

export interface Shadbala {
  planets: Record<string, ShadbalaPlanet>;
  context: {
    birth_by_day: boolean;
    vara_lord: string;
    hora_lord: string;
    abda_lord: string;
    masa_lord: string;
    tribhaga_lord: string;
    natural_benefics: string[];
    planetary_wars: { planets: string[]; winner: string; yuddha_bala: number }[];
  };
}

export interface BavEntry {
  by_sign: number[];
  by_house: number[];
  total: number;
  bindus_in_own_sign: number;
  prastara: Record<string, number[]>;
  trikona_shodhita: number[];
  ekadhipatya_shodhita: number[];
  ekadhipatya_by_house: number[];
  rasi_pinda: number;
  graha_pinda: number;
  shodhya_pinda: number;
}

export interface AshtakavargaAnalysis {
  houses: { house: number; sign: string; sav: number; grade: string }[];
  strongest_houses: number[];
  weakest_houses: number[];
  favourable_houses: number[];
  weak_houses: number[];
  purushartha: Record<string, number>;
  checks: Record<string, boolean | number>;
  planets: Record<string, { house: number; bindus_in_own_sign: number; grade: string; sav_of_house: number }>;
}

export interface PanchaVargiya {
  kshetra: number; uchcha: number; hadda: number; drekkana: number; navamsha: number;
  total: number; bala: number; class: string; hadda_lord: string;
}

export interface Varshaphal {
  year_number: number;
  completed_years: number;
  pravesh_utc: string;
  pravesh_local: string;
  next_pravesh_local: string;
  weekday: string;
  day_birth: boolean;
  varsha_lagna: { sign: string; sign_index: number; degree: number; nakshatra: string; lord: string };
  planets: {
    name: string; sign: string; sign_index: number; degree: number; house: number;
    nakshatra: string; pada: number; retrograde: boolean; combust: boolean;
    dignity: { status: string };
  }[];
  muntha: { sign: string; sign_index: number; house: number; lord: string; lord_house: number; favourable_house: boolean };
  panchadhikaris: Record<string, string>;
  candidates: { planet: string; offices: string[]; house_in_varsha: number; aspect_to_lagna: string | null; pancha_vargiya_bala: number }[];
  varsheshwara: string;
  varsheshwara_basis: string;
  pancha_vargiya_bala: Record<string, PanchaVargiya>;
  mudda_dasha: { lord: string; start: string; end: string; days: number; current: boolean }[];
  year_timeline?: VarshaPeriod[];
  conventions: string;
}

export interface VarshaPeriod {
  lord: string;
  start: string;
  end: string;
  current: boolean;
  natal: { mahadasha: string; antardasha: string; pratyantardasha: string; from: string; to: string }[];
  ingresses: {
    planet: string; date: string; sign: string; house_from_moon: number; house_from_lagna: number;
    favourable_house?: boolean; bav_bindus?: number | null; sav?: number;
  }[];
}

export interface GocharPlanet {
  planet: string; sign: string; sign_index: number; degree: number; nakshatra: string; pada: number;
  retrograde: boolean; house_from_moon: number; house_from_lagna: number; favourable_house: boolean;
  vedha_by: string[]; classical: string; sav: number;
  bav_bindus: number | null; bav_grade: string | null;
  kakshya?: number; kakshya_lord?: string; kakshya_bindu?: boolean;
  verdict: string;
}

export interface GocharSpan { from: string | null; to: string | null; current: boolean }

export interface Gochar {
  as_of: string;
  reference: { moon_sign: string; lagna_sign: string };
  planets: GocharPlanet[];
  saturn: {
    status: string;
    house_from_moon: number;
    sade_sati: (GocharSpan & { phases: { phase: string; from: string; to: string; current: boolean }[] })[];
    kantaka_shani: GocharSpan[];
    ashtama_shani: GocharSpan[];
  };
  double_transit_houses: number[];
  upcoming_ingresses: {
    planet: string; date: string; sign: string; house_from_moon: number; house_from_lagna: number;
    favourable_house: boolean; sav: number; bav_bindus?: number;
  }[];
  conventions: string;
}

/** The Lagna's own Ashtakavarga (BPHS 66.66-68): no Shodhya Pinda. */
export type LagnaBav = Omit<BavEntry, "rasi_pinda" | "graha_pinda" | "shodhya_pinda">;

export interface Ashtakavarga {
  signs: string[];
  lagna_sign: number;
  bav: Record<string, BavEntry>;
  lagna_bav?: LagnaBav;
  sav: {
    by_sign: number[]; by_house: number[]; total: number;
    /** Sums of the seven planets' reduced BAVs, per stage. */
    trikona_shodhita?: number[]; trikona_by_house?: number[]; trikona_total?: number;
    ekadhipatya_shodhita?: number[]; ekadhipatya_by_house?: number[]; ekadhipatya_total?: number;
  };
  system_meta?: Record<string, string>;
  analysis?: AshtakavargaAnalysis;
}

export interface BhavaBalaRow {
  house: number;
  madhya: number;
  madhya_sign: string;
  sign_class: string;
  lord: string;
  lord_bala: number;
  dig_bala: number;
  drishti_bala: number;
  total_virupas: number;
  rupas: number;
  rank: number;
}

export interface GrahaAspects {
  by_planet: Record<string, { aspects_houses: number[]; aspects_planets: string[] }>;
  by_house: Record<string, string[]>;
  conjunctions: { sign: string; house: number; planets: string[] }[];
}

export interface VargaPlanet {
  sign_index: number;
  sign: string;
  house: number;
  retrograde: boolean;
}

export interface VargaChart {
  varga: string;
  name: string;
  lagna_sign: number;
  lagna_sign_name: string;
  planets: Record<string, VargaPlanet>;
}

export interface DashaNode {
  lord: string;
  level: string;
  years: number;
  start: string;
  end: string;
  active: boolean;
  antardashas?: DashaNode[];
  pratyantardashas?: DashaNode[];
  /** Yogini dasha: the yogini's planet. */
  planet?: string;
  /** Chara dasha: 1 or 2. */
  cycle?: number;
  /** Kalachakra: BPHS gati of the jump into this sign (Manduka, Markati, Simhavalokana). */
  gati?: string | null;
}

/** Yogini, Ashtottari, Chara and Kalachakra dashas: two levels (Mahadasha, Antardasha). */
export interface OtherDasha {
  system: "Yogini" | "Ashtottari" | "Chara" | "Kalachakra";
  kind: "yogini" | "planet" | "sign";
  start_lord: string;
  balance_years?: number;
  moon_nakshatra?: string;
  direction?: "forward" | "backward";
  /** Kalachakra: the Moon's pada and its table (BPHS). */
  moon_pada?: number;
  group?: "savya" | "apasavya";
  paramayus?: number;
  deha?: string;
  jeeva?: string;
  applicability?: { rahu_house_from_lagna_lord: number; rahu_in_lagna: boolean; met: boolean };
  applicable?: boolean;
  applicable_reason?: string;
  /** How the system is computed (tradition, Abhijit span, antardasha rule …). */
  system_meta?: Record<string, unknown>;
  mahadashas: DashaNode[];
  active: { mahadasha: string | null; antardasha: string | null };
}

export interface DashaTree {
  system: string;
  moon_nakshatra: string;
  moon_nakshatra_index: number;
  start_lord: string;
  balance_years: number;
  birth: string;
  asof: string;
  mahadashas: DashaNode[];
  active: {
    mahadasha: string | null;
    antardasha: string | null;
    pratyantardasha: string | null;
  };
}

export interface Yoga {
  name: string;
  present: boolean;
  strength: number;
  planets: string[];
  house?: number;
  basis: string;
  cancelled?: boolean;
  dosha_cancelled?: boolean;
}

export interface HouseLord {
  house: number;
  sign: string;
  sign_index: number;
  lord: string;
}

export interface RuleBasedPredictions {
  layer: string;
  areas: Record<string, string[]>;
  summary: string;
}

export interface FunctionalNature {
  planet: string;
  nature: string; // Yogakaraka | Benefic | Malefic | Neutral
  is_yogakaraka: boolean;
  is_maraka: boolean;
  owned_houses: number[];
  natural: string;
  reason: string;
}

export interface GemRec {
  planet: string;
  stone: string;
  metal: string;
  finger: string;
  day: string;
  priority: boolean;
  reason: string;
}
export interface GemCaution {
  planet: string;
  stone: string;
  reason: string;
}
export interface Mantra {
  planet: string;
  deity: string;
  beej_mantra: string;
  when: string;
  purpose: string;
  reason: string;
}
export interface Daana {
  planet: string;
  items: string;
  day: string;
  reason: string;
}
export interface Remedies {
  layer: string;
  lagna: string;
  lagna_lord: string;
  functional: Record<string, FunctionalNature>;
  mantras: Mantra[];
  daana: Daana[];
  gemstones: { recommended: GemRec[]; cautions: GemCaution[] };
  notes: string[];
}

export interface EventFit {
  type: string;
  date: string;
  mahadasha: string | null;
  antardasha: string | null;
  significators: string[];
  matched: string[];
  points: number;
}
export interface RectifyCandidate {
  rep_local: string;
  hour: number;
  minute: number;
  second: number;
  start_local: string;
  end_local: string;
  slot_minutes: number;
  lagna_sign: number;
  lagna_sign_name: string;
  d9_lagna: string;
  d10_lagna: string;
  d7_lagna: string;
  score: number;
  match_pct: number;
  events_fit: EventFit[];
  kundali: Kundali;
  ai_rank?: number;
  ai_note?: string;
}
export interface RectifyResult {
  base_local_time: string;
  window_minutes: number;
  step_minutes: number;
  events: { type: string; date: string }[];
  total_slots: number;
  candidates: RectifyCandidate[];
  best_index: number | null;
  method: string;
  ai_available?: boolean;
  ai_summary?: string;
}
export interface LifeEventInput {
  type: string;
  date: string;
  note?: string;
}

export interface Kundali {
  meta: {
    name: string;
    place: string;
    latitude: number;
    longitude: number;
    tz_offset_hours: number;
    birth_utc: string;
    julian_day_ut: number;
    ayanamsa: string;
    ayanamsa_value: number;
    node_type: string;
    house_system: string;
    engine: string;
    as_of?: string;
    /** IANA zone the chart's calendar dates are in (DST-aware); null/absent = fixed tz_offset_hours. */
    timezone?: string | null;
    /** Language the engine sentences were built in. */
    lang?: string;
  };
  lagna: {
    sign: string;
    sign_index: number;
    degree: number;
    dms: string;
    nakshatra: string;
    pada: number;
    lord: string;
    d9_sign?: string;
    pushkara_navamsha?: boolean;
  };
  planets: PlanetEntry[];
  house_lords: HouseLord[];
  vargas: Record<string, VargaChart>;
  panchadha: Record<string, Record<string, string>>;
  dasha: DashaTree;
  dashas?: { yogini: OtherDasha; ashtottari: OtherDasha; chara: OtherDasha; kalachakra?: OtherDasha };
  yogas: Yoga[];
  functional?: Record<string, FunctionalNature>;
  aspects?: GrahaAspects;
  shadbala?: Shadbala;
  bhava_bala?: { houses: BhavaBalaRow[]; bhava_madhya_method: string };
  ashtakavarga?: Ashtakavarga;
  varshaphal?: Varshaphal;
  specialized?: Specialized;
  bnn?: Bnn;
  kp?: Kp;
  gochar?: Gochar | null;
  jaimini?: Jaimini;
  yoga_assessment?: YogaAssessment;
  predictions: RuleBasedPredictions;
  remedies?: Remedies;
  rectified?: boolean;
}

export interface BirthInput {
  name: string;
  year: number;
  month: number;
  day: number;
  hour: number;
  minute: number;
  second: number;
  tz_offset_hours: number;
  /** IANA zone of the birth place; the engine gives calendar dates in it when it matches tz_offset_hours. */
  timezone?: string;
  latitude: number;
  longitude: number;
  place_label: string;
  ayanamsa: string;
  node_type: "true" | "mean";
  vargas: string[];
  chart_style: "north" | "south";
  /** Display language for engine sentences and the PDF (default "en"). */
  lang?: string;
}

// --------------------------------------------------------------- Jaimini
export interface CharaKaraka {
  karaka: string;
  symbol: string;
  signifies: string;
  planet: string;
  advancement: number;
}

export interface ArudhaPoint {
  sign: string;
  sign_index: number;
  house: number;
  lord_used: string;
  signifies: string;
  occupants?: string[];
  houses_from_al?: Record<string, string[]>;
}

export interface SpecialLagna {
  sign: string;
  sign_index: number;
  degree: number;
  house: number;
  signifies: string;
}

export interface NarayanaPeriod {
  sign: string;
  start: string;
  end: string;
  flags: string[];
  is_current: boolean;
}

export interface NarayanaDasa extends NarayanaPeriod {
  house_from_lagna: number;
  years: number;
  cycle: number;
  antardashas: NarayanaPeriod[];
}

export interface Jaimini {
  note: string;
  chara_karakas: CharaKaraka[];
  karakamsa: {
    atmakaraka: string;
    sign: string;
    house_in_d9: number;
    d9_occupants: string[];
    twelfth_from_karakamsa: string;
    twelfth_occupants: string[];
  };
  arudha_padas: Record<"D1" | "D4" | "D9" | "D10", Record<"AL" | "A4" | "A10" | "UL", ArudhaPoint>>;
  special_lagnas: {
    sunrise_local: string;
    sun_at_sunrise: number;
    minutes_from_sunrise: number;
    HL: SpecialLagna;
    GL: SpecialLagna;
    SL: SpecialLagna;
  };
  yogada: {
    rule: string;
    wealth_HL: { planet: string; basis: string }[];
    power_GL: { planet: string; basis: string }[];
    wealth_HL_note?: string;
    power_GL_note?: string;
  };
  narayana_dasa: {
    system: string;
    seed: string;
    seed_is: string;
    direction: string;
    periods: NarayanaDasa[];
    current: { dasa: string; antardasha: string | null; dasa_start: string; dasa_end: string } | null;
  };
}

// ------------------------------------------------------- Yoga assessment
export interface YogaSeason {
  md: string;
  ad: string;
  from: string;
  to: string;
  pair: boolean;
  label: string;
}

export type Band = "Full" | "Half" | "Quarter";

export interface AssessedYoga {
  name: string;
  kind: "yoga" | "dosha";
  planets: string[];
  house?: number;
  basis: string;
  score: number;
  band: Band | null;
  reasons?: string[];
  badges: Record<string, string[]>;
  active: boolean;
  active_levels: string[];
  season: YogaSeason | null;
  cancel_reasons?: string[];
  cancel_rule_note?: string;
}

export interface YogaAssessment {
  rules: string;
  current_dasha: Record<string, string | null>;
  baadhaka: string;
  yogas: { active_now: AssessedYoga[]; strong_awaiting: AssessedYoga[]; softened_awaiting: AssessedYoga[] };
  doshas: { to_note: AssessedYoga[]; cancelled: AssessedYoga[] };
}

// ---------------------------------------------------------------------------
// Kundali matching (Ashtakoota + 10 Porutham). All strings arrive localized.
// ---------------------------------------------------------------------------
export interface MatchPerson {
  name: string;
  place: string;
  birth_local: string;
  moon_sign: string;
  nakshatra: string;
  pada: number;
  lagna: string;
}

export interface MatchKoota {
  id: string;
  name: string;
  bride: string;
  groom: string;
  points: number;
  max: number;
  meaning: string;
}

export interface MatchDosha {
  id: string;
  name: string;
  present: boolean;
  cancelled: boolean;
  detail: string;
}

export interface MatchPorutham {
  id: string;
  name: string;
  result: "match" | "partial" | "no";
  result_label: string;
  essential: boolean;
  detail: string;
}

export interface MatchMangal {
  present: boolean;
  cancelled: boolean;
  basis: string;
}

export interface MatchSeventh {
  who: "bride" | "groom";
  lines: string[];
}

export interface MatchResult {
  meta: { lang: string; rules_note: string };
  bride: MatchPerson;
  groom: MatchPerson;
  ashtakoota: {
    total: number;
    max: number;
    band: "excellent" | "good" | "average" | "low";
    band_label: string;
    verdict: string;
    kootas: MatchKoota[];
    doshas: MatchDosha[];
  };
  porutham: {
    matched: number;
    partial: number;
    total: number;
    essential_ok: boolean;
    verdict: string;
    items: MatchPorutham[];
  };
  mangal: { bride: MatchMangal; groom: MatchMangal; verdict: string };
  seventh: MatchSeventh[];
}

// ------------------------------------------------------- Panchang & Muhurta
// Times are wall-clock at the place, offset-free ISO ("2026-03-03T06:44:12").
// Names are English identifiers, translated in the UI through the glossary.
export interface TimeSpan { start: string; end: string }

export interface Panchang {
  date: string;
  latitude: number;
  longitude: number;
  tz_offset_hours: number;
  ayanamsa: string;
  weekday: string;
  weekday_lord: string;
  sunrise: string;
  sunset: string;
  next_sunrise: string;
  moonrise: string | null;
  moonset: string | null;
  tithi: { index: number; name: string; paksha: string; end: string }[];
  karana: { name: string; end: string }[];
  nakshatra: { index: number; name: string; end: string; pada?: number }[];
  yoga: { index: number; name: string; end: string }[];
  sun_sign: string;
  moon_sign: { sign: string; end: string }[];
  lunar_month: { amanta: string; purnimanta: string; adhika: boolean };
  samvat: { vikram: number; shaka: number };
  periods: {
    rahu_kaal: TimeSpan; yamaganda: TimeSpan; gulika: TimeSpan;
    abhijit: TimeSpan | null; durmuhurta: TimeSpan[];
  };
  choghadiya: { day: Choghadiya[]; night: Choghadiya[] };
  hora: (TimeSpan & { lord: string })[];
  meta: { lang: string; place: string };
}

export interface Choghadiya extends TimeSpan { name: string; quality: "good" | "neutral" | "bad" }

export type MuhurtaActivity = "marriage" | "griha_pravesh" | "vehicle" | "business" | "travel" | "naming";
export type Direction = "east" | "west" | "north" | "south";

export interface MuhurtaCheck { rule: string; ok: boolean; hard: boolean; value?: string | number }

export interface MuhurtaWindow extends TimeSpan {
  date: string;
  weekday: string;
  tithi: number;
  tithi_name: string;
  paksha: string;
  nakshatra: string;
  yoga: string;
  karana: string;
  moon_sign: string;
  score: number;
  checks: MuhurtaCheck[];
}

export interface MuhurtaResult {
  activity: MuhurtaActivity;
  start: string;
  days: number;
  direction: Direction | null;
  personalised: boolean;
  max_score: number;
  windows: MuhurtaWindow[];
  total_windows: number;
  blocked_days: { date: string; reasons: string[] }[];
  meta: { lang: string; place: string };
}

// ------------------------------------------------------- Specialized systems
export interface RunningYear {
  running_year: number;
  completed_years: number;
  year_start: string;
  year_end: string;
}

export interface Bcp extends RunningYear {
  house: number;
  sign: string;
  sign_index: number;
  occupants: string[];
  lord: string;
  lord_house: number;
  lord_sign: string;
  lord_house_lordships: number[];
  aspected_by: string[];
  sav: number | null;
  upcoming: { running_year: number; house: number; sign: string; start: string; end: string }[];
}

export type SudarshanaRingName = "Lagna" | "Moon" | "Sun";

export interface SudarshanaRing {
  ring: SudarshanaRingName;
  base_sign: string;
  base_sign_index: number;
  sign: string;
  sign_index: number;
  lord: string;
  house_from_lagna: number;
  occupants: string[];
}

export interface Sudarshana {
  running_year: number;
  year_start: string;
  year_end: string;
  house_from_each: number;
  rings: SudarshanaRing[];
  confluence: { sign: string; sign_index: number; rings: SudarshanaRingName[] }[];
  months: { month: number; start: string; end: string; signs: Record<SudarshanaRingName, string>; current: boolean }[];
}

export interface Specialized {
  bcp: Bcp;
  sudarshana: Sudarshana;
  system_meta: Record<string, string>;
}

export interface MoonAspect {
  planet: string;
  aspect: string;
  angle: number;
  orb: number;
  allowed_orb: number;
  state: "ithasala" | "isharafa";
  hours_to_exact: number | null;
}

export interface Prashna {
  moment_utc: string;
  moment_local: string;
  latitude: number;
  longitude: number;
  tz_offset_hours: number;
  ayanamsa: string;
  lagna: { sign: string; sign_index: number; degree: number; dms: string; nakshatra: string; pada: number; lord: string };
  planets: PlanetEntry[];
  house_lords: HouseLord[];
  vargas: { D1: VargaChart; D9: VargaChart };
  arudha_lagna: { sign: string; sign_index: number; house: number };
  moon: {
    sign: string; sign_index: number; house: number; nakshatra: string; longitude: number; speed: number;
    aspects: MoonAspect[];
    next_sign_change: { at: string; sign: string; sign_index: number };
  };
  panchang: {
    date: string; weekday: string; sunrise: string; sunset: string;
    tithi: { name: string; paksha?: string; end: string } | null;
    nakshatra: { name: string; end: string } | null;
    yoga: { name: string; end: string } | null;
    karana: { name: string; end: string } | null;
    hora_lord: string | null;
    choghadiya: { name: string; quality: string; start: string; end: string } | null;
  };
  system_meta: Record<string, string>;
  meta: { engine: string; lang?: string; place?: string };
}

// ------------------------------------------------------- Bhrigu Nandi Nadi
export type BnnRelation = "conjunction" | "trine" | "2nd" | "12th" | "7th";

export interface BnnLink {
  planet: string;
  relation: BnnRelation;
  via_retrograde: boolean;
  position?: "ahead" | "behind";
}

export interface BnnPlanet {
  planet: string;
  sign: string;
  sign_index: number;
  degree: number;
  retrograde: boolean;
  direction: "East" | "South" | "West" | "North";
  links: BnnLink[];
}

export interface BnnActivation { planet: string; relation: BnnRelation }

export interface Bnn {
  directions: { direction: BnnPlanet["direction"]; signs: string[]; planets: { planet: string; sign: string; degree: number }[] }[];
  planets: BnnPlanet[];
  karakas: (BnnPlanet & { signifies: string })[];
  exchanges: { planets: [string, string]; signs: [string, string] }[];
  transits: {
    current: { planet: string; sign: string; retrograde: boolean; activates: BnnActivation[] }[];
    upcoming: { planet: string; date: string; sign: string; retrograde: boolean; activates: BnnActivation[] }[];
  };
  system_meta: Record<string, string>;
}

export interface KpLords { sign_lord: string; star_lord: string; sub_lord: string }
export type KpLevels = { A: number[]; B: number[]; C: number[]; D: number[] };
export type KpEventId = "marriage" | "job" | "property" | "children" | "foreign_travel" | "health_issue";
export type KpVerdict = "promised" | "mixed" | "not_promised";

export interface KpWindow { mahadasha: string; antardasha: string; start: string; end: string; ruling: string[] }

export interface KpEvent {
  id: KpEventId; cusp: number; group: number[]; negating: number[];
  sub_lord: string; sub_lord_star_lord: string; star_lord_houses: number[];
  /** Absent on charts cast before the softer rule (then only the star lord's houses were judged). */
  sub_lord_houses?: number[]; houses?: number[];
  verdict: KpVerdict; significators: string[]; strong_significators: string[];
  windows_basis: "strong" | "any"; windows: KpWindow[];
}

export interface KpRuling {
  at: string; day_lord: string; asc: KpLords; moon: KpLords; nodes: string[]; planets: string[];
}

export type Kp =
  | { available: false; reason: "latitude" }
  | {
      available: true;
      ayanamsa_value: number;
      cusps: (KpLords & { house: number; longitude: number; sign: string; degree: number })[];
      planets: (KpLords & { planet: string; longitude: number; sign: string; degree: number; retrograde: boolean; house: number; signifies: KpLevels })[];
      house_significators: ({ house: number } & { A: string[]; B: string[]; C: string[]; D: string[] })[];
      events: KpEvent[];
      notes?: "children_without_marriage"[];
      ruling_planets: KpRuling;
      dasha_now: { mahadasha: string | null; antardasha: string | null; pratyantardasha: string | null };
      system_meta: Record<string, string>;
    };
