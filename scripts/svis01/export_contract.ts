// scripts/svis01/export_contract.ts
//
// SVIS-01 — генерация JSON-twin контракта научного представления.
// Источник истины: packages/ui/print/scientificPresentation.ts.
// Twin: config/scientific_presentation.json (canonical machine-readable copy,
// паритет с которым проверяют Jest и Python-корпус).
//
// Запуск: node --experimental-strip-types scripts/svis01/export_contract.ts
import { writeFileSync } from "node:fs";
import { serializeScientificPresentation } from "../../packages/ui/print/scientificPresentation.ts";

const out = new URL("../../config/scientific_presentation.json", import.meta.url);
writeFileSync(out, JSON.stringify(serializeScientificPresentation(), null, 2) + "\n", "utf8");
console.log("written", out.pathname);
