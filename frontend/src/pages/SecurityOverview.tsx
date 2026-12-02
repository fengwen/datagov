import { useEffect, useMemo, useState } from "react";
import {
  getSecurityOverview,
  type CategoryBucket,
  type ClassificationBucket,
  type MatrixCell,
  type SecurityOverview,
} from "../api/client";
import "./security-overview.css";

type LoadState = "loading" | "ready" | "error";

/** Display labels for enum keys; unknown values fall back to the raw key. */
const CATEGORY_LABELS: Record<string, string> = {
  customer: "客户",
  transaction: "交易",
  finance: "财务",
  marketing: "营销",
  log: "日志",
  unknown: "未知",
};

const CLASSIFICATION_LABELS: Record<string, string> = {
  public: "公开",
  internal: "内部",
  confidential: "机密",
  secret: "绝密",
  unknown: "未知",
};

/** Fixed hues so a given category/classification keeps its color across views. */
const CATEGORY_COLORS: Record<string, string> = {
  customer: "#1d4ed8",
  transaction: "#0e9f6e",
  finance: "#d97706",
  marketing: "#7c3aed",
  log: "#0891b2",
  unknown: "#9aa4b2",
};

const CLASSIFICATION_COLORS: Record<string, string> = {
  public: "#0e9f6e",
  internal: "#2563eb",
  confidential: "#d97706",
  secret: "#dc2626",
  unknown: "#9aa4b2",
};

/** Higher sensitivity => darker heatmap cell, regardless of bucket order. */
const HEAT_SCALE = ["#f1f5fb", "#dbe6fb", "#b9cdf5", "#8aabea"];

function label(map: Record<string, string>, key: string): string {
  return map[key] ?? key;
}

function color(map: Record<string, string>, key: string): string {
  return map[key] ?? "#9aa4b2";
}

/** Bucket values are always emitted by the backend; this guards against drift. */
function pctLabel(pct: number): string {
  return `${pct.toFixed(1)}%`;
}

