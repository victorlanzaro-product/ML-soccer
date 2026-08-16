import { RadarApiError } from "../lib/api";

export function LoadingState({ label = "Carregando" }: { label?: string }) {
  return (
    <div className="state-panel" role="status" aria-live="polite">
      <span className="spinner" aria-hidden="true" />
      <p>{label}…</p>
    </div>
  );
}

export function ErrorState({
  error,
  onRetry,
}: {
  error: unknown;
  onRetry?: () => void;
}) {
  const apiError = error instanceof RadarApiError ? error : null;
  const message =
    error instanceof Error ? error.message : "Ocorreu um erro inesperado.";

  return (
    <section className="state-panel error" role="alert">
      <div>
        <p className="eyebrow">Não foi possível concluir</p>
        <h2>{message}</h2>
        {apiError && (
          <p className="muted">
            Código: {apiError.code}
            {apiError.requestId ? ` · requisição ${apiError.requestId}` : ""}
          </p>
        )}
        {apiError?.details.length ? (
          <ul>
            {apiError.details.map((detail, index) => (
              <li key={`${detail.field}-${index}`}>
                {detail.field ?? "entrada"}: {detail.reason ?? "inválida"}
              </li>
            ))}
          </ul>
        ) : null}
      </div>
      {onRetry && (
        <button className="button secondary" type="button" onClick={onRetry}>
          Tentar novamente
        </button>
      )}
    </section>
  );
}

export function EmptyState() {
  return (
    <section className="state-panel empty" aria-live="polite">
      <p className="eyebrow">Nenhum resultado</p>
      <h2>Não encontramos centroavantes com esses filtros.</h2>
      <p>Reduza a amostra mínima ou amplie idade, liga e confiança.</p>
    </section>
  );
}

