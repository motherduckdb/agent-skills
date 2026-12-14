import { useSQLQuery } from "@motherduck/react-sql-query";

export const REQUIRED_DATABASES = [{ alias: "daily_revenue", shareName: "skills_daily_revenue" }];

type RevenueRow = {
  ordered_on: string;
  order_count: number | string;
  total_revenue: number | string;
  loaded_at_utc: string;
};

export default function DailyRevenue() {
  const query = useSQLQuery<RevenueRow[]>(`
    SELECT ordered_on::VARCHAR AS ordered_on, order_count::VARCHAR AS order_count,
           total_revenue::VARCHAR AS total_revenue,
           (loaded_at_utc AT TIME ZONE 'UTC')::VARCHAR AS loaded_at_utc
    FROM "daily_revenue"."main"."daily_revenue"
    ORDER BY ordered_on DESC LIMIT 30
  `);

  if (query.isPending) return <main>Loading daily revenue...</main>;
  if (query.error) return <main role="alert">Could not load daily revenue.</main>;

  if (!query.data?.length) return <main>No orders yet.</main>;

  return (
    <main>
      <h1>Daily Revenue</h1>
      <p>Last loaded {query.data[0].loaded_at_utc} UTC</p>
      <table>
        <thead>
          <tr><th>Date</th><th>Orders</th><th>Revenue (USD)</th></tr>
        </thead>
        <tbody>
          {query.data.map((row) => (
            <tr key={row.ordered_on}>
              <td>{row.ordered_on}</td>
              <td>{row.order_count}</td>
              <td>{row.total_revenue}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </main>
  );
}
