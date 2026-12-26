-- Route indicators by financial year (December to November).
-- Sales are summed before the join so that capacity is not counted once per channel.
WITH s AS (
    SELECT month, route, cabin, SUM(passengers) AS pax, SUM(revenue) AS revenue
    FROM sales GROUP BY month, route, cabin
)
SELECT c.route,
       CAST(SUBSTR(c.month, 1, 4) AS INT) + (SUBSTR(c.month, 6, 2) = '12') AS year,
       SUM(s.pax)                                              AS passengers,
       SUM(s.revenue)                                          AS revenue,
       SUM(s.pax * c.distance_km)                              AS rpk,
       SUM(c.seats * c.distance_km)                            AS ask,
       1.0 * SUM(s.pax * c.distance_km) / SUM(c.seats * c.distance_km) AS load_factor,
       1.0 * SUM(s.revenue) / SUM(s.pax * c.distance_km)       AS yield,
       1.0 * SUM(s.revenue) / SUM(c.seats * c.distance_km)     AS rask
FROM capacity c
JOIN s ON s.month = c.month AND s.route = c.route AND s.cabin = c.cabin
GROUP BY c.route, year;
