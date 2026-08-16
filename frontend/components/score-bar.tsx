import { formatScore } from "../lib/format";

export function ScoreBar({
  label,
  value,
  weight,
}: {
  label: string;
  value: number | null | undefined;
  weight?: number | null;
}) {
  const bounded = value == null ? 0 : Math.max(0, Math.min(100, value));
  const unavailable = value == null;

  return (
    <div className={`score-bar ${unavailable ? "unavailable" : ""}`}>
      <div className="score-label">
        <span>{label}</span>
        <span>
          {formatScore(value)}
          {weight != null ? ` · peso ${Math.round(weight * 100)}%` : ""}
        </span>
      </div>
      <div
        className="score-track"
        role={unavailable ? "img" : "meter"}
        aria-label={label}
        aria-valuemin={unavailable ? undefined : 0}
        aria-valuemax={unavailable ? undefined : 100}
        aria-valuenow={value ?? undefined}
        aria-valuetext={unavailable ? undefined : `${formatScore(value)} de 100`}
      >
        <span style={{ width: `${bounded}%` }} />
      </div>
    </div>
  );
}
