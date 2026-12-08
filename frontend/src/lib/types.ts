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
  };
  lagna: {
    sign: string;
    sign_index: number;
    degree: number;
    dms: string;
    nakshatra: string;
    pada: number;
    lord: string;
  };
  planets: PlanetEntry[];
  house_lords: HouseLord[];
  vargas: Record<string, VargaChart>;
  panchadha: Record<string, Record<string, string>>;
  dasha: DashaTree;
  yogas: Yoga[];
  predictions: RuleBasedPredictions;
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
  latitude: number;
  longitude: number;
  place_label: string;
  ayanamsa: string;
  node_type: "true" | "mean";
  vargas: string[];
  chart_style: "north" | "south";
}
