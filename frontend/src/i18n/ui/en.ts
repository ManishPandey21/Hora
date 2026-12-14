import { common } from "./en/common";
import { form } from "./en/form";
import { overview } from "./en/overview";
import { yogas } from "./en/yogas";
import { timing } from "./en/timing";
import { readings } from "./en/readings";
import { match } from "./en/match";
import { essentials } from "./en/essentials";
import { panchang } from "./en/panchang";
import { specialized } from "./en/specialized";
import { kp } from "./en/kp";

/** English UI strings: the source every other language is typed against. */
export const en = { ...common, ...form, ...overview, ...yogas, ...timing, ...readings, ...match, ...essentials, ...panchang, ...specialized, ...kp };

export type UiKey = keyof typeof en;
