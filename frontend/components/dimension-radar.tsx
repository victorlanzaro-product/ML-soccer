import { DIMENSION_LABELS, formatScore } from "../lib/format";
import type { DimensionKey } from "../lib/types";

const DIMENSIONS: DimensionKey[] = [
  "finishing",
  "box_presence",
  "creation",
  "physical_play",
  "off_ball",
];

function point(index: number, radius: number): [number, number] {
  const angle = -Math.PI / 2 + (index * Math.PI * 2) / DIMENSIONS.length;
  return [100 + Math.cos(angle) * radius, 100 + Math.sin(angle) * radius];
}

export function DimensionRadar({
  scores,
}: {
  scores: Partial<Record<DimensionKey, number | null>>;
}) {
  const polygon = DIMENSIONS.map((key, index) => {
    const value = scores[key] ?? 0;
    return point(index, Math.max(0, Math.min(100, value)) * 0.72).join(",");
  }).join(" ");
  const hasMissing = DIMENSIONS.some((key) => scores[key] == null);

  return (
    <figure className="radar-card">
      <svg viewBox="0 0 200 200" role="img" aria-labelledby="radar-title radar-desc">
        <title id="radar-title">Cinco dimensões de desempenho</title>
        <desc id="radar-desc">
          {DIMENSIONS.map((key) => `${DIMENSION_LABELS[key]} ${formatScore(scores[key])}`).join(", ")}
        </desc>
        {[24, 48, 72].map((radius) => (
          <polygon
            key={radius}
            className="radar-grid"
            points={DIMENSIONS.map((_, index) => point(index, radius).join(",")).join(" ")}
          />
        ))}
        {DIMENSIONS.map((_, index) => {
          const [x, y] = point(index, 72);
          return <line key={index} className="radar-axis" x1="100" y1="100" x2={x} y2={y} />;
        })}
        <polygon className="radar-value" points={polygon} />
      </svg>
      {hasMissing && (
        <figcaption>Dimensões indisponíveis são mostradas no centro, não como nota zero.</figcaption>
      )}
    </figure>
  );
}

