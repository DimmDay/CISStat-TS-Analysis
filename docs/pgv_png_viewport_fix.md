# PGV frozen SVG viewport — base8675abc, 30.11.2026

VM fresh chart job djob-ad4e0d48974d423a9a6287adc28129b3 correctly failed,
worker failed, 413 content2400×1860/page2400×1500. Durable SVG926×354 has
Recharts width:100%;height:100%. Earlier regression used a plain600×300 SVG
without responsive CSS and did not cover the real screen serialization format.

Design: keep frozen XML/viewBox/paths/text untouched. Bind its embedding viewport
to the finite positive numeric root width/height already recorded by Recharts,
so percentages resolve against the original viewport. No fit-to-page scale,
clipping, font reduction, new science, profile substitution or relaxed overflow.
Missing/unresolvable dimensions retain existing behavior; never fabricate a size.
True oversized responsive graphs must still fail. Supply the existing light
chart-variable map on the embedding element so CSS-var series/ticks are painted
in isolated print HTML; no scientific text or XML replacement.

TDD: responsive926×354 fails in real Chromium before fix; tests also cover
nested dimensions, malformed/relative/no viewport, input immutability, original
SVG geometry and light variables. After fix: actual downloaded PNG through
native PG/AUTH13/child/renderer with responsive SVG and CSS-var blue pixels;
genuine too-large and unknown/audit rollback regressions remain enforced.
AUTH00 source/route parity, exact PGV catalogs, all default gates and both web
builds. Existing routes/DTO/schema/worker/settlement unchanged. Coherent new3image
VM release required by existing release discipline; no new DDL or hold repair.
Scoped job above is terminal and must not use legacy98 recovery command.
