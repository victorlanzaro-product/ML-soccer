import { formatDate, limitationText } from "../lib/format";
import type { ApiMeta, MetadataData } from "../lib/types";

function sourceName(source: Record<string, unknown>): string {
  const name = source.source_name ?? source.name;
  return typeof name === "string" ? name : "Fonte sem nome";
}

export function MetadataPanel({
  meta,
  metadata,
}: {
  meta: ApiMeta;
  metadata: MetadataData | null;
}) {
  const limitations = [
    ...(meta.limitations ?? []),
    ...(metadata?.limitations ?? []),
  ];
  const coverage = meta.coverage ?? metadata?.coverage ?? [];

  return (
    <aside className="metadata-panel" aria-labelledby="metadata-title">
      <div>
        <p className="eyebrow">Rastreabilidade</p>
        <h2 id="metadata-title">Sobre este resultado</h2>
      </div>
      <dl className="metadata-grid">
        <div>
          <dt>Ranking</dt>
          <dd>{meta.ranking_version ?? metadata?.ranking_version ?? "Não informado"}</dd>
        </div>
        <div>
          <dt>Dataset</dt>
          <dd>{metadata?.dataset_version ?? "Não informado"}</dd>
        </div>
        <div>
          <dt>Atualização</dt>
          <dd>{formatDate(meta.generated_at ?? metadata?.generated_at ?? metadata?.updated_at)}</dd>
        </div>
        <div>
          <dt>Cobertura publicada</dt>
          <dd>{coverage.length ? `${coverage.length} recortes` : "Não detalhada"}</dd>
        </div>
      </dl>
      {metadata?.sources?.length ? (
        <div>
          <h3>Fontes</h3>
          <ul className="compact-list">
            {metadata.sources.map((source, index) => (
              <li key={`${sourceName(source)}-${index}`}>{sourceName(source)}</li>
            ))}
          </ul>
        </div>
      ) : (
        <p className="muted">A API não detalhou fontes nesta resposta.</p>
      )}
      <div>
        <h3>Limitações</h3>
        {limitations.length ? (
          <ul className="compact-list warning-list">
            {limitations.map((item, index) => (
              <li key={`${limitationText(item)}-${index}`}>{limitationText(item)}</li>
            ))}
          </ul>
        ) : (
          <p className="muted">Nenhuma limitação detalhada pela API.</p>
        )}
      </div>
    </aside>
  );
}
