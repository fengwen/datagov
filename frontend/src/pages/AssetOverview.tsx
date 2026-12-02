import { useEffect, useMemo, useState } from "react";
import {
  getAsset,
  getAssetQualityResults,
  listAllAssets,
  type AssetDetail,
  type AssetSummary,
  type AssetType,
  type QualityResult,
} from "../api/client";
import "./asset-overview.css";

const ASSET_TYPES: AssetType[] = ["table", "view", "file", "api"];
const CLASSIFICATIONS = ["public", "internal", "confidential", "secret"];

function scoreVariant(score: number | null): "good" | "warn" | "bad" | "none" {
  if (score === null) return "none";
  if (score >= 90) return "good";
  if (score >= 70) return "warn";
  return "bad";
}

function formatRowCount(value: number | null): string {
  if (value === null) return "—";
  return value.toLocaleString("en-US");
}

function formatScore(score: number | null): string {
  return score === null ? "—" : score.toFixed(1);
}

function formatDate(value: string | null): string {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

function countByType(items: AssetSummary[]): Record<string, number> {
  const counts: Record<string, number> = {};
  for (const asset of items) {
    counts[asset.asset_type] = (counts[asset.asset_type] ?? 0) + 1;
  }
  return counts;
}

function averageScore(items: AssetSummary[]): number | null {
  const scored = items.filter((asset) => asset.latest_score !== null);
  if (scored.length === 0) return null;
  const sum = scored.reduce((acc, asset) => acc + (asset.latest_score ?? 0), 0);
  return sum / scored.length;
}

type LoadState = "idle" | "loading" | "ready" | "error";

export default function AssetOverview() {
  const [assets, setAssets] = useState<AssetSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [listState, setListState] = useState<LoadState>("loading");
  const [listError, setListError] = useState<string | null>(null);

  const [keyword, setKeyword] = useState("");
  const [typeFilter, setTypeFilter] = useState("");
  const [classFilter, setClassFilter] = useState("");

  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [detail, setDetail] = useState<AssetDetail | null>(null);
  const [results, setResults] = useState<QualityResult[]>([]);
  const [detailState, setDetailState] = useState<LoadState>("idle");
  const [detailError, setDetailError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setListState("loading");
    listAllAssets()
      .then((response) => {
        if (!active) return;
        setAssets(response.items);
        setTotal(response.total);
        setListState("ready");
      })
      .catch((error: unknown) => {
        if (!active) return;
        setListError(error instanceof Error ? error.message : "Unknown error");
        setListState("error");
      });
    return () => {
      active = false;
    };
  }, []);

  const filtered = useMemo(() => {
    const needle = keyword.trim().toLowerCase();
    return assets.filter((asset) => {
      if (needle && !asset.name.toLowerCase().includes(needle)) return false;
      if (typeFilter && asset.asset_type !== typeFilter) return false;
      if (classFilter && asset.classification !== classFilter) return false;
      return true;
    });
  }, [assets, keyword, typeFilter, classFilter]);

  const typeCounts = useMemo(() => countByType(assets), [assets]);
  const avgScore = useMemo(() => averageScore(assets), [assets]);

  const openDetail = (assetId: string) => {
    setSelectedId(assetId);
    setDetail(null);
    setResults([]);
    setDetailError(null);
    setDetailState("loading");
    Promise.all([getAsset(assetId), getAssetQualityResults(assetId)])
      .then(([assetDetail, qualityResults]) => {
        setDetail(assetDetail);
        setResults(qualityResults);
        setDetailState("ready");
      })
      .catch((error: unknown) => {
        setDetailError(error instanceof Error ? error.message : "Unknown error");
        setDetailState("error");
      });
  };

  const closeDetail = () => {
    setSelectedId(null);
    setDetail(null);
    setResults([]);
    setDetailState("idle");
    setDetailError(null);
  };

  return (
    <section className="overview">
      <div className="overview__head">
        <h2>资产总览</h2>
        <p className="muted">只读展示：资产清单、分级的最近质量分与明细。</p>
      </div>

      <div className="stats">
        <article className="stat">
          <span className="stat__label">总资产数</span>
          <span className="stat__value">{listState === "ready" ? total : "—"}</span>
        </article>
        {ASSET_TYPES.map((type) => (
          <article className="stat" key={type}>
            <span className="stat__label">{type}</span>
            <span className="stat__value">{typeCounts[type] ?? 0}</span>
          </article>
        ))}
        <article className="stat">
          <span className="stat__label">平均质量分</span>
          <span className="stat__value">{formatScore(avgScore)}</span>
        </article>
      </div>

      <div className="filters">
        <input
          type="search"
          placeholder="按名称搜索…"
          value={keyword}
          onChange={(event) => setKeyword(event.target.value)}
          aria-label="按名称搜索"
        />
        <select
          value={typeFilter}
          onChange={(event) => setTypeFilter(event.target.value)}
          aria-label="按类型筛选"
        >
          <option value="">全部类型</option>
          {ASSET_TYPES.map((type) => (
            <option key={type} value={type}>
              {type}
            </option>
          ))}
        </select>
        <select
          value={classFilter}
          onChange={(event) => setClassFilter(event.target.value)}
          aria-label="按分级筛选"
        >
          <option value="">全部分级</option>
          {CLASSIFICATIONS.map((classification) => (
            <option key={classification} value={classification}>
              {classification}
            </option>
          ))}
        </select>
      </div>

      {listState === "loading" && <p className="muted">加载资产列表…</p>}
      {listState === "error" && (
        <p className="error-text">加载失败：{listError}</p>
      )}

      {listState === "ready" && (
        <div className="card table-card">
          <table className="asset-table">
            <thead>
              <tr>
                <th>名称</th>
                <th>类型</th>
                <th>来源</th>
                <th>分级</th>
                <th>负责人</th>
                <th className="num">行数</th>
                <th className="num">最新质量分</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {filtered.length === 0 ? (
                <tr>
                  <td colSpan={8} className="empty-cell">
                    没有匹配的资产
                  </td>
                </tr>
              ) : (
                filtered.map((asset) => (
                  <tr key={asset.id} className={asset.id === selectedId ? "is-selected" : ""}>
                    <td>
                      <span className="asset-name">{asset.name}</span>
                      <span className="asset-id">{asset.id}</span>
                    </td>
                    <td>{asset.asset_type}</td>
                    <td>{asset.source}</td>
                    <td>{asset.classification ?? "—"}</td>
                    <td>{asset.owner ?? "—"}</td>
                    <td className="num">{formatRowCount(asset.row_count)}</td>
                    <td className="num">
                      <span className={`badge score--${scoreVariant(asset.latest_score)}`}>
                        {formatScore(asset.latest_score)}
                      </span>
                    </td>
                    <td>
                      <button type="button" onClick={() => openDetail(asset.id)}>
                        查看
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}

      {selectedId && (
        <aside className="card detail-panel">
          <div className="detail-panel__head">
            <h3>资产详情</h3>
            <button type="button" className="link-button" onClick={closeDetail}>
              关闭
            </button>
          </div>

          {detailState === "loading" && <p className="muted">加载详情…</p>}
          {detailState === "error" && (
            <p className="error-text">加载失败：{detailError}</p>
          )}

          {detailState === "ready" && detail && (
            <>
              <dl className="detail-grid">
                <div>
                  <dt>名称</dt>
                  <dd>{detail.name}</dd>
                </div>
                <div>
                  <dt>业务 ID</dt>
                  <dd>
                    <code>{detail.id}</code>
                  </dd>
                </div>
                <div>
                  <dt>类型 / 来源</dt>
                  <dd>
                    {detail.asset_type} · {detail.source}
                  </dd>
                </div>
                <div>
                  <dt>分级</dt>
                  <dd>{detail.classification ?? "—"}</dd>
                </div>
                <div>
                  <dt>负责人</dt>
                  <dd>{detail.owner ?? "—"}</dd>
                </div>
                <div>
                  <dt>行数</dt>
                  <dd>{formatRowCount(detail.row_count)}</dd>
                </div>
                <div className="detail-grid__wide">
                  <dt>物理定位</dt>
                  <dd>
                    <code>{detail.location}</code>
                  </dd>
                </div>
                <div className="detail-grid__wide">
                  <dt>描述</dt>
                  <dd>{detail.description ?? "—"}</dd>
                </div>
                <div>
                  <dt>创建时间</dt>
                  <dd>{formatDate(detail.created_at)}</dd>
                </div>
                <div>
                  <dt>更新时间</dt>
                  <dd>{formatDate(detail.updated_at)}</dd>
                </div>
                {detail.tags.length > 0 && (
                  <div className="detail-grid__wide">
                    <dt>标签</dt>
                    <dd className="tag-list">
                      {detail.tags.map((tag) => (
                        <span className="tag" key={tag}>
                          {tag}
                        </span>
                      ))}
                    </dd>
                  </div>
                )}
              </dl>

              <h4 className="results-title">质量检查结果</h4>
              {results.length === 0 ? (
                <p className="muted">该资产暂无质量结果。</p>
              ) : (
                <table className="results-table">
                  <thead>
                    <tr>
                      <th>维度</th>
                      <th>规则</th>
                      <th>状态</th>
                      <th className="num">分数</th>
                      <th>时间</th>
                      <th>明细</th>
                    </tr>
                  </thead>
                  <tbody>
                    {results.map((result) => (
                      <tr key={result.id}>
                        <td>{result.dimension}</td>
                        <td>{result.rule_name}</td>
                        <td>
                          <span className={`status status--${result.status}`}>
                            {result.status}
                          </span>
                        </td>
                        <td className="num">{result.score.toFixed(1)}</td>
                        <td>{formatDate(result.checked_at)}</td>
                        <td>{result.details ?? "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </>
          )}
        </aside>
      )}
    </section>
  );
}
