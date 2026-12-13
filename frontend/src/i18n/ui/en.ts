import { common } from "./en/common";
import { form } from "./en/form";
import { overview } from "./en/overview";
import { yogas } from "./en/yogas";
import { timing } from "./en/timing";
import { readings } from "./en/readings";
import { match } from "./en/match";

/** English UI strings: the source every other language is typed against. */
export const en = { ...common, ...form, ...overview, ...yogas, ...timing, ...readings, ...match };

export type UiKey = keyof typeof en;
