"use client";

import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { BacktestResponse } from "../lib/modeling";
import { foldBoundaryLabel, oofSourceLines } from "../lib/scientificModelingSource";
// PGV-12: «Скачать PNG» OOF-предсказаний (recharts -- сериализация
// СВОЕГО chart-узла; freeze -- sweep modeling_artifacts, AC06).
import { VisualExportChartScope } from "./VisualExportButton";

const TICK = { fontSize: 10, fill: "var(--chart-axis-text)" };

export function BacktestOofChart({ result }: { result: BacktestResponse }) {
  const points = result.oof_predictions ?? [];
  if (points.length === 0) {
    return (
      <div className="flex h-[180px] items-center justify-center rounded border border-neutral-200 bg-neutral-50 text-xs text-neutral-500">
        OOF-прогнозы отсутствуют
      </div>
    );
  }
  // Границы folds -- первое наблюдение каждого fold'а (test_start);
  // каждая вертикаль подписана честной меткой «fold N →» (SVIS-08:
  // границы folds названы, номер не фабрикуется). Метки дублируются
  // DOM-фактом data-fold-boundaries -- смысл без наведения и для
  // печатной стороны (§5.4).
  const foldStarts = points.filter((point) => point.horizon_step === 1);
  const foldBoundaryLabels = foldStarts.map((point) =>
    foldBoundaryLabel({ fold: point.fold }),
  );
  const data = points.map((point) => ({ ...point, x: point.label ?? String(point.index) }));
  const sourceLines = oofSourceLines(
    result as unknown as Record<string, unknown>,
  );

  return (
    <VisualExportChartScope key={`${result.model_id}-${result.visualIdentity?.result_ref ?? "pending"}`} viewId="modeling.backtest.oof" label="OOF бэктеста" selection={{model:result.model_id}} sourceIdentity={result.visualIdentity} captureIdentity={false} disabled={!result.visualIdentity}>
    <div data-fold-boundaries={foldBoundaryLabels.join(" | ")}>
      <div
        role="img"
        aria-label={`OOF прогноз ${result.model_name}: факт и прогноз по временным folds`}
        className="h-[210px] rounded border border-neutral-200 bg-white px-1 pb-1 pt-2"
      >
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data} margin={{ top: 12, right: 10, bottom: 2, left: -12 }}>
            <CartesianGrid stroke="var(--chart-grid)" vertical={false} />
            <XAxis dataKey="x" tick={TICK} minTickGap={28} />
            <YAxis tick={TICK} width={54} domain={["auto", "auto"]} />
            <Tooltip
              labelFormatter={(label) => String(label)}
              formatter={(value: number, name: string) => [
                Number(value).toFixed(4), name === "actual" ? "Факт" : "Прогноз",
              ]}
            />
            {foldStarts.map((point) => (
              <ReferenceLine
                key={`${point.fold}-${point.index}`}
                x={point.label ?? String(point.index)}
                stroke="var(--chart-reference)"
                strokeDasharray="3 3"
                label={{
                  value: foldBoundaryLabel({ fold: point.fold }),
                  position: "insideTopLeft",
                  fontSize: 9,
                  fill: "var(--chart-axis-text)",
                }}
              />
            ))}
            <Line type="monotone" dataKey="actual" name="actual" stroke="var(--chart-axis)" dot={false} isAnimationActive={false} />
            <Line type="monotone" dataKey="predicted" name="predicted" stroke="var(--chart-brand)" strokeWidth={2} dot={false} isAnimationActive={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
      <p className="mt-1.5 text-[11px] text-neutral-500" data-testid="oof-source-note">
        {sourceLines.join(" · ")}
      </p>
      <p className="mt-0.5 text-[11px] text-neutral-500">
        {points.length} OOF-точки · {result.n_folds ?? new Set(points.map((point) => point.fold)).size} folds · чёрный — факт, синий — fixed-origin прогноз
      </p>
    </div>
    </VisualExportChartScope>
  );
}
