/** Minimal typed API client. In dev, same-origin paths go through the Vite proxy. */

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "";

export interface HealthResponse {
  status: string;
  service: string;
}

export type AssetType = "table" | "view" | "file" | "api";

export interface AssetSummary {
  id: string;
  name: string;
  asset_type: AssetType;
  source: string;
  owner: string | null;
  classification: string | null;
  data_category: string | null;
  row_count: number | null;
  tags: string[];
  latest_score: number | null;
}

export interface AssetDetail extends AssetSummary {
  location: string;
  description: string | null;
  created_at: string;
  updated_at: string;
}

export interface AssetListResponse {
  items: AssetSummary[];
  total: number;
}

/**
 * Aggregated data-security overview (computed server-side). Each view's bucket
 * counts sum to ``total``; ``unknown`` is its own bucket for rows whose
 * category/classification is NULL or not a known value. ``pct`` is count/total.
 */
export interface CategoryBucket {
  category: string;
  count: number;
  pct: number;
}

export interface ClassificationBucket {
  classification: string;
  count: number;
  pct: number;
}

export interface MatrixCell {
  category: string;
  classification: string;
  count: number;
}

export interface SecurityOverview {
  total: number;
  unknown_category: number;
  unknown_classification: number;
  by_category: CategoryBucket[];
  by_classification: ClassificationBucket[];
  matrix: MatrixCell[];
}

export type QualityDimension = "completeness" | "uniqueness" | "validity" | "timeliness";
export type QualityStatus = "passed" | "failed" | "warning";

export interface QualityResult {
  id: number;
  asset_id: string;
  rule_name: string;
  dimension: QualityDimension;
  status: QualityStatus;
  score: number;
  details: string | null;
  checked_at: string;
}

export async function apiGet<T>(path: string): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    throw new Error(`API request failed: ${response.status} ${response.statusText}`);
  }
  return (await response.json()) as T;
}

export const getHealth = (): Promise<HealthResponse> => apiGet<HealthResponse>("/health");

export const listAssets = (
  limit = 50,
  offset = 0,
): Promise<AssetListResponse> =>
  apiGet<AssetListResponse>(`/api/v1/catalog/assets?limit=${limit}&offset=${offset}`);

/**
 * The most assets the catalog endpoint will return in one request. The overview
 * needs every asset for its stats, search and filters, so it pages at this cap.
 */
const ASSET_PAGE_SIZE = 200;

/** Fetch the full asset list by paging until the reported total is reached. */
export async function listAllAssets(): Promise<AssetListResponse> {
  const items: AssetSummary[] = [];
  let total = 0;
  do {
    const page = await listAssets(ASSET_PAGE_SIZE, items.length);
    total = page.total;
    items.push(...page.items);
    // A short (or empty) page means the tail; stop even if total drifted.
    if (page.items.length < ASSET_PAGE_SIZE) break;
  } while (items.length < total);
  return { items, total };
}

export const getAsset = (assetId: string): Promise<AssetDetail> =>
  apiGet<AssetDetail>(`/api/v1/catalog/assets/${encodeURIComponent(assetId)}`);

export const getSecurityOverview = (): Promise<SecurityOverview> =>
  apiGet<SecurityOverview>("/api/v1/catalog/assets/security-overview");

export const getAssetQualityResults = (assetId: string): Promise<QualityResult[]> =>
  apiGet<QualityResult[]>(
    `/api/v1/quality/assets/${encodeURIComponent(assetId)}/results`,
  );
