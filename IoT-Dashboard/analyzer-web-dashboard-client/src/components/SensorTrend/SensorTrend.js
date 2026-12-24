import React, { useEffect, useRef } from 'react';
import { Chart } from 'chart.js/auto';

function SensorTrend({ title, unit, points, color = '#2c8a55' }) {
  const canvasRef = useRef(null);
  const chartRef = useRef(null);

  useEffect(() => {
    if (!canvasRef.current || points.length === 0) return undefined;

    chartRef.current = new Chart(canvasRef.current, {
      type: 'line',
      data: {
        labels: points.map((point) =>
          new Date(point.timestamp).toLocaleDateString([], { month: 'short', day: 'numeric' })
        ),
        datasets: [{
          data: points.map((point) => point.value),
          borderColor: color,
          backgroundColor: `${color}18`,
          fill: true,
          tension: 0.35,
          pointRadius: 3,
          pointHoverRadius: 5,
          pointBackgroundColor: '#ffffff',
          pointBorderColor: color,
          pointBorderWidth: 2,
          borderWidth: 2,
        }],
      },
      options: {
        maintainAspectRatio: false,
        responsive: true,
        plugins: {
          legend: { display: false },
          tooltip: { displayColors: false },
        },
        scales: {
          x: {
            grid: { display: false },
            ticks: { color: '#819087', maxTicksLimit: 6 },
            border: { display: false },
          },
          y: {
            grid: { color: '#edf1ee' },
            ticks: { color: '#819087', callback: (value) => `${value} ${unit}` },
            border: { display: false },
          },
        },
      },
    });

    return () => chartRef.current?.destroy();
  }, [color, points, unit]);

  return (
    <section className="trend-card">
      <div className="trend-card-heading">
        <div>
          <span className="eyebrow">Over time</span>
          <h3>{title}</h3>
        </div>
        <span className="trend-unit">{unit}</span>
      </div>
      {points.length > 0 ? (
        <div className="trend-chart">
          <canvas aria-label={`${title} over time`} ref={canvasRef} role="img" />
        </div>
      ) : (
        <div className="chart-empty">No readings available for this plant yet.</div>
      )}
    </section>
  );
}

export default SensorTrend;
