// scripts/svis00/export_inventory.ts
//
// SVIS-00 — генерация JSON-twin инвентаря научных сцен.
// Источник истины: packages/ui/lib/scientificScenes.ts (+ действующий
// реестр packages/ui/lib/visualExportRegistry.ts, передаваемый параметром).
// Twin: config/scientific_scenes.json (canonical machine-readable copy,
// паритет с которым проверяют Jest и Python-корпус).
//
// Запуск: node --experimental-strip-types scripts/svis00/export_inventory.ts
import { writeFileSync } from "node:fs";
import { VISUAL_SITE_REGISTRY } from "../../packages/ui/lib/visualExportRegistry.ts";
import { serializeSceneInventory } from "../../packages/ui/lib/scientificScenes.ts";

const out = new URL("../../config/scientific_scenes.json", import.meta.url);
writeFileSync(
  out,
  JSON.stringify(serializeSceneInventory(VISUAL_SITE_REGISTRY), null, 2) + "\n",
  "utf8",
);
console.log("written", out.pathname);