function Donut({ buckets, total }: { buckets: ClassificationBucket[]; total: number }) {
  const size = 168;
  const stroke = 26;
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const center = size / 2;

  let offset = 0;
  const segments = buckets
    .filter((bucket) => bucket.count > 0 && bucket.classification !== "unknown")
    .map((bucket) => {
      const fraction = total > 0 ? bucket.count / total : 0;
      const length = fraction * circumference;
      const segment = { bucket, length, offset };
      offset += length;
      return segment;
    });

  return (
    <div className="donut-wrap">
      <svg
        width={size}
        height={size}
        viewBox={`0 0 ${size} ${size}`}
        role="img"
        aria-label="分级分布环形图"
      >
        <circle
          cx={center}
          cy={center}
          r={radius}
          fill="none"
          stroke="#edf1f7"
          strokeWidth={stroke}
        />
        {segments.map(({ bucket, length, offset: segOffset }) => (
          <circle
            key={bucket.classification}
            cx={center}
            cy={center}
            r={radius}
            fill="none"
            stroke={color(CLASSIFICATION_COLORS, bucket.classification)}
            strokeWidth={stroke}
            strokeDasharray={`${length} ${circumference - length}`}
            strokeDashoffset={-segOffset}
            transform={`rotate(-90 ${center} ${center})`}
          />
        ))}
        <text x={center} y={center - 4} textAnchor="middle" className="donut-total">
          {total}
        </text>
        <text x={center} y={center + 16} textAnchor="middle" className="donut-caption">
          资产
        </text>
      </svg>
      <ul className="legend">
        {buckets.map((bucket) => (
          <li key={bucket.classification}>
            <span
              className="legend__swatch"
              style={{ background: color(CLASSIFICATION_COLORS, bucket.classification) }}
            />
            <span className="legend__name">
              {label(CLASSIFICATION_LABELS, bucket.classification)}
            </span>
            <span className="legend__value">
              {bucket.count}（{pctLabel(bucket.pct)}）
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function CategoryBars({ buckets, max }: { buckets: CategoryBucket[]; max: number }) {
  return (
    <ul className="bars">
      {buckets.map((bucket) => {
        const width = max > 0 ? (bucket.count / max) * 100 : 0;
        return (
          <li key={bucket.category} className="bar-row">
            <span className="bar-label">{label(CATEGORY_LABELS, bucket.category)}</span>
            <span className="bar-track">
              <span
                className="bar-fill"
                style={{
                  width: `${width}%`,
                  background: color(CATEGORY_COLORS, bucket.category),
                }}
              />
            </span>
            <span className="bar-value">
              {bucket.count} · {pctLabel(bucket.pct)}
            </span>
          </li>
        );
      })}
    </ul>
  );
}

function heatLevel(count: number, max: number): string {
  if (count <= 0 || max <= 0) return HEAT_SCALE[0];
  // Shade a positive count by its share of the busiest cell; empty cells stay
  // at the lightest shade so the dense corners read as "hot".
  const ratio = count / max;
  if (ratio > 0.75) return HEAT_SCALE[3];
  if (ratio > 0.5) return HEAT_SCALE[2];
  return HEAT_SCALE[1];
}

function MatrixTable({
  categories,
  classifications,
  matrix,
}: {
  categories: string[];
  classifications: string[];
  matrix: MatrixCell[];
}) {
  const cellMap = useMemo(() => {
    const map = new Map<string, number>();
    for (const cell of matrix) {
      map.set(`${cell.category}|${cell.classification}`, cell.count);
    }
    return map;
  }, [matrix]);

  const max = useMemo(
    () => matrix.reduce((acc, cell) => Math.max(acc, cell.count), 0),
    [matrix],
  );

  return (
    <div className="matrix-scroll">
      <table className="matrix">
        <thead>
          <tr>
            <th scope="col">分类 \ 分级</th>
            {classifications.map((cls) => (
              <th scope="col" key={cls}>
                {label(CLASSIFICATION_LABELS, cls)}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {categories.map((cat) => (
            <tr key={cat}>
              <th scope="row">{label(CATEGORY_LABELS, cat)}</th>
              {classifications.map((cls) => {
                const count = cellMap.get(`${cat}|${cls}`) ?? 0;
                return (
                  <td
                    key={cls}
                    className={count > 0 ? "matrix-cell has-value" : "matrix-cell"}
                    style={{ background: heatLevel(count, max) }}
                    title={`${label(CATEGORY_LABELS, cat)} · ${label(
                      CLASSIFICATION_LABELS,
                      cls,
                    )}：${count} 个资产`}
                  >
                    {count}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function SecurityOverviewPage() {
  const [data, setData] = useState<SecurityOverview | null>(null);
  const [state, setState] = useState<LoadState>("loading");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setState("loading");
    getSecurityOverview()
      .then((overview) => {
        if (!active) return;
        setData(overview);
        setState("ready");
      })
      .catch((err: unknown) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : "Unknown error");
        setState("error");
      });
    return () => {
      active = false;
    };
  }, []);

  const isEmpty = state === "ready" && (data?.total ?? 0) === 0;
  const categoryMax = useMemo(
    () => (data ? data.by_category.reduce((acc, b) => Math.max(acc, b.count), 0) : 0),
    [data],
  );

  return (
    <section className="security">
      <div className="security__head">
        <h2>数据安全概览</h2>
        <p className="muted">
          数据资产的业务分类与敏感分级分布；数字均由后端聚合接口实时计算。
        </p>
      </div>

      {state === "loading" && <p className="muted">加载安全概览…</p>}
      {state === "error" && <p className="error-text">加载失败：{error}</p>}

      {isEmpty && (
        <div className="card empty-state">
          <p>暂无数据资产。</p>
          <p className="muted">待出现资产后，分类、分级与交叉分布将在此展示。</p>
        </div>
      )}

      {state === "ready" && data && data.total > 0 && (
        <>
          <div className="security-tiles">
            <article className="stat">
              <span className="stat__label">资产总数</span>
              <span className="stat__value">{data.total}</span>
            </article>
            <article className="stat">
              <span className="stat__label">未分类资产</span>
              <span className="stat__value">{data.unknown_category}</span>
            </article>
            <article className="stat">
              <span className="stat__label">未分级资产</span>
              <span className="stat__value">{data.unknown_classification}</span>
            </article>
          </div>

          <div className="security-grid">
            <article className="card panel">
              <header className="panel__head">
                <h3>数据资产分类概览</h3>
                <span className="panel__hint">按业务分类 · 合计 {data.total}</span>
              </header>
              <CategoryBars buckets={data.by_category} max={categoryMax} />
            </article>

            <article className="card panel">
              <header className="panel__head">
                <h3>数据资产分级情况</h3>
                <span className="panel__hint">按敏感分级 · 合计 {data.total}</span>
              </header>
              <Donut buckets={data.by_classification} total={data.total} />
            </article>
          </div>

          <article className="card panel">
            <header className="panel__head">
              <h3>数据资产分类分级概览</h3>
              <span className="panel__hint">
                分类 × 分级交叉分布 · 色深表示资产更集中 · 合计 {data.total}
              </span>
            </header>
            <MatrixTable
              categories={data.by_category.map((b) => b.category)}
              classifications={data.by_classification.map((b) => b.classification)}
              matrix={data.matrix}
            />
          </article>
        </>
      )}
    </section>
  );
}
