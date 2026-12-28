export type QueryValue = string | number | boolean | null | undefined;

export async function apiGet<T>(
    path: string,
    params: Record<string, QueryValue> = {},
    signal?: AbortSignal
): Promise<T> {
    const search = new URLSearchParams();
    for (const [key, value] of Object.entries(params)) {
        if (value !== null && value !== undefined && value !== "") {
            search.set(key, String(value));
        }
    }

    const query = search.toString();
    const response = await fetch(
        `/api/v1${path}${query ? `?${query}` : ""}`,
        { signal, headers: { Accept: "application/json" } }
    );
    if (!response.ok) {
        throw new Error(`Request failed (${response.status}): ${path}`);
    }
    return response.json() as Promise<T>;
}

export async function apiPost<T>(
    path: string,
    body: object,
    signal?: AbortSignal
): Promise<T> {
    const response = await fetch(`/api/v1${path}`, {
        method: "POST",
        signal,
        headers: { Accept: "application/json", "Content-Type": "application/json" },
        body: JSON.stringify(body),
    });

    if (!response.ok) {
        const payload: unknown = await response.json().catch(() => null);
        const detail = payload && typeof payload === "object" && "detail" in payload
            ? payload.detail : null;
        const message = typeof detail === "string" ? detail
            : Array.isArray(detail) ? detail.map(item => {
                const location = Array.isArray(item?.loc) ? item.loc.join(".") : "Request";
                return `${location}: ${item?.msg ?? "Invalid value"}`;
            }).join("; ") : "";
        throw new Error(`Request failed (${response.status}): ${message || path}`);
    }
    return response.json() as Promise<T>;
}
